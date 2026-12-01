from flask import Flask, request, jsonify, render_template
import json
import os
import sys
import threading
import re
from datetime import datetime, timezone

# ==============================
# Flask Setup
# ==============================
def _get_documents_dir():
    """Ermittelt den Documents-Ordner des aktuellen Benutzers.
    Versucht zuerst die Windows-API (fuer lokalisierte Pfade), dann Fallbacks."""
    # 1) Windows-API: SHGetFolderPath fuer den echten "Documents"-Ordner
    try:
        import ctypes
        from ctypes import wintypes
        CSIDL_PERSONAL = 5  # My Documents
        SHGFP_TYPE_CURRENT = 0
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        res = ctypes.windll.shell32.SHGetFolderPathW(
            None, CSIDL_PERSONAL, None, SHGFP_TYPE_CURRENT, buf
        )
        if res == 0 and buf.value:
            return buf.value
    except Exception:
        pass
    # 2) Fallback: ~/Documents
    home = os.path.expanduser('~')
    candidate = os.path.join(home, 'Documents')
    if os.path.isdir(candidate):
        return candidate
    return home


# ----- Pfade je nach Ausführungsumgebung -----
if getattr(sys, 'frozen', False) or '__compiled__' in globals():
    # Kompilierte EXE: Installationsverzeichnis (meist nur lesbar in Program Files)
    EXE_DIR = os.path.dirname(sys.executable)
    # Eingebettete Dateien (templates, static) im Temp-Ordner
    RESOURCE_DIR = os.path.dirname(__file__)

    # Persistente Daten in Dokumente\Anwesenheit\ (beschreibbar, fuer Nutzer sichtbar)
    PROJECT_DIR = os.path.join(_get_documents_dir(), 'Anwesenheit')
    BASE_DIR = os.path.join(PROJECT_DIR, 'data')
    try:
        os.makedirs(BASE_DIR, exist_ok=True)
    except Exception as e:
        print(f"WARNUNG: Konnte Datenverzeichnis nicht erstellen: {e}")
        PROJECT_DIR = EXE_DIR  # Fallback
        BASE_DIR = EXE_DIR
else:
    # Skript-Modus: Alles im gleichen Verzeichnis
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    EXE_DIR = BASE_DIR
    PROJECT_DIR = BASE_DIR
    RESOURCE_DIR = BASE_DIR

# Absolute Pfade für persistente Daten
DATA_FILE = os.path.join(BASE_DIR, 'attendance_data.json')
LOG_FILE = os.path.join(BASE_DIR, 'attendance_log.json')

# persons.json bevorzugt aus dem Datenverzeichnis (damit Nutzer sie anpassen koennen),
# sonst aus dem Installationsverzeichnis (mitgelieferte Standard-Konfiguration).
_persons_user = os.path.join(BASE_DIR, 'persons.json')
_persons_install = os.path.join(EXE_DIR, 'persons.json')
if os.path.exists(_persons_user):
    PERSONS_FILE = _persons_user
elif os.path.exists(_persons_install):
    PERSONS_FILE = _persons_install
    # Beim ersten Start in das Datenverzeichnis kopieren, damit der Nutzer sie editieren kann
    try:
        import shutil
        shutil.copy2(_persons_install, _persons_user)
        PERSONS_FILE = _persons_user
        print(f"persons.json wurde nach {_persons_user} kopiert. Bitte dort anpassen.")
    except Exception as e:
        print(f"WARNUNG: persons.json konnte nicht ins Datenverzeichnis kopiert werden: {e}")
else:
    PERSONS_FILE = _persons_user  # Wird beim Laden als "nicht gefunden" behandelt

print(f"Projektverzeichnis: {PROJECT_DIR}")
print(f"Datenverzeichnis:   {BASE_DIR}")
print(f"Personenkonfig:     {PERSONS_FILE}")

app = Flask(__name__,
            static_folder=os.path.join(RESOURCE_DIR, 'static'),
            template_folder=os.path.join(RESOURCE_DIR, 'templates'))

# Lock für thread-sichere Dateizugriffe
data_lock = threading.Lock()

# Verbindungs-Tracking: {ip: letzter_zeitstempel}
connected_clients = {}
clients_lock = threading.Lock()
CONNECTION_TIMEOUT = 30  # Sekunden bis ein Client als "disconnected" gilt


# ==============================
# Hilfsfunktionen (mit UTF-8 Unterstützung)
# ==============================
def load_persons():
    """Lädt die Personenliste mit UTF-8 Kodierung."""
    try:
        with open(PERSONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"WARNUNG: {PERSONS_FILE} nicht gefunden. Leere Liste wird verwendet.")
        return []
    except json.JSONDecodeError as e:
        print(f"WARNUNG: {PERSONS_FILE} ist fehlerhaft: {e}")
        return []


# Zeitformat-Validierung (HH:MM)
TIME_PATTERN = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')


def is_valid_time(value):
    """Prüft ob ein String ein gültiges Zeitformat HH:MM hat."""
    if not value or value.strip() == '':
        return True  # Leere Werte sind erlaubt
    return bool(TIME_PATTERN.match(value.strip()))


def load_data():
    """Lädt die Anwesenheitsdaten mit UTF-8 Kodierung. Muss unter data_lock aufgerufen werden."""
    if not os.path.exists(DATA_FILE):
        data = {}
        persons = load_persons()
        for role in set(p['role'] for p in persons):
            data[role] = []
        return data

    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_data(data):
    """Speichert die Anwesenheitsdaten mit UTF-8 Kodierung. Muss unter data_lock aufgerufen werden."""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def append_log(entry):
    """Fügt einen Log-Eintrag hinzu. Muss unter data_lock aufgerufen werden."""
    if not os.path.exists(LOG_FILE):
        logs = []
    else:
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            logs = json.load(f)

    logs.append(entry)

    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)


def update_or_create_entry(role, name, new_entry, meta):
    data = load_data()

    if role not in data:
        data[role] = []

    role_data = data[role]
    old_entry = None

    for i, entry in enumerate(role_data):
        if entry['name'] == name:
            old_entry = entry.copy()
            role_data[i].update(new_entry)
            break
    else:
        role_data.append(new_entry)

    save_data(data)

    # Änderungen ermitteln
    changes = {}

    if old_entry:
        for key in new_entry:
            if old_entry.get(key) != new_entry.get(key):
                changes[key] = {
                    "old": old_entry.get(key),
                    "new": new_entry.get(key)
                }
    else:
        changes = {"created": True}

    # Log-Eintrag erstellen
    log_entry = {
        "name": name,
        "role": role,
        "timestamp": meta["timestamp"],
        "ip": meta["ip"],
        "user_agent": meta["user_agent"],
        "changes": changes
    }

    append_log(log_entry)


# ==============================
# Verbindungs-Tracking
# ==============================
@app.before_request
def track_client():
    """Trackt aktive Client-Verbindungen anhand der IP.
    /api/stats wird NICHT gezaehlt (wird vom GUI selbst abgefragt)."""
    if request.path == '/api/stats':
        return
    ip = request.remote_addr
    if ip and ip != '127.0.0.1':
        with clients_lock:
            connected_clients[ip] = datetime.now(timezone.utc).timestamp()


def get_active_client_count():
    """Gibt die Anzahl der aktiven Clients zurueck."""
    now = datetime.now(timezone.utc).timestamp()
    with clients_lock:
        # Alte Eintraege entfernen
        expired = [ip for ip, ts in connected_clients.items() if now - ts > CONNECTION_TIMEOUT]
        for ip in expired:
            del connected_clients[ip]
        return len(connected_clients)


# ==============================
# HTML Routen
# ==============================
@app.route('/')
def root():
    return render_template('index.html')


@app.route('/attendance.html')
def attendance():
    return render_template('attendance.html')


# ==============================
# API-Routen
# ==============================
@app.route('/api/persons', methods=['GET'])
def get_persons():
    role = request.args.get('role')
    persons = load_persons()

    if role:
        filtered = [p for p in persons if p['role'] == role]
    else:
        filtered = persons

    return jsonify(filtered)


@app.route('/api/state', methods=['GET'])
def get_state():
    role = request.args.get('role')
    if not role:
        return jsonify({'error': 'role missing'}), 400

    with data_lock:
        data = load_data()

    role_data = data.get(role, [])
    persons_in_role = [p for p in load_persons() if p['role'] == role]

    result = []

    for p in persons_in_role:
        found = next((entry for entry in role_data if entry['name'] == p['name']), None)

        if found:
            result.append({
                'name': found['name'],
                'checkin': found.get('checkin', ''),
                'break_start': found.get('break_start', ''),
                'break_end': found.get('break_end', ''),
                'checkout': found.get('checkout', ''),
                'signed': found.get('signed', False),
                'final': found.get('final', False)
            })
        else:
            result.append({
                'name': p['name'],
                'checkin': '',
                'break_start': '',
                'break_end': '',
                'checkout': '',
                'signed': False,
                'final': False
            })

    return jsonify(result)


@app.route('/api/submit', methods=['POST'])
def submit():
    try:
        data = request.get_json()

        if not data or 'submissions' not in data:
            return jsonify({'error': 'invalid payload'}), 400

        submissions = data['submissions']

        # Zeitfelder validieren
        time_fields = ['checkin', 'break_start', 'break_end', 'checkout']
        for sub in submissions:
            for field in time_fields:
                value = sub.get(field, '')
                if not is_valid_time(value):
                    return jsonify({'error': f'Ungültiges Zeitformat in {field}: {value}'}), 400

        ip = request.remote_addr
        user_agent = request.headers.get('User-Agent', '')
        timestamp = datetime.now(timezone.utc).isoformat()

        meta = {
            "ip": ip,
            "user_agent": user_agent,
            "timestamp": timestamp
        }

        with data_lock:
            for sub in submissions:
                role = sub.get('role')
                name = sub.get('name')

                if not role or not name:
                    continue

                entry = {
                    'name': name,
                    'role': role,
                    'checkin': sub.get('checkin', ''),
                    'break_start': sub.get('break_start', ''),
                    'break_end': sub.get('break_end', ''),
                    'checkout': sub.get('checkout', ''),
                    'signed': sub.get('signed', False),
                    'final': sub.get('final', False),
                    'signatureBase64': sub.get('signatureBase64', None)
                }

                if entry['final']:
                    entry['signed'] = True

                update_or_create_entry(role, name, entry, meta)

        return jsonify({'status': 'ok'})
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        print(f"SUBMIT ERROR: {error_msg}", flush=True)
        return jsonify({'error': str(e), 'traceback': error_msg}), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Liefert Statistiken fuer das GUI-Dashboard."""
    persons = load_persons()
    total_persons = len(persons)

    with data_lock:
        data = load_data()

    # Alle Eintraege aus allen Rollen sammeln
    all_entries = []
    for role_entries in data.values():
        all_entries.extend(role_entries)

    entries_count = len(all_entries)
    checked_in = sum(1 for e in all_entries if e.get('checkin'))
    checked_out = sum(1 for e in all_entries if e.get('checkout'))
    on_break = sum(1 for e in all_entries if e.get('break_start') and not e.get('break_end'))
    used_break = sum(1 for e in all_entries if e.get('break_start'))
    final_count = sum(1 for e in all_entries if e.get('final'))
    missing = total_persons - checked_in

    return jsonify({
        'connected_clients': get_active_client_count(),
        'total_persons': total_persons,
        'entries': entries_count,
        'checked_in': checked_in,
        'checked_out': checked_out,
        'on_break': on_break,
        'used_break': used_break,
        'final': final_count,
        'missing': missing
    })


# ==============================
# Start
# ==============================
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80, debug=False)