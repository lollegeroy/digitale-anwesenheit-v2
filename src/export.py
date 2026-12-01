import json
import base64
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Image
)

from PIL import Image as PILImage


def create_pdf_from_json(
    json_path="attendance_data.json",
    pdf_path="attendance_report.pdf"
):
    """
    Erstellt eine PDF aus der attendance_data.json.
    :param json_path: Pfad zur JSON-Datei (absolut oder relativ)
    :param pdf_path: Pfad zur Ausgabe-PDF
    """
    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    # JSON laden
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for group_name, persons in data.items():
        story.append(Paragraph(f"Gruppe: {group_name}", styles["Heading2"]))
        story.append(Paragraph("<br/>", styles["Normal"]))

        if not persons:
            story.append(Paragraph("Keine Einträge in dieser Gruppe.", styles["Normal"]))
            story.append(PageBreak())
            continue

        header = [
            "Name",
            "Check-in",
            "Pause Start",
            "Pause Ende",
            "Check-out",
            "Unterschrift"
        ]

        table_data = [header]

        for person in persons:
            name = person.get("name", "")
            checkin = person.get("checkin", "")
            break_start = person.get("break_start", "")
            break_end = person.get("break_end", "")
            checkout = person.get("checkout", "")
            signed = person.get("signed", False)
            signature_b64 = person.get("signatureBase64")

            signature_cell = ""

            # Signatur verarbeiten
            if signature_b64:
                try:
                    # data:image/... entfernen
                    if signature_b64.startswith("data:image"):
                        signature_b64 = signature_b64.split(",", 1)[1]

                    # Base64 Padding korrigieren
                    missing_padding = len(signature_b64) % 4
                    if missing_padding:
                        signature_b64 += "=" * (4 - missing_padding)

                    # Dekodieren
                    img_data = base64.b64decode(signature_b64)

                    # Mit Pillow öffnen
                    pil_img = PILImage.open(BytesIO(img_data))

                    # Transparenz entfernen
                    if pil_img.mode in ("RGBA", "LA"):
                        background = PILImage.new("RGB", pil_img.size, (255, 255, 255))
                        background.paste(pil_img, mask=pil_img.split()[-1])
                        pil_img = background
                    else:
                        pil_img = pil_img.convert("RGB")

                    # Originalgröße holen
                    original_width, original_height = pil_img.size

                    # Sicherheit gegen fehlerhafte Bilder
                    if not original_width or not original_height:
                        raise ValueError("Ungültige Bildgröße")

                    # Das Bild muss in beide Abmessungen der Tabellenzelle passen.
                    # Insbesondere Handy-Canvases können sehr breit sein.
                    max_width, max_height = 86, 40
                    scale = min(max_width / original_width, max_height / original_height)
                    target_width = original_width * scale
                    target_height = original_height * scale

                    # Neu speichern
                    clean_buffer = BytesIO()
                    pil_img.save(clean_buffer, format="PNG")
                    clean_buffer.seek(0)

                    # ReportLab Image erzeugen
                    img = Image(
                        clean_buffer,
                        width=target_width,
                        height=target_height
                    )

                    signature_cell = img

                except Exception as e:
                    print("Signatur-Fehler:", e)
                    signature_cell = "⚠"

            elif signed:
                signature_cell = "✓"

            row = [
                name,
                checkin,
                break_start,
                break_end,
                checkout,
                signature_cell
            ]

            table_data.append(row)

        col_widths = [110, 58, 58, 58, 58, 94]

        table = Table(
            table_data,
            colWidths=col_widths,
            repeatRows=1
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8),
            ("FONTSIZE", (0, 1), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ]))

        story.append(table)
        story.append(PageBreak())

    doc.build(story)


if __name__ == "__main__":
    # Bei direktem Aufruf Standard-Pfade verwenden
    create_pdf_from_json()