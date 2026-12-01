# Digitale Anwesenheit

> Digitales Anwesenheits-Erfassungssystem fuer Veranstaltungen, Theaterproduktionen und Events - mit Rollenverwaltung, Zeiterfassung, digitaler Unterschrift und PDF-Export.

[![Platform](https://img.shields.io/badge/platform-Windows-blue.svg)](#)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Die Anwendung laeuft komplett **offline**: Sie startet einen lokalen Webserver, zu dem sich Smartphones, Tablets und Laptops per WLAN verbinden. Jede Person traegt ihre Anwesenheit selbst ein und unterschreibt digital. Am Ende wird ein PDF-Bericht exportiert.

---

## Inhaltsverzeichnis

- [Features](#features)
- [Screenshots / Architektur](#screenshots--architektur)
- [Schnellstart](#schnellstart)
  - [Variante A - Installer](#variante-a---installer-empfohlen)
  - [Variante B - Aus dem Quellcode](#variante-b---aus-dem-quellcode)
- [Nutzung](#nutzung)
- [Konfiguration (`persons.json`)](#konfiguration-personsjson)
- [Daten- und PDF-Ablage](#daten--und-pdf-ablage)
- [Eigenen Build erstellen](#eigenen-build-erstellen)
- [Projektstruktur](#projektstruktur)
- [API-Endpunkte](#api-endpunkte)
- [Technologie-Stack](#technologie-stack)
- [Troubleshooting](#troubleshooting)
- [Lizenz](#lizenz)

---

## Features

- 🧑‍🎤 **Rollenbasierte Anwesenheit** - Personen werden nach frei definierbaren Rollen gruppiert (Schauspieler, Band, Technik, Orga-Team ...).
- ⏱️ **Vier Zeitstempel** pro Person: Eintragen, Mittag aus, Mittag ein, Austragen (automatisch oder manuell).
- ✍️ **Digitale Unterschrift** per Touch oder Maus, **Fullscreen-Modus** auf dem Smartphone mit optimierter Touch-Reaktion (kein Zoom, kein Scrollen).
- 📊 **Live-Statistiken** im Server-Fenster: verbundene Geraete, Ein-/Austragungen, Pausen, finale Abgaben.
- 📄 **PDF-Export** mit Zeitstempel im Dateinamen und eingebetteten Unterschriften.
- 📝 **Export-Log** - jeder Export wird mit Statistik protokolliert.
- 🔗 **QR-Code-Export** - als PNG zur Weitergabe oder fuer Druck-Poster.
- 📱 **Responsive Web-Interface** - funktioniert auf Smartphone, Tablet und Desktop ohne Installation beim Client.
- 🔐 **Audit-Trail** - jede Aenderung wird mit Zeitstempel, IP und User-Agent geloggt.
- 🌐 **Offline** - keine Internetverbindung noetig, keine externe Cloud, keine Datenbank.

---

## Screenshots / Architektur

```
┌──────────────────────┐        ┌──────────────────────────┐
│  Host-PC (Windows)   │        │  Clients (WLAN)          │
│                      │        │                          │
│  ┌────────────────┐  │  WLAN  │  📱 Smartphone           │
│  │ gui.exe (Ctrl) │──┼───────▶│  💻 Laptop-Browser       │
│  ├────────────────┤  │        │  📲 Tablet               │
│  │ Flask-Server   │  │        │                          │
│  │ Port 80        │  │        │  (nur Browser, keine     │
│  └────────────────┘  │        │   Installation)          │
└──────────────────────┘        └──────────────────────────┘
          │
          ▼
  %USERPROFILE%\Documents\Anwesenheit\
      ├── attendance_report_YYYY-MM-DD_HH-MM-SS.pdf
      ├── qr_code.png
      └── data\
          ├── persons.json
          ├── attendance_data.json
          ├── attendance_log.json
          └── export_log.json
```

---

## Schnellstart

### Variante A - Installer (empfohlen)

1. Neueste `AnwesenheitSetup-*.exe` unter [Releases](../../releases) herunterladen.
2. Ausfuehren und dem Installer folgen (Administratorrechte noetig, da in Program Files installiert wird).
3. Desktop-Icon anklicken - die App startet.
4. **Vor dem ersten Live-Einsatz:** `persons.json` in `Dokumente\Anwesenheit\data\` anpassen (siehe [Konfiguration](#konfiguration-personsjson)).

### Variante B - Aus dem Quellcode

```bat
git clone https://github.com/<USER>/digitale-anwesenheit.git
cd digitale-anwesenheit
scripts\install-deps.bat
scripts\run-dev.bat
```

Benoetigt **Python 3.10+**. Port 80 muss frei sein (ggf. Admin-Rechte).

---

## Nutzung

Nach dem Start oeffnet sich das Kontrollfenster:

```
┌──────────────────────────────────────────┐
│ Anwesenheit Server          [▢ QR]       │
├──────────────────────────────────────────┤
│ Adresse: 192.168.1.100:80     ● Laeuft   │
│                                          │
│ [▶ Server starten] [■ Server stoppen]    │
│ [⤓ PDF exportieren][⦆ QR-Code speichern] │
│ [✖ Daten loeschen]                       │
│ [≡ Statistiken anzeigen]                 │
└──────────────────────────────────────────┘
```

### Typischer Tagesablauf

1. **App starten** → *Server starten* klicken.
2. **QR-Code** per Button anzeigen oder als PNG exportieren → an die Teilnehmenden weitergeben.
3. Teilnehmende **scannen den QR-Code**, waehlen ihre **Rolle** und tragen Ein-/Austragungen ein, unterschreiben.
4. Am Ende **PDF exportieren** (landet in `Dokumente\Anwesenheit\`).
5. **Daten loeschen** → fertig fuer den naechsten Tag.

### Unterschrift auf dem Smartphone

Der Unterschrifts-Dialog oeffnet sich **Fullscreen**, sperrt Scroll/Zoom und schliesst ueber das **×** oben rechts. Bei Hochformat erscheint automatisch ein Hinweis, das Handy querzulegen. Buttons: *Loeschen*, *Rueckgaengig* (einen Strich zurueck), *Bestaetigen*.

---

## Konfiguration (`persons.json`)

Beispiel unter [`config/persons.example.json`](config/persons.example.json):

```json
[
  { "name": "Beispiel 01",  "role": "Schauspieler" },
  { "name": "Beispiel 03",  "role": "Band" },
  { "name": "Beispiel 04", "role": "Orga-Team" },
  { "name": "Beispiel 05",  "role": "Technik" }
]
```

- **`name`** (String): Anzeigename der Person oder Gruppe.
- **`role`** (String): Rollenkategorie. Wird automatisch gruppiert - jeder neue Rollenname erzeugt eine eigene Kategorie.
- Datei muss **UTF-8-kodiert** sein (Umlaute werden voll unterstuetzt).

Beim ersten Start kopiert die App die mitgelieferte `persons.json` in `Dokumente\Anwesenheit\data\persons.json`. **Dort** bearbeiten, nicht im Installationsverzeichnis.

---

## Daten- und PDF-Ablage

Alle Laufzeit-Daten liegen in einem vom Benutzer beschreibbaren Ordner:

```
%USERPROFILE%\Documents\Anwesenheit\
├── attendance_report_2026-04-20_09-00-14.pdf   ← jeder PDF-Export
├── qr_code.png                                 ← zuletzt exportierter QR-Code
└── data\
    ├── persons.json                            ← Personenkonfiguration (editierbar)
    ├── attendance_data.json                    ← aktuelle Anwesenheiten
    ├── attendance_log.json                     ← Audit-Trail (jede Aenderung)
    └── export_log.json                         ← Protokoll aller Exporte
```

Damit sind die Daten **keine Admin-Rechte-Falle** mehr und fuer den Nutzer sichtbar im Dokumente-Ordner.

---

## Eigenen Build erstellen

Benoetigt:

- Python 3.10+
- `scripts\install-deps.bat` einmalig (installiert Flask, ReportLab, Nuitka, qrcode, Pillow, Werkzeug, Zstandard)
- [InnoSetup 6](https://jrsoftware.org/isinfo.php) fuer den Installer

Dann einfach:

```bat
scripts\build.bat
```

Das Skript:

1. Kompiliert `src/gui.py` mit **Nuitka** (standalone, Tkinter-Plugin, eingebettete `templates/` und `static/`).
2. Ruft **InnoSetup** auf (`installer/setup.iss`) und baut `dist/AnwesenheitSetup-<VERSION>.exe`.

Zwischendurch aufraeumen: `scripts\clean.bat`.

---

## Projektstruktur

```
digitale-anwesenheit/
├── src/                        # Python-Quellcode + Flask-Assets
│   ├── app.py                  # Flask-Server (API-Routen)
│   ├── gui.py                  # Tkinter-GUI (Serversteuerung)
│   ├── export.py               # PDF-Erzeugung
│   ├── templates/              # Jinja2-HTML-Templates
│   │   ├── index.html
│   │   └── attendance.html
│   └── static/                 # CSS / JS / Icons
│       ├── css/
│       ├── js/
│       └── favicon.ico
│
├── config/
│   └── persons.example.json    # mitgelieferte Default-Konfiguration
│
├── installer/
│   └── setup.iss               # InnoSetup-Skript
│
├── scripts/
│   ├── build.bat               # Nuitka + InnoSetup in einem Rutsch
│   ├── run-dev.bat             # Start ohne Kompilierung (python gui.py)
│   ├── install-deps.bat        # pip install -r requirements.txt
│   └── clean.bat               # Build-Artefakte loeschen
│
├── assets/                     # Icons (Repo-Assets, nicht Runtime)
│   ├── icon.ico
│   └── icon-original.png
│
├── docs/
│   ├── Anwesenheit_Dokumentation.pdf
│   └── create_doc_pdf.py       # regeneriert die Doku-PDF
│
├── build/                      # (generiert) Nuitka-Output
├── dist/                       # (generiert) Installer-Output
│
├── README.md
├── LICENSE
├── requirements.txt
└── .gitignore
```

---

## API-Endpunkte

| Methode | Pfad                           | Beschreibung                                  |
|---------|--------------------------------|-----------------------------------------------|
| GET     | `/`                            | Startseite (Rollenauswahl)                    |
| GET     | `/attendance.html?role=<X>`    | Anwesenheitstabelle fuer Rolle `X`            |
| GET     | `/api/persons[?role=<X>]`      | Personenliste (optional gefiltert)            |
| GET     | `/api/state?role=<X>`          | Aktueller Anwesenheitszustand fuer Rolle `X`  |
| GET     | `/api/stats`                   | System-Statistik fuer das Dashboard           |
| POST    | `/api/submit`                  | Anwesenheitsdaten speichern (Body: JSON)      |

Alle Antworten sind `application/json; charset=utf-8`.

---

## Technologie-Stack

- **Python 3.10+**, **Flask**, **Werkzeug** (Backend)
- **Tkinter** (Desktop-GUI, Standard-Bibliothek)
- **ReportLab** + **Pillow** (PDF-Erzeugung)
- **qrcode[pil]** (QR-Code-Erzeugung)
- **signature_pad 4.1.7** (Canvas-Unterschrift, via CDN)
- **Nuitka** (Python-zu-EXE-Compiler)
- **InnoSetup 6** (Windows-Installer)
- **Vanilla JavaScript + CSS** (Frontend, keine Frameworks)

---

## Troubleshooting

| Problem | Loesung |
|--------|---------|
| `Port 80 in use` beim Starten | Anderen Webserver (Skype, IIS, Apache) beenden oder Admin-Rechte geben. |
| Keine Unterschrift moeglich auf dem Handy | Erst *Eintragen* UND *Austragen* ausfuellen - dann wird der Button aktiv. |
| `PermissionError` beim Speichern | Sollte mit Dokumente-Ordner nicht mehr passieren. Ggf. pruefen, ob `Dokumente\Anwesenheit\data\` existiert und beschreibbar ist. |
| App zeigt Geister-Geraet in der Statistik | Das GUI pollt intern ueber `127.0.0.1` - sollte nicht mehr passieren. Falls doch, Server stoppen und neu starten. |
| Unterschriften-Pinsel haengt auf dem Handy | Sollte mit dem Fullscreen-Modus behoben sein. Falls nicht: Browser-Cache leeren (Strg+F5) oder Chrome/Firefox verwenden. |
| InnoSetup nicht gefunden | `ISCC.exe` muss im PATH liegen oder InnoSetup 6 im Standardpfad installiert sein. |

---

## Lizenz

MIT - siehe [LICENSE](LICENSE).

---

## Autor & Credits

- Entwicklung: **Ghost**
- Unterschriften-Library: [szimek/signature_pad](https://github.com/szimek/signature_pad)
- Icon-Grafik: siehe `assets/icon-original.png`

## PHP-Version für Apache und Raspberry Pi

Die neue PHP-/SQLite-Version und die Einrichtungs-, Migrations- und Sicherheitshinweise befinden sich unter [`php/README.md`](php/README.md). Die bisherige Python-Version bleibt im Repository erhalten.

## Docker auf dem Raspberry Pi

Eine ARM64-fähige Docker-/Compose-Konfiguration mit persistentem SQLite-Volume und optionaler Host-Abschaltung ist in [`docker/README.md`](docker/README.md) beschrieben.
