import tkinter as tk
from tkinter import messagebox
import threading
import sys
import os
import socket
import json
from werkzeug.serving import make_server

# Import der Flask-App aus dem modifizierten app.py
from app import app

def _get_documents_dir():
    """Documents-Ordner des aktuellen Benutzers (Windows-API mit Fallbacks)."""
    try:
        import ctypes
        from ctypes import wintypes
        CSIDL_PERSONAL = 5
        SHGFP_TYPE_CURRENT = 0
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        res = ctypes.windll.shell32.SHGetFolderPathW(
            None, CSIDL_PERSONAL, None, SHGFP_TYPE_CURRENT, buf
        )
        if res == 0 and buf.value:
            return buf.value
    except Exception:
        pass
    home = os.path.expanduser('~')
    candidate = os.path.join(home, 'Documents')
    if os.path.isdir(candidate):
        return candidate
    return home


# ----- Pfade (muessen mit app.py uebereinstimmen!) -----
# PROJECT_DIR: enthaelt PDFs, QR-Codes (fuer den Benutzer sichtbar)
# DATA_DIR:    enthaelt JSON-Daten (Unterordner "data")
if getattr(sys, 'frozen', False) or '__compiled__' in globals():
    PROJECT_DIR = os.path.join(_get_documents_dir(), 'Anwesenheit')
    DATA_DIR = os.path.join(PROJECT_DIR, 'data')
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
    except Exception:
        PROJECT_DIR = os.path.dirname(sys.executable)
        DATA_DIR = PROJECT_DIR
else:
    PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = PROJECT_DIR

# Rueckwaertskompatibilitaet: EXE_DIR = DATA_DIR (JSONs liegen dort)
EXE_DIR = DATA_DIR

SERVER_PORT = 80


# ==============================
# Netzwerk-Helfer
# ==============================
def get_local_ip():
    """Ermittelt die lokale IP-Adresse im Netzwerk."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


# ==============================
# QR-Code Generator
# ==============================
def generate_qr_image(url, size=200):
    """Erzeugt ein QR-Code-Bild als PhotoImage fuer Tkinter."""
    try:
        import qrcode
        from PIL import Image as PILImage, ImageTk

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2,
        )
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img = img.resize((size, size), PILImage.NEAREST)
        return ImageTk.PhotoImage(img)
    except ImportError:
        return None


# ==============================
# Server-Thread
# ==============================
class ServerThread(threading.Thread):
    def __init__(self):
        super().__init__()
        self.server = make_server('0.0.0.0', SERVER_PORT, app, threaded=True)
        self.ctx = app.app_context()
        self.ctx.push()

    def run(self):
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()


# ==============================
# Statistik-Fenster
# ==============================
class StatsWindow:
    def __init__(self, parent, server_url):
        self.parent = parent
        self.server_url = server_url
        self.window = tk.Toplevel(parent)
        self.window.title("Statistiken")
        self.window.geometry("360x420")
        self.window.resizable(False, False)
        self.window.configure(bg="#f0f2f5")

        self.update_timer = None
        self.window.protocol("WM_DELETE_WINDOW", self.close)

        self._build_ui()
        self.update_stats()

    def _build_ui(self):
        # Titel
        title = tk.Label(self.window, text="Live-Statistiken",
                         font=("Segoe UI", 14, "bold"), bg="#f0f2f5", fg="#1f2b3c")
        title.pack(pady=(12, 8))

        # Container
        container = tk.Frame(self.window, bg="#ffffff", relief="solid", bd=1)
        container.pack(padx=16, pady=4, fill="x")

        self.stat_labels = {}
        stats_config = [
            ("connected",  "Verbundene Geraete",    "#3b82f6"),
            ("total",      "Personen gesamt",        "#6b7280"),
            ("entries",    "Eintraege gesammelt",    "#8b5cf6"),
            ("checked_in", "Eingetragen",            "#10b981"),
            ("missing",    "Fehlen noch",            "#ef4444"),
            ("on_break",   "In Mittagspause",        "#f59e0b"),
            ("used_break", "Mittagspause genutzt",   "#f97316"),
            ("checked_out","Ausgetragen",            "#06b6d4"),
            ("final",      "Abgeschlossen (final)",  "#22c55e"),
        ]

        for i, (key, label, color) in enumerate(stats_config):
            row = tk.Frame(container, bg="#ffffff")
            row.pack(fill="x", padx=12, pady=4)

            dot = tk.Label(row, text="\u25CF", font=("Segoe UI", 10),
                           fg=color, bg="#ffffff")
            dot.pack(side="left", padx=(0, 6))

            name_lbl = tk.Label(row, text=label, font=("Segoe UI", 10),
                                bg="#ffffff", fg="#374151", anchor="w")
            name_lbl.pack(side="left", fill="x", expand=True)

            val_lbl = tk.Label(row, text="--", font=("Segoe UI", 12, "bold"),
                               bg="#ffffff", fg="#1f2b3c", width=4, anchor="e")
            val_lbl.pack(side="right")

            self.stat_labels[key] = val_lbl

            if i < len(stats_config) - 1:
                sep = tk.Frame(container, bg="#e5e7eb", height=1)
                sep.pack(fill="x", padx=12)

        # Refresh-Hinweis
        self.refresh_label = tk.Label(self.window, text="Aktualisiert alle 3 Sekunden",
                                      font=("Segoe UI", 8), bg="#f0f2f5", fg="#9ca3af")
        self.refresh_label.pack(pady=(8, 4))

    def update_stats(self):
        """Holt Statistiken vom Server und aktualisiert die Anzeige."""
        try:
            import urllib.request
            url = f"{self.server_url}/api/stats"
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=2) as resp:
                stats = json.loads(resp.read().decode("utf-8"))

            mapping = {
                "connected":   stats.get("connected_clients", 0),
                "total":       stats.get("total_persons", 0),
                "entries":     stats.get("entries", 0),
                "checked_in":  stats.get("checked_in", 0),
                "missing":     stats.get("missing", 0),
                "on_break":    stats.get("on_break", 0),
                "used_break":  stats.get("used_break", 0),
                "checked_out": stats.get("checked_out", 0),
                "final":       stats.get("final", 0),
            }

            for key, val in mapping.items():
                if key in self.stat_labels:
                    self.stat_labels[key].config(text=str(val))

        except Exception as e:
            for lbl in self.stat_labels.values():
                lbl.config(text="--")

        if self.window.winfo_exists():
            self.update_timer = self.window.after(3000, self.update_stats)

    def close(self):
        if self.update_timer:
            self.window.after_cancel(self.update_timer)
        self.window.destroy()


# ==============================
# QR-Code Fenster
# ==============================
class QRWindow:
    def __init__(self, parent, url):
        self.window = tk.Toplevel(parent)
        self.window.title("QR-Code")
        self.window.geometry("300x360")
        self.window.resizable(False, False)
        self.window.configure(bg="#ffffff")

        title = tk.Label(self.window, text="Seite im Browser oeffnen",
                         font=("Segoe UI", 12, "bold"), bg="#ffffff", fg="#1f2b3c")
        title.pack(pady=(16, 4))

        url_label = tk.Label(self.window, text=url,
                             font=("Segoe UI", 10), bg="#ffffff", fg="#3b82f6")
        url_label.pack(pady=(0, 12))

        qr_img = generate_qr_image(url, size=220)
        if qr_img:
            self._qr_ref = qr_img  # Referenz halten
            qr_label = tk.Label(self.window, image=qr_img, bg="#ffffff")
            qr_label.pack()
        else:
            err = tk.Label(self.window, text="qrcode-Paket nicht installiert.\npip install qrcode[pil]",
                           font=("Segoe UI", 10), bg="#ffffff", fg="#ef4444")
            err.pack(pady=20)

        hint = tk.Label(self.window, text="Diesen Code mit dem Handy scannen",
                        font=("Segoe UI", 9), bg="#ffffff", fg="#6b7280")
        hint.pack(pady=(12, 8))


# ==============================
# Haupt-GUI
# ==============================
class ServerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Anwesenheit Server Control")
        self.root.geometry("420x380")
        self.root.resizable(False, False)
        self.root.configure(bg="#f0f2f5")
        self.root.protocol("WM_DELETE_WINDOW", self.close_program)

        self.server_thread = None
        self.local_ip = get_local_ip()
        # URL fuer externe Anzeige (QR-Code, Label) - echte LAN-IP
        self.server_url = f"http://{self.local_ip}:{SERVER_PORT}"
        # URL fuer interne Polls (Stats) - localhost, damit GUI nicht als Geraet zaehlt
        self.internal_url = f"http://127.0.0.1:{SERVER_PORT}"
        self.stats_window = None
        self.qr_window = None

        self.create_widgets()

    def create_widgets(self):
        bg = "#f0f2f5"

        # === TOP BAR ===
        top_bar = tk.Frame(self.root, bg="#1f2b3c", height=48)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)

        title_lbl = tk.Label(top_bar, text="Anwesenheit Server",
                             font=("Segoe UI", 13, "bold"), bg="#1f2b3c", fg="white")
        title_lbl.pack(side="left", padx=12)

        # QR-Code Button (oben rechts)
        self.qr_btn = tk.Button(top_bar, text="\u25A6 QR", font=("Segoe UI", 9, "bold"),
                                bg="#374151", fg="white", relief="flat", cursor="hand2",
                                activebackground="#4b5563", activeforeground="white",
                                command=self.show_qr_code, padx=8, pady=2)
        self.qr_btn.pack(side="right", padx=10, pady=8)

        # === INFO BEREICH (IP + Port + Status) ===
        info_frame = tk.Frame(self.root, bg=bg)
        info_frame.pack(fill="x", padx=16, pady=(10, 4))

        # IP + Port
        ip_frame = tk.Frame(info_frame, bg="#ffffff", relief="solid", bd=1)
        ip_frame.pack(fill="x")

        ip_inner = tk.Frame(ip_frame, bg="#ffffff")
        ip_inner.pack(fill="x", padx=10, pady=6)

        tk.Label(ip_inner, text="Adresse:", font=("Segoe UI", 9),
                 bg="#ffffff", fg="#6b7280").pack(side="left")

        self.ip_label = tk.Label(ip_inner, text=f"{self.local_ip}:{SERVER_PORT}",
                                 font=("Consolas", 11, "bold"), bg="#ffffff", fg="#1f2b3c")
        self.ip_label.pack(side="left", padx=(6, 0))

        # Status-Punkt
        self.status_dot = tk.Label(ip_inner, text="\u25CF", font=("Segoe UI", 12),
                                   bg="#ffffff", fg="#ef4444")
        self.status_dot.pack(side="right", padx=(0, 4))

        self.status_label = tk.Label(ip_inner, text="Gestoppt", font=("Segoe UI", 9),
                                     bg="#ffffff", fg="#ef4444")
        self.status_label.pack(side="right")

        # === BUTTONS ===
        btn_frame = tk.Frame(self.root, bg=bg)
        btn_frame.pack(fill="x", padx=16, pady=(8, 4))

        btn_style = {
            "font": ("Segoe UI", 10),
            "relief": "flat",
            "cursor": "hand2",
            "height": 1,
            "bd": 0,
        }

        # Zeile 1: Start + Stop
        row1 = tk.Frame(btn_frame, bg=bg)
        row1.pack(fill="x", pady=2)

        self.start_btn = tk.Button(row1, text="\u25B6  Server starten",
                                   bg="#16a34a", fg="white",
                                   activebackground="#15803d", activeforeground="white",
                                   command=self.start_server, **btn_style)
        self.start_btn.pack(side="left", fill="x", expand=True, padx=(0, 3))

        self.stop_btn = tk.Button(row1, text="\u25A0  Server stoppen",
                                  bg="#dc2626", fg="white",
                                  activebackground="#b91c1c", activeforeground="white",
                                  command=self.stop_server, **btn_style)
        self.stop_btn.pack(side="right", fill="x", expand=True, padx=(3, 0))

        # Zeile 2: PDF-Export + QR-Export
        row2 = tk.Frame(btn_frame, bg=bg)
        row2.pack(fill="x", pady=2)

        self.export_btn = tk.Button(row2, text="\u2913  PDF exportieren",
                                    bg="#2563eb", fg="white",
                                    activebackground="#1d4ed8", activeforeground="white",
                                    command=self.export_pdf, **btn_style)
        self.export_btn.pack(side="left", fill="x", expand=True, padx=(0, 3))

        self.qr_export_btn = tk.Button(row2, text="\u25A6  QR-Code speichern",
                                       bg="#0ea5e9", fg="white",
                                       activebackground="#0284c7", activeforeground="white",
                                       command=self.export_qr_code, **btn_style)
        self.qr_export_btn.pack(side="right", fill="x", expand=True, padx=(3, 0))

        # Zeile 3: Daten loeschen
        row3 = tk.Frame(btn_frame, bg=bg)
        row3.pack(fill="x", pady=2)

        self.clean_btn = tk.Button(row3, text="\u2716  Daten loeschen",
                                   bg="#6b7280", fg="white",
                                   activebackground="#4b5563", activeforeground="white",
                                   command=self.make_clean, **btn_style)
        self.clean_btn.pack(fill="x")

        # Zeile 4: Statistiken
        row4 = tk.Frame(btn_frame, bg=bg)
        row4.pack(fill="x", pady=(6, 0))

        self.stats_btn = tk.Button(row4, text="\u2630  Statistiken anzeigen",
                                   bg="#1f2b3c", fg="white",
                                   activebackground="#374151", activeforeground="white",
                                   command=self.show_stats, **btn_style)
        self.stats_btn.pack(fill="x")

        # === KURZINFO (unten) ===
        bottom_frame = tk.Frame(self.root, bg=bg)
        bottom_frame.pack(fill="x", padx=16, pady=(8, 8), side="bottom")

        self.quick_stats = tk.Label(bottom_frame,
                                    text="Server nicht gestartet",
                                    font=("Segoe UI", 9), bg=bg, fg="#6b7280")
        self.quick_stats.pack()

    # ==============================
    # Server-Steuerung
    # ==============================
    def start_server(self):
        if self.server_thread is not None and self.server_thread.is_alive():
            messagebox.showwarning("Info", "Server laeuft bereits.")
            return

        try:
            self.server_thread = ServerThread()
            self.server_thread.start()
        except Exception as e:
            messagebox.showerror("Fehler", f"Server konnte nicht gestartet werden:\n{e}\n\n"
                                 f"Tipp: Port {SERVER_PORT} erfordert ggf. Administratorrechte.")
            self.server_thread = None
            return

        # IP aktualisieren (koennte sich geaendert haben)
        self.local_ip = get_local_ip()
        self.server_url = f"http://{self.local_ip}:{SERVER_PORT}"
        self.ip_label.config(text=f"{self.local_ip}:{SERVER_PORT}")

        self.status_dot.config(fg="#22c55e")
        self.status_label.config(text="Laeuft", fg="#22c55e")
        self.quick_stats.config(text=f"Erreichbar unter  {self.server_url}")
        self.start_quick_stats_update()

    def stop_server(self):
        if self.server_thread is None or not self.server_thread.is_alive():
            messagebox.showwarning("Info", "Kein Server laeuft.")
            return
        self.server_thread.shutdown()
        self.server_thread.join(timeout=5)
        self.server_thread = None

        self.status_dot.config(fg="#ef4444")
        self.status_label.config(text="Gestoppt", fg="#ef4444")
        self.quick_stats.config(text="Server nicht gestartet")
        messagebox.showinfo("Erfolg", "Server gestoppt.")

    def export_pdf(self):
        try:
            from export import create_pdf_from_json
            from datetime import datetime as _dt
            json_path = os.path.join(DATA_DIR, 'attendance_data.json')

            # Dateiname mit Datum + Uhrzeit: attendance_report_2026-04-20_09-00-14.pdf
            stamp = _dt.now().strftime("%Y-%m-%d_%H-%M-%S")
            pdf_filename = f"attendance_report_{stamp}.pdf"
            pdf_path = os.path.join(PROJECT_DIR, pdf_filename)

            create_pdf_from_json(json_path=json_path, pdf_path=pdf_path)

            # Export-Statistik fuer Log ermitteln
            self._log_export(pdf_path, json_path)

            messagebox.showinfo("Erfolg", f"PDF erstellt:\n{pdf_path}")
        except Exception as e:
            messagebox.showerror("Fehler", f"PDF konnte nicht erstellt werden:\n{e}")

    def _log_export(self, pdf_path, json_path):
        """Schreibt einen Eintrag in export_log.json im Datenverzeichnis."""
        try:
            from datetime import datetime as _dt
            # Statistiken aus Daten berechnen
            stats = {
                "persons_total": 0,
                "entries": 0,
                "checked_in": 0,
                "checked_out": 0,
                "used_break": 0,
                "final": 0,
                "roles": {},
            }
            if os.path.exists(json_path):
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                all_entries = []
                for role, entries in data.items():
                    stats["roles"][role] = len(entries)
                    all_entries.extend(entries)
                stats["entries"] = len(all_entries)
                stats["checked_in"]  = sum(1 for e in all_entries if e.get('checkin'))
                stats["checked_out"] = sum(1 for e in all_entries if e.get('checkout'))
                stats["used_break"]  = sum(1 for e in all_entries if e.get('break_start'))
                stats["final"]       = sum(1 for e in all_entries if e.get('final'))

            pdf_size = os.path.getsize(pdf_path) if os.path.exists(pdf_path) else 0

            entry = {
                "timestamp": _dt.now().isoformat(timespec='seconds'),
                "pdf_file": os.path.basename(pdf_path),
                "pdf_path": pdf_path,
                "pdf_size_bytes": pdf_size,
                "statistics": stats,
            }

            log_file = os.path.join(DATA_DIR, 'export_log.json')
            if os.path.exists(log_file):
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        logs = json.load(f)
                    if not isinstance(logs, list):
                        logs = []
                except Exception:
                    logs = []
            else:
                logs = []
            logs.append(entry)
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"WARNUNG: Export-Log konnte nicht geschrieben werden: {e}")

    def export_qr_code(self):
        """Speichert den aktuellen QR-Code als PNG-Datei im Projektverzeichnis."""
        try:
            import qrcode
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=10,
                border=2,
            )
            qr.add_data(self.server_url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            qr_path = os.path.join(PROJECT_DIR, 'qr_code.png')
            try:
                os.makedirs(PROJECT_DIR, exist_ok=True)
            except Exception:
                pass
            img.save(qr_path)
            messagebox.showinfo("Erfolg", f"QR-Code gespeichert:\n{qr_path}\n\nURL: {self.server_url}")
        except ImportError:
            messagebox.showerror("Fehler",
                                 "Das 'qrcode'-Paket ist nicht installiert.\n"
                                 "pip install qrcode[pil]")
        except Exception as e:
            messagebox.showerror("Fehler", f"QR-Code konnte nicht gespeichert werden:\n{e}")

    def make_clean(self):
        if self.server_thread is not None and self.server_thread.is_alive():
            messagebox.showwarning("Warnung", "Bitte zuerst den Server stoppen!")
            return
        if not messagebox.askyesno("Bestaetigung",
                                   "Wirklich attendance_data.json und\nattendance_log.json loeschen?"):
            return
        try:
            files = [os.path.join(DATA_DIR, "attendance_data.json"),
                     os.path.join(DATA_DIR, "attendance_log.json")]
            for f in files:
                if os.path.exists(f):
                    os.remove(f)
            messagebox.showinfo("Erfolg", "Dateien geloescht.")
        except Exception as e:
            messagebox.showerror("Fehler", str(e))

    # ==============================
    # QR-Code + Statistik Fenster
    # ==============================
    def show_qr_code(self):
        if self.qr_window and self.qr_window.window.winfo_exists():
            self.qr_window.window.lift()
            return
        self.qr_window = QRWindow(self.root, self.server_url)

    def show_stats(self):
        if self.server_thread is None or not self.server_thread.is_alive():
            messagebox.showwarning("Info", "Bitte zuerst den Server starten.")
            return
        if self.stats_window and self.stats_window.window.winfo_exists():
            self.stats_window.window.lift()
            return
        self.stats_window = StatsWindow(self.root, self.internal_url)

    # ==============================
    # Kurzstatistik in der Hauptansicht
    # ==============================
    def start_quick_stats_update(self):
        """Aktualisiert die Kurzstatistik in der Statusleiste."""
        if self.server_thread is None or not self.server_thread.is_alive():
            return
        try:
            import urllib.request
            url = f"{self.internal_url}/api/stats"
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=2) as resp:
                stats = json.loads(resp.read().decode("utf-8"))
            ci = stats.get("checked_in", 0)
            total = stats.get("total_persons", 0)
            final = stats.get("final", 0)
            clients = stats.get("connected_clients", 0)
            self.quick_stats.config(
                text=f"{clients} Geraete  |  {ci}/{total} eingetragen  |  {final} abgeschlossen"
            )
        except Exception:
            pass

        if self.server_thread and self.server_thread.is_alive():
            self.root.after(5000, self.start_quick_stats_update)

    # ==============================
    # Programm beenden
    # ==============================
    def close_program(self):
        if self.server_thread is not None and self.server_thread.is_alive():
            if not messagebox.askyesno("Server laeuft",
                                       "Server laeuft noch. Trotzdem beenden?"):
                return
            self.stop_server()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app_gui = ServerGUI(root)
    root.mainloop()
