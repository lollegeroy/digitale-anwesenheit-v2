"""Generate professional PDF documentation for Digitale Anwesenheit."""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

# --- Colors ---
PRIMARY = HexColor("#1a237e")       # Deep indigo
ACCENT = HexColor("#3949ab")        # Medium indigo
LIGHT_BG = HexColor("#e8eaf6")      # Light indigo background
DARK_TEXT = HexColor("#212121")
GRAY_TEXT = HexColor("#616161")
TABLE_HEADER = HexColor("#283593")
TABLE_ALT = HexColor("#f5f5f5")
BORDER = HexColor("#bdbdbd")
GREEN = HexColor("#2e7d32")
ORANGE = HexColor("#e65100")

# --- Page Setup ---
PAGE_W, PAGE_H = A4
LEFT_M = 2.2 * cm
RIGHT_M = 2.2 * cm
TOP_M = 2.5 * cm
BOT_M = 2.5 * cm


def header_footer(canvas, doc):
    """Draw header line and footer on each page."""
    canvas.saveState()
    # Header line
    canvas.setStrokeColor(PRIMARY)
    canvas.setLineWidth(1.5)
    canvas.line(LEFT_M, PAGE_H - TOP_M + 8 * mm, PAGE_W - RIGHT_M, PAGE_H - TOP_M + 8 * mm)
    # Header text
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY_TEXT)
    canvas.drawString(LEFT_M, PAGE_H - TOP_M + 10 * mm, "Digitale Anwesenheit - Dokumentation")
    canvas.drawRightString(PAGE_W - RIGHT_M, PAGE_H - TOP_M + 10 * mm, "Version 1.0")
    # Footer
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(LEFT_M, BOT_M - 5 * mm, PAGE_W - RIGHT_M, BOT_M - 5 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY_TEXT)
    canvas.drawString(LEFT_M, BOT_M - 12 * mm, "Digitale Anwesenheit")
    canvas.drawRightString(PAGE_W - RIGHT_M, BOT_M - 12 * mm, f"Seite {doc.page}")
    canvas.restoreState()


def first_page(canvas, doc):
    """Title page - no header/footer."""
    pass


def build_styles():
    """Build all paragraph styles."""
    s = {}

    s["title"] = ParagraphStyle(
        "Title", fontName="Helvetica-Bold", fontSize=32,
        textColor=PRIMARY, leading=38, alignment=TA_LEFT,
        spaceAfter=6
    )
    s["subtitle"] = ParagraphStyle(
        "Subtitle", fontName="Helvetica", fontSize=14,
        textColor=ACCENT, leading=20, alignment=TA_LEFT,
        spaceAfter=4
    )
    s["version"] = ParagraphStyle(
        "Version", fontName="Helvetica", fontSize=10,
        textColor=GRAY_TEXT, leading=14, alignment=TA_LEFT,
        spaceAfter=30
    )
    s["h1"] = ParagraphStyle(
        "H1", fontName="Helvetica-Bold", fontSize=20,
        textColor=PRIMARY, leading=26, spaceBefore=20, spaceAfter=10
    )
    s["h2"] = ParagraphStyle(
        "H2", fontName="Helvetica-Bold", fontSize=14,
        textColor=ACCENT, leading=20, spaceBefore=14, spaceAfter=6
    )
    s["h3"] = ParagraphStyle(
        "H3", fontName="Helvetica-Bold", fontSize=11,
        textColor=DARK_TEXT, leading=16, spaceBefore=10, spaceAfter=4
    )
    s["body"] = ParagraphStyle(
        "Body", fontName="Helvetica", fontSize=10,
        textColor=DARK_TEXT, leading=15, alignment=TA_JUSTIFY,
        spaceAfter=6
    )
    s["bullet"] = ParagraphStyle(
        "Bullet", fontName="Helvetica", fontSize=10,
        textColor=DARK_TEXT, leading=15, leftIndent=18,
        bulletIndent=6, spaceAfter=3
    )
    s["bullet2"] = ParagraphStyle(
        "Bullet2", fontName="Helvetica", fontSize=9.5,
        textColor=GRAY_TEXT, leading=14, leftIndent=36,
        bulletIndent=24, spaceAfter=2
    )
    s["code"] = ParagraphStyle(
        "Code", fontName="Courier", fontSize=9,
        textColor=DARK_TEXT, leading=13, leftIndent=12,
        backColor=HexColor("#f5f5f5"), borderPadding=4,
        spaceAfter=4
    )
    s["note"] = ParagraphStyle(
        "Note", fontName="Helvetica-Oblique", fontSize=9.5,
        textColor=GRAY_TEXT, leading=14, leftIndent=12,
        spaceAfter=6
    )
    s["caption"] = ParagraphStyle(
        "Caption", fontName="Helvetica", fontSize=9,
        textColor=GRAY_TEXT, leading=13, alignment=TA_CENTER,
        spaceAfter=10
    )
    return s


def colored_box(text, color=LIGHT_BG, text_color=DARK_TEXT, font_size=10):
    """Create a colored info box as a single-cell table."""
    style = ParagraphStyle(
        "BoxText", fontName="Helvetica", fontSize=font_size,
        textColor=text_color, leading=font_size + 5, alignment=TA_LEFT
    )
    p = Paragraph(text, style)
    t = Table([[p]], colWidths=[PAGE_W - LEFT_M - RIGHT_M - 10 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), color),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    return t


def section_divider():
    """Visual separator between sections."""
    return HRFlowable(
        width="100%", thickness=0.5, color=BORDER,
        spaceBefore=6, spaceAfter=6
    )


def build_pdf():
    out_path = os.path.join(os.path.dirname(__file__), "Anwesenheit_Dokumentation.pdf")
    doc = SimpleDocTemplate(
        out_path, pagesize=A4,
        leftMargin=LEFT_M, rightMargin=RIGHT_M,
        topMargin=TOP_M, bottomMargin=BOT_M
    )
    st = build_styles()
    story = []
    content_width = PAGE_W - LEFT_M - RIGHT_M

    # =========================================================================
    # TITLE PAGE
    # =========================================================================
    story.append(Spacer(1, 6 * cm))
    # Decorative line
    story.append(HRFlowable(width="40%", thickness=3, color=PRIMARY, spaceAfter=12))
    story.append(Paragraph("Digitale<br/>Anwesenheit", st["title"]))
    story.append(Paragraph("Digitales Anwesenheits-Erfassungssystem", st["subtitle"]))
    story.append(Spacer(1, 8 * mm))
    story.append(HRFlowable(width="30%", thickness=1.5, color=ACCENT, spaceAfter=16))
    story.append(Paragraph("Projektdokumentation &amp; Einrichtungsanleitung", st["version"]))
    story.append(Spacer(1, 3 * cm))

    # Info box on title page
    info_text = (
        "<b>Typ:</b> Event-Anwesenheitssystem mit Web-Interface<br/>"
        "<b>Plattform:</b> Windows (Installer oder Python)<br/>"
        "<b>Technologie:</b> Python / Flask / HTML5 / JavaScript<br/>"
        "<b>Version:</b> 1.0"
    )
    story.append(colored_box(info_text, color=LIGHT_BG))
    story.append(PageBreak())

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    story.append(Paragraph("Inhaltsverzeichnis", st["h1"]))
    story.append(Spacer(1, 4 * mm))
    toc_items = [
        ("1", "Projektbeschreibung"),
        ("2", "Funktionen im Detail"),
        ("3", "Systemanforderungen"),
        ("4", "Installation"),
        ("5", "Erste Einrichtung: persons.json"),
        ("6", "Bedienung"),
        ("7", "Web-Interface"),
        ("8", "Datenformate"),
        ("9", "Technische Details"),
    ]
    for num, title in toc_items:
        toc_style = ParagraphStyle(
            "TOC", fontName="Helvetica", fontSize=11,
            textColor=DARK_TEXT, leading=22, leftIndent=10
        )
        story.append(Paragraph(
            f'<font color="{PRIMARY.hexval()}">{num}.</font>&nbsp;&nbsp;{title}', toc_style
        ))
    story.append(PageBreak())

    # =========================================================================
    # 1. PROJEKTBESCHREIBUNG
    # =========================================================================
    story.append(Paragraph("1. Projektbeschreibung", st["h1"]))
    story.append(section_divider())
    story.append(Paragraph(
        "<b>Digitale Anwesenheit</b> ist ein vollwertiges digitales Anwesenheits-Erfassungssystem, "
        "das speziell f\u00fcr Veranstaltungen, Theaterproduktionen und Events entwickelt wurde. "
        "Es erm\u00f6glicht die l\u00fcckenlose Erfassung von Anwesenheitszeiten f\u00fcr "
        "Schauspieler, Bands, Techniker und das Organisations-Team \u2013 inklusive digitaler Unterschrift.",
        st["body"]
    ))
    story.append(Paragraph(
        "Das System besteht aus einer <b>Desktop-Anwendung</b> (Server-Steuerung) und einem "
        "<b>Web-Interface</b>, das von jedem Ger\u00e4t im selben Netzwerk \u00fcber den Browser "
        "erreichbar ist. Alle Daten werden lokal gespeichert \u2013 es wird keine Internetverbindung "
        "und kein externer Server ben\u00f6tigt.",
        st["body"]
    ))
    story.append(Spacer(1, 4 * mm))

    # Highlights box
    highlights = (
        "<b>Highlights auf einen Blick:</b><br/>"
        "\u2022 Rollenbasierte Zeiterfassung (Eintragen, Pause, Austragen)<br/>"
        "\u2022 Digitale Unterschrift per Touch oder Maus<br/>"
        "\u2022 Live-Statistiken und Ger\u00e4te-Tracking<br/>"
        "\u2022 PDF-Export f\u00fcr Dokumentation und Archivierung<br/>"
        "\u2022 QR-Code f\u00fcr schnellen Zugang per Smartphone<br/>"
        "\u2022 Vollst\u00e4ndiger Audit-Trail aller \u00c4nderungen"
    )
    story.append(colored_box(highlights, color=HexColor("#e8f5e9"), text_color=GREEN))
    story.append(PageBreak())

    # =========================================================================
    # 2. FUNKTIONEN IM DETAIL
    # =========================================================================
    story.append(Paragraph("2. Funktionen im Detail", st["h1"]))
    story.append(section_divider())

    features = [
        ("Rollenbasierte Anwesenheit",
         "Personen werden nach Rollen gruppiert (z.B. Schauspieler, Band, Technik, Orga-Team). "
         "Jede Rolle hat eine eigene Ansicht im Web-Interface."),
        ("Zeiterfassung",
         "Vier Zeitstempel pro Person: <b>Eintragen</b> (Check-in), <b>Mittag aus</b> (Pause-Start), "
         "<b>Mittag ein</b> (Pause-Ende) und <b>Austragen</b> (Check-out). "
         "Zeiten k\u00f6nnen automatisch (aktuelle Uhrzeit) oder manuell eingegeben werden."),
        ("Digitale Unterschrift",
         "Jede Person kann per Touch (Tablet/Handy) oder Maus unterschreiben. "
         "Die Unterschrift wird erst m\u00f6glich, wenn sowohl Ein- als auch Austragung erfasst sind. "
         "Unterschriebene Eintr\u00e4ge werden als <i>final</i> markiert und k\u00f6nnen nicht mehr bearbeitet werden."),
        ("Live-Statistiken",
         "Echtzeit-Dashboard mit: verbundene Ger\u00e4te, Gesamtpersonen, "
         "Ein-/Austragungen, Pausennutzung und finale Abgaben. Aktualisierung alle 3 Sekunden."),
        ("PDF-Export",
         "Generiert einen professionellen PDF-Bericht mit allen Anwesenheitsdaten, "
         "gruppiert nach Rollen, inklusive eingebetteter Unterschriften-Bilder."),
        ("QR-Code",
         "Der Server zeigt einen QR-Code, der direkt zur Anwesenheitsseite f\u00fchrt \u2013 "
         "ideal f\u00fcr schnellen Zugang per Smartphone."),
        ("Audit-Trail",
         "Jede \u00c4nderung wird mit Zeitstempel, IP-Adresse und Browser-Information protokolliert."),
        ("Datenbereinigung",
         'Die Funktion "Make Clean" l\u00f6scht alle Anwesenheitsdaten und '
         "bereitet das System f\u00fcr den n\u00e4chsten Veranstaltungstag vor."),
    ]

    for title, desc in features:
        story.append(Paragraph(f"<font color='{ACCENT.hexval()}'>\u25B6</font>&nbsp;&nbsp;<b>{title}</b>", st["h3"]))
        story.append(Paragraph(desc, st["body"]))

    story.append(PageBreak())

    # =========================================================================
    # 3. SYSTEMANFORDERUNGEN
    # =========================================================================
    story.append(Paragraph("3. Systemanforderungen", st["h1"]))
    story.append(section_divider())

    story.append(Paragraph("Server (Host-Computer)", st["h2"]))
    story.append(Paragraph("\u2022 Windows 10 oder h\u00f6her", st["bullet"]))
    story.append(Paragraph("\u2022 Port 80 muss verf\u00fcgbar sein (kein anderer Webserver aktiv)", st["bullet"]))
    story.append(Paragraph("\u2022 Netzwerkverbindung (LAN oder WLAN) zum selben Netzwerk wie die Clients", st["bullet"]))
    story.append(Paragraph("\u2022 Administratorrechte f\u00fcr die Installation", st["bullet"]))

    story.append(Paragraph("Clients (Endger\u00e4te)", st["h2"]))
    story.append(Paragraph("\u2022 Beliebiger moderner Browser (Chrome, Firefox, Safari, Edge)", st["bullet"]))
    story.append(Paragraph("\u2022 Smartphone, Tablet oder PC im selben Netzwerk", st["bullet"]))
    story.append(Paragraph("\u2022 Keine Installation auf den Clients erforderlich", st["bullet"]))

    story.append(Spacer(1, 4 * mm))
    story.append(colored_box(
        "<b>Hinweis:</b> F\u00fcr die Entwicklung/manuelle Installation wird zus\u00e4tzlich "
        "Python 3.10+ ben\u00f6tigt.",
        color=HexColor("#fff3e0"), text_color=ORANGE
    ))

    story.append(PageBreak())

    # =========================================================================
    # 4. INSTALLATION
    # =========================================================================
    story.append(Paragraph("4. Installation", st["h1"]))
    story.append(section_divider())

    story.append(Paragraph("Option A: Windows-Installer (Empfohlen)", st["h2"]))
    story.append(Paragraph(
        "Die einfachste Methode ist die Verwendung des mitgelieferten Installers:",
        st["body"]
    ))
    steps_a = [
        '<b>Schritt 1:</b> Datei <font face="Courier">AnwesenheitSetup.exe</font> starten',
        "<b>Schritt 2:</b> Installationsverzeichnis w\u00e4hlen (Standard: C:\\Program Files\\Anwesenheit)",
        "<b>Schritt 3:</b> Installation abschliessen \u2013 ein Desktop-Icon wird erstellt",
        '<b>Schritt 4:</b> <font face="Courier">gui.exe</font> \u00fcber das Desktop-Icon starten',
    ]
    for step in steps_a:
        story.append(Paragraph(f"\u2022 {step}", st["bullet"]))

    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Option B: Manuelle Installation (Entwickler)", st["h2"]))
    story.append(Paragraph(
        "F\u00fcr Entwickler oder wenn der Installer nicht verwendet werden soll:",
        st["body"]
    ))
    steps_b = [
        "Python 3.10 oder h\u00f6her installieren (python.org)",
        "Abh\u00e4ngigkeiten installieren:",
    ]
    for step in steps_b:
        story.append(Paragraph(f"\u2022 {step}", st["bullet"]))
    story.append(Paragraph("pip install -r requirements.txt", st["code"]))
    story.append(Paragraph("\u2022 Programm starten:", st["bullet"]))
    story.append(Paragraph("python gui.py", st["code"]))

    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Verzeichnisstruktur nach Installation", st["h2"]))
    struct = (
        '<font face="Courier" size="9">'
        "\u2502<br/>"
        "\u251c\u2500\u2500 gui.exe&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
        "&nbsp;&nbsp;&nbsp;&nbsp;<i>Hauptprogramm (Verkn\u00fcpfung)</i><br/>"
        "\u251c\u2500\u2500 gui.dist/&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
        "&nbsp;&nbsp;&nbsp;<i>Programmdateien</i><br/>"
        "\u251c\u2500\u2500 persons.json&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
        "&nbsp;&nbsp;<i>Konfiguration (Verkn\u00fcpfung)</i><br/>"
        "\u2514\u2500\u2500 attendance_report.pdf&nbsp;&nbsp;&nbsp;"
        "<i>Exportierte PDF (Verkn\u00fcpfung)</i>"
        "</font>"
    )
    story.append(colored_box(struct, color=TABLE_ALT))

    story.append(PageBreak())

    # =========================================================================
    # 5. ERSTE EINRICHTUNG: persons.json
    # =========================================================================
    story.append(Paragraph("5. Erste Einrichtung: persons.json", st["h1"]))
    story.append(section_divider())

    story.append(colored_box(
        "<b>Wichtig:</b> Bevor der Server zum ersten Mal gestartet wird, muss die Datei "
        "<font face='Courier'>persons.json</font> angepasst werden. Sie definiert alle Personen "
        "und ihre Rollen im System.",
        color=HexColor("#fff3e0"), text_color=ORANGE
    ))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Speicherort", st["h2"]))
    story.append(Paragraph(
        'Die Datei befindet sich im Installationsverzeichnis als <font face="Courier">persons.json</font> '
        "(Verkn\u00fcpfung). Die Original-Datei liegt unter "
        '<font face="Courier">gui.dist/persons.json</font>.',
        st["body"]
    ))

    story.append(Paragraph("Format", st["h2"]))
    story.append(Paragraph(
        "Die Datei ist eine JSON-Datei mit einer einfachen Struktur \u2013 eine Liste von Objekten "
        'mit je zwei Feldern: <font face="Courier">name</font> und '
        '<font face="Courier">role</font>.',
        st["body"]
    ))

    # JSON example
    json_example = (
        '<font face="Courier" size="9">'
        '[<br/>'
        '&nbsp;&nbsp;{ "name": "Beispiel 01",&nbsp;&nbsp;"role": "Schauspieler" },<br/>'
        '&nbsp;&nbsp;{ "name": "Beispiel 03",&nbsp;&nbsp;"role": "Band" },<br/>'
        '&nbsp;&nbsp;{ "name": "Beispiel 04", "role": "Orga-Team" },<br/>'
        '&nbsp;&nbsp;{ "name": "Beispiel 05",&nbsp;&nbsp;"role": "Technik" }<br/>'
        ']'
        '</font>'
    )
    story.append(colored_box(json_example, color=HexColor("#eceff1")))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Felder erkl\u00e4rt", st["h2"]))

    # Fields table
    fields_data = [
        ["Feld", "Typ", "Beschreibung"],
        ["name", "Text", "Vollst\u00e4ndiger Name der Person oder Gruppe"],
        ["role", "Text", "Rollenkategorie (bestimmt die Gruppierung)"],
    ]
    fields_table = Table(fields_data, colWidths=[3 * cm, 2.5 * cm, content_width - 5.5 * cm])
    fields_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("FONTNAME", (0, 1), (0, -1), "Courier"),
        ("BACKGROUND", (0, 1), (-1, 1), white),
        ("BACKGROUND", (0, 2), (-1, 2), TABLE_ALT),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(fields_table)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("Rollen / Gruppen", st["h2"]))
    story.append(Paragraph(
        "Gruppen werden <b>automatisch</b> aus den vorhandenen Rollen erzeugt. "
        "Es gibt keine feste Liste \u2013 jeder eindeutige Rollenname erzeugt eine eigene Gruppe "
        "auf der Startseite des Web-Interfaces.",
        st["body"]
    ))
    story.append(Paragraph(
        "Die mitgelieferte Beispiel-Konfiguration verwendet folgende Rollen:",
        st["body"]
    ))

    roles_data = [
        ["Rolle", "Anzahl", "Beispiele"],
        ["Schauspieler", "15", "Beispiel 01, Beispiel 02, Beispiel 07 ..."],
        ["Band", "8", "Beispiel 03, Beispiel 15, Beispiel 16 ..."],
        ["Orga-Team", "7", "Beispiel 04, Beispiel 21, Beispiel 22 ..."],
        ["Technik", "7", "Beispiel 05, Beispiel 06, Beispiel 30 ..."],
    ]
    roles_table = Table(roles_data, colWidths=[3.5 * cm, 2 * cm, content_width - 5.5 * cm])
    roles_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BACKGROUND", (0, 1), (-1, 1), white),
        ("BACKGROUND", (0, 2), (-1, 2), TABLE_ALT),
        ("BACKGROUND", (0, 3), (-1, 3), white),
        ("BACKGROUND", (0, 4), (-1, 4), TABLE_ALT),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(KeepTogether(roles_table))
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("Schritt-f\u00fcr-Schritt: JSON anpassen", st["h2"]))
    adjust_steps = [
        ('Datei <font face="Courier">persons.json</font> mit einem Texteditor \u00f6ffnen '
         "(z.B. Notepad, Notepad++, VS Code)"),
        "Alle vorhandenen Beispiel-Eintr\u00e4ge l\u00f6schen oder anpassen",
        ("F\u00fcr jede Person einen Eintrag anlegen mit Name und Rolle"),
        ("Darauf achten, dass die Rollennamen <b>exakt gleich geschrieben</b> sind "
         '(z.B. immer "Technik", nicht mal "Technik" und mal "technik")'),
        "Datei speichern (UTF-8 Encoding beibehalten!)",
        "Server starten \u2013 die neuen Personen erscheinen automatisch",
    ]
    for i, step in enumerate(adjust_steps, 1):
        story.append(Paragraph(
            f'<font color="{PRIMARY.hexval()}"><b>{i}.</b></font>&nbsp;&nbsp;{step}',
            st["bullet"]
        ))

    story.append(Spacer(1, 4 * mm))
    story.append(colored_box(
        "<b>Tipp:</b> Eigene Rollen k\u00f6nnen frei gew\u00e4hlt werden! "
        'Statt "Schauspieler" kann z.B. auch "Redner", "Moderator" oder "Helfer" verwendet werden. '
        "Jeder eindeutige Rollenname erzeugt automatisch eine eigene Kategorie.",
        color=HexColor("#e8f5e9"), text_color=GREEN
    ))

    story.append(PageBreak())

    # =========================================================================
    # 6. BEDIENUNG
    # =========================================================================
    story.append(Paragraph("6. Bedienung", st["h1"]))
    story.append(section_divider())

    story.append(Paragraph("Programmstart", st["h2"]))
    story.append(Paragraph(
        'Die Anwendung wird \u00fcber <font face="Courier">gui.exe</font> gestartet. '
        "Es \u00f6ffnet sich ein Steuerungsfenster mit vier Hauptfunktionen:",
        st["body"]
    ))

    # Buttons table
    buttons = [
        ["Funktion", "Beschreibung"],
        ["Start Server",
         "Startet den Webserver auf Port 80. Die Website ist danach \u00fcber die "
         "IP-Adresse des Host-Computers im Browser erreichbar."],
        ["Stop Server",
         "Beendet den Webserver. Daten werden gespeichert, die Website ist "
         "nicht mehr erreichbar."],
        ["Export PDF",
         "Erstellt einen PDF-Bericht aus den aktuellen Anwesenheitsdaten. "
         "Die PDF ist danach \u00fcber die Verkn\u00fcpfung im Hauptverzeichnis erreichbar."],
        ["Make Clean",
         "L\u00f6scht alle Anwesenheits- und Log-Daten. "
         "Bereitet das System f\u00fcr den n\u00e4chsten Tag vor. "
         "Server muss vorher gestoppt werden!"],
    ]
    # Wrap descriptions in Paragraphs for text wrapping
    btn_style = ParagraphStyle("BtnDesc", fontName="Helvetica", fontSize=9.5,
                               textColor=DARK_TEXT, leading=13)
    btn_name_style = ParagraphStyle("BtnName", fontName="Helvetica-Bold", fontSize=10,
                                    textColor=PRIMARY, leading=13)
    wrapped_buttons = [buttons[0]]
    for row in buttons[1:]:
        wrapped_buttons.append([
            Paragraph(row[0], btn_name_style),
            Paragraph(row[1], btn_style)
        ])
    btn_table = Table(wrapped_buttons, colWidths=[3.5 * cm, content_width - 3.5 * cm])
    btn_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("BACKGROUND", (0, 1), (-1, 1), white),
        ("BACKGROUND", (0, 2), (-1, 2), TABLE_ALT),
        ("BACKGROUND", (0, 3), (-1, 3), white),
        ("BACKGROUND", (0, 4), (-1, 4), TABLE_ALT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(btn_table)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("IP-Adresse herausfinden", st["h2"]))
    story.append(Paragraph(
        "Um die Website auf anderen Ger\u00e4ten aufzurufen, wird die IP-Adresse des Host-Computers ben\u00f6tigt:",
        st["body"]
    ))
    story.append(Paragraph(
        "\u2022 Das Programm zeigt die IP-Adresse und einen QR-Code nach dem Serverstart an",
        st["bullet"]
    ))
    story.append(Paragraph(
        "\u2022 Alternativ: <b>WIN+R</b> \u2192 <b>cmd</b> \u2192 Enter \u2192 <b>ipconfig</b> \u2192 Enter",
        st["bullet"]
    ))
    story.append(Paragraph(
        "\u2022 Die IPv4-Adresse (z.B. 192.168.1.100) im Browser eingeben",
        st["bullet"]
    ))

    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("Typischer Tagesablauf", st["h2"]))
    workflow = [
        '<font face="Courier">persons.json</font> einmalig anpassen (nur beim ersten Mal)',
        '<font face="Courier">gui.exe</font> starten',
        '"Start Server" klicken',
        "QR-Code an Teilnehmer verteilen oder IP-Adresse bekannt geben",
        "Teilnehmer tragen sich \u00fcber ihr Ger\u00e4t ein und aus",
        'Am Ende: "Export PDF" klicken f\u00fcr den Bericht',
        '"Stop Server" klicken',
        '"Make Clean" f\u00fcr den n\u00e4chsten Tag',
    ]
    for i, step in enumerate(workflow, 1):
        story.append(Paragraph(
            f'<font color="{PRIMARY.hexval()}"><b>{i}.</b></font>&nbsp;&nbsp;{step}',
            st["bullet"]
        ))

    story.append(PageBreak())

    # =========================================================================
    # 7. WEB-INTERFACE
    # =========================================================================
    story.append(Paragraph("7. Web-Interface", st["h1"]))
    story.append(section_divider())

    story.append(Paragraph("Startseite: Rollenauswahl", st["h2"]))
    story.append(Paragraph(
        "Nach dem Aufrufen der IP-Adresse im Browser erscheint eine \u00dcbersichtsseite mit "
        "allen verf\u00fcgbaren Rollen als klickbare Buttons. Ein Klick auf eine Rolle \u00f6ffnet "
        "die Anwesenheitstabelle f\u00fcr diese Gruppe.",
        st["body"]
    ))

    story.append(Paragraph("Anwesenheitstabelle", st["h2"]))
    story.append(Paragraph(
        "Die Tabelle zeigt alle Personen der gew\u00e4hlten Rolle mit folgenden Spalten:",
        st["body"]
    ))

    cols_data = [
        ["Spalte", "Beschreibung"],
        ["Name", "Name der Person (nicht editierbar)"],
        ["Eintragen", "Check-in Zeit (HH:MM)"],
        ["Mittag aus", "Beginn der Mittagspause"],
        ["Mittag ein", "Ende der Mittagspause"],
        ["Austragen", "Check-out Zeit (HH:MM)"],
        ["Unterschrift", "Status und Unterschrift-Button"],
    ]
    col_desc_style = ParagraphStyle("ColDesc", fontName="Helvetica", fontSize=9.5,
                                    textColor=DARK_TEXT, leading=13)
    wrapped_cols = [cols_data[0]]
    for row in cols_data[1:]:
        wrapped_cols.append([
            Paragraph(f"<b>{row[0]}</b>", col_desc_style),
            Paragraph(row[1], col_desc_style)
        ])
    cols_table = Table(wrapped_cols, colWidths=[3.5 * cm, content_width - 3.5 * cm])
    cols_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        *[("BACKGROUND", (0, i), (-1, i), white if i % 2 == 1 else TABLE_ALT)
          for i in range(1, len(cols_data))],
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(cols_table)
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Unterschrift-Status", st["h2"]))
    story.append(Paragraph(
        '\u2022 <b><font color="#e65100">unvollst\u00e4ndig</font></b> \u2013 '
        "Ein- oder Austragung fehlt noch", st["bullet"]
    ))
    story.append(Paragraph(
        '\u2022 <b><font color="#1a237e">unterschreiben</font></b> \u2013 '
        "Bereit zur Unterschrift (Button klickbar)", st["bullet"]
    ))
    story.append(Paragraph(
        '\u2022 <b><font color="#2e7d32">erledigt</font></b> \u2013 '
        "Unterschrieben und finalisiert (gesperrt)", st["bullet"]
    ))

    story.append(Spacer(1, 4 * mm))
    story.append(colored_box(
        "<b>Hinweis:</b> Wenn Zeiten nach dem Unterschreiben ge\u00e4ndert werden, "
        "wird die Unterschrift automatisch entfernt und muss erneut geleistet werden.",
        color=HexColor("#fff3e0"), text_color=ORANGE
    ))

    story.append(PageBreak())

    # =========================================================================
    # 8. DATENFORMATE
    # =========================================================================
    story.append(Paragraph("8. Datenformate", st["h1"]))
    story.append(section_divider())

    story.append(Paragraph("attendance_data.json", st["h2"]))
    story.append(Paragraph(
        "Speichert die aktuellen Anwesenheitsdaten, gruppiert nach Rollen. "
        "Wird automatisch erstellt und aktualisiert.",
        st["body"]
    ))
    data_fields = [
        ["Feld", "Typ", "Beschreibung"],
        ["name", "Text", "Name der Person"],
        ["role", "Text", "Rollenkategorie"],
        ["checkin", "Text", 'Check-in Zeit (Format: "HH:MM" oder leer)'],
        ["break_start", "Text", "Pausenbeginn"],
        ["break_end", "Text", "Pausenende"],
        ["checkout", "Text", "Check-out Zeit"],
        ["signed", "Boolean", "true wenn unterschrieben"],
        ["final", "Boolean", "true wenn finalisiert (gesperrt)"],
        ["signatureBase64", "Text", "Unterschrift als Base64-PNG"],
    ]
    df_style = ParagraphStyle("DFStyle", fontName="Helvetica", fontSize=9, leading=12)
    df_code = ParagraphStyle("DFCode", fontName="Courier", fontSize=9, leading=12)
    wrapped_df = [data_fields[0]]
    for row in data_fields[1:]:
        wrapped_df.append([
            Paragraph(row[0], df_code),
            Paragraph(row[1], df_style),
            Paragraph(row[2], df_style)
        ])
    df_table = Table(wrapped_df, colWidths=[3.5 * cm, 2.5 * cm, content_width - 6 * cm])
    df_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9.5),
        *[("BACKGROUND", (0, i), (-1, i), white if i % 2 == 1 else TABLE_ALT)
          for i in range(1, len(data_fields))],
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(df_table)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("attendance_log.json", st["h2"]))
    story.append(Paragraph(
        "Audit-Trail: Protokolliert jede \u00c4nderung mit Zeitstempel, IP-Adresse, "
        "Browser-Information und den ge\u00e4nderten Feldern (alt \u2192 neu).",
        st["body"]
    ))

    story.append(PageBreak())

    # =========================================================================
    # 9. TECHNISCHE DETAILS
    # =========================================================================
    story.append(Paragraph("9. Technische Details", st["h1"]))
    story.append(section_divider())

    story.append(Paragraph("Technologie-Stack", st["h2"]))

    tech_data = [
        ["Komponente", "Technologie"],
        ["Backend", "Python 3.12, Flask, Werkzeug"],
        ["Frontend", "HTML5, CSS3, Vanilla JavaScript"],
        ["Unterschriften", "Signature Pad 4.1.7 (Canvas-basiert)"],
        ["Desktop-GUI", "Tkinter (Python Standard-Bibliothek)"],
        ["PDF-Erzeugung", "ReportLab, Pillow"],
        ["QR-Code", "qrcode (Python-Bibliothek)"],
        ["Installer", "InnoSetup (Windows)"],
        ["Datenspeicher", "JSON-Dateien (kein Datenbank-Server n\u00f6tig)"],
    ]
    tech_table = Table(tech_data, colWidths=[3.5 * cm, content_width - 3.5 * cm])
    tech_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        *[("BACKGROUND", (0, i), (-1, i), white if i % 2 == 1 else TABLE_ALT)
          for i in range(1, len(tech_data))],
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(tech_table)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("API-Endpunkte", st["h2"]))
    api_data = [
        ["Methode", "Endpunkt", "Beschreibung"],
        ["GET", "/", "Startseite (Rollenauswahl)"],
        ["GET", "/attendance.html?role=X", "Anwesenheitstabelle f\u00fcr Rolle X"],
        ["GET", "/api/persons?role=X", "Personenliste (optional nach Rolle)"],
        ["GET", "/api/state?role=X", "Aktueller Anwesenheitsstatus"],
        ["GET", "/api/stats", "System-Statistiken"],
        ["POST", "/api/submit", "Anwesenheitsdaten senden"],
    ]
    api_code = ParagraphStyle("ApiCode", fontName="Courier", fontSize=9, leading=12)
    api_desc = ParagraphStyle("ApiDesc", fontName="Helvetica", fontSize=9.5, leading=13)
    wrapped_api = [api_data[0]]
    for row in api_data[1:]:
        wrapped_api.append([
            Paragraph(f"<b>{row[0]}</b>", api_desc),
            Paragraph(row[1], api_code),
            Paragraph(row[2], api_desc)
        ])
    api_table = Table(wrapped_api, colWidths=[2 * cm, 5.5 * cm, content_width - 7.5 * cm])
    api_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9.5),
        *[("BACKGROUND", (0, i), (-1, i), white if i % 2 == 1 else TABLE_ALT)
          for i in range(1, len(api_data))],
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(api_table)

    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Sicherheit &amp; Hinweise", st["h2"]))
    story.append(Paragraph(
        "\u2022 Der Server l\u00e4uft lokal \u2013 nur Ger\u00e4te im selben Netzwerk k\u00f6nnen zugreifen",
        st["bullet"]
    ))
    story.append(Paragraph(
        "\u2022 Alle Daten werden als JSON-Dateien im Programmverzeichnis gespeichert",
        st["bullet"]
    ))
    story.append(Paragraph(
        "\u2022 Thread-sichere Operationen sch\u00fctzen vor gleichzeitigen Schreibzugriffen",
        st["bullet"]
    ))
    story.append(Paragraph(
        "\u2022 UTF-8-Kodierung durchg\u00e4ngig \u2013 deutsche Umlaute voll unterst\u00fctzt",
        st["bullet"]
    ))
    story.append(Paragraph(
        "\u2022 Keine Internetverbindung erforderlich \u2013 das System funktioniert komplett offline",
        st["bullet"]
    ))

    # =========================================================================
    # BUILD
    # =========================================================================
    doc.build(story, onFirstPage=first_page, onLaterPages=header_footer)
    print(f"PDF erstellt: {out_path}")


if __name__ == "__main__":
    build_pdf()
