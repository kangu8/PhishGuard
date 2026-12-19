import csv
import textwrap
from datetime import UTC, datetime
from io import BytesIO, StringIO

from reportlab.pdfgen.canvas import Canvas

from backend.guidance import explanations


def indicators_csv(data):
    out = StringIO(newline="")
    writer = csv.writer(out, quoting=csv.QUOTE_ALL)
    writer.writerow(["type", "source", "value"])
    entries = [
        (
            "ip"
            if "[:]" in i["value"] or i["value"].replace("[.]", "").isdigit()
            else "domain",
            i["source"],
            i["value"],
        )
        for i in data["indicators"]
    ]
    entries.extend(
        ("sha256", "attachment", item["sha256"]) for item in data["attachments"]
    )
    for row in dict.fromkeys(entries):
        writer.writerow(
            [
                "'" + s
                if s.lstrip().startswith(("=", "+", "-", "@"))
                or s.startswith(("\t", "\r", "\n"))
                else s
                for s in row
            ]
        )
    return out.getvalue()


def describe(data, english):
    def tr(es, en):
        return en if english else es

    return {
        "rules": explanations(data, english),
        "risk": tr("Riesgo", "Risk"),
        "coverage": tr("Cobertura", "Coverage"),
        "auth": tr(
            "Autenticación declarada, sin verificar",
            "Declared authentication, unverified",
        ),
        "recommendation": tr(
            "Análisis local parcial. Comprueba el origen antes de continuar.",
            "Partial offline scan. Verify the source before proceeding.",
        )
        if data.get("format") in ("url", "pdf")
        or "unreadable_pdf" in data.get("coverage", [])
        else tr(
            "Falta el cuerpo legible del correo. Comprueba el mensaje por otro canal.",
            "The email has no readable body. Check the message through another channel.",
        )
        if data.get("level") == "unassessed"
        else tr(
            "Verifica al remitente por otro canal. La puntuación no garantiza seguridad.",
            "Verify the sender independently. The score cannot guarantee safety.",
        ),
        "evidence": tr("Evidencias", "Evidence"),
        "indicators": tr("Indicadores", "Indicators"),
        "attachments": tr("Adjuntos", "Attachments"),
        "optional": tr("Consultas externas omitidas", "External checks skipped"),
    }


def pdf(data, english):
    out = BytesIO()
    doc = Canvas(out, pagesize=(595, 842))
    doc.setTitle("PhishGuard")
    labels = describe(data, english)
    doc.setAuthor("PhishGuard")
    y = 0

    def new_page():
        nonlocal y
        if y:
            doc.showPage()
        doc.setFillColorRGB(0.11, 0.14, 0.14)
        doc.rect(0, 779, 595, 63, fill=1, stroke=0)
        doc.setFillColorRGB(1, 0.99, 0.96)
        doc.setFont("Helvetica-Bold", 19)
        doc.drawString(40, 805, "PhishGuard")
        doc.setFillColorRGB(0.98, 0.35, 0.23)
        doc.circle(152, 818, 3.8, fill=1, stroke=0)
        doc.setFillColorRGB(1, 0.99, 0.96)
        doc.setFont("Helvetica", 11)
        doc.drawRightString(552, 805, "Local report" if english else "Informe local")
        doc.setStrokeColorRGB(0.80, 0.82, 0.80)
        doc.line(40, 44, 552, 44)
        doc.setFont("Helvetica", 9)
        doc.setFillColorRGB(0.30, 0.33, 0.31)
        doc.drawString(
            40,
            28,
            "Private   /   Handle with care"
            if english
            else "Privado   /   Contiene datos sensibles",
        )
        doc.drawRightString(
            552, 28, ("Page " if english else "Página ") + str(doc.getPageNumber())
        )
        y = 750

    def line(value, title=False, *, prose=False, keep=0):
        nonlocal y
        font, size, step = (
            ("Helvetica-Bold", 13, 18)
            if title
            else ("Helvetica", 10.5, 14)
            if prose
            else ("Courier", 9.6, 13)
        )
        value = (
            str(value)
            .replace("→", "->")
            .encode("cp1252", "backslashreplace")
            .decode("cp1252")
        )
        width = 64 if title else 99 if prose else 87
        lines = textwrap.wrap(value, width)
        while any(doc.stringWidth(text, font, size) > 510 for text in lines):
            width -= 2
            lines = textwrap.wrap(value, width)
        if y < 62 + keep + (8 if title else 0):
            new_page()
        if title:
            y -= 7
        for part in lines:
            if y < 62:
                new_page()
            if title:
                doc.setFillColorRGB(0.65, 0.15, 0.07)
            else:
                doc.setFillColorRGB(0.10, 0.14, 0.14)
            doc.setFont(font, size)
            doc.drawString(40, y, part)
            y -= step

    def localized(code):
        if code in (
            "url_only",
            "pdf_limited",
            "pdf_error",
            "pdf_encrypted",
            "unreadable_pdf",
        ):
            return {
                "url_only": ("solo estructura de URL", "URL structure only"),
                "pdf_limited": (
                    "PDF sin renderizar ni OCR",
                    "PDF without rendering or OCR",
                ),
                "pdf_error": ("PDF incompleto", "incomplete PDF"),
                "pdf_encrypted": ("PDF cifrado", "encrypted PDF"),
                "unreadable_pdf": ("PDF sin contenido legible", "unreadable PDF"),
            }[code][int(english)]
        if code == "no_body":
            return "no readable message body" if english else "sin cuerpo legible"
        if code == "forwarded":
            return (
                "attached email without separate hash or verification"
                if english
                else "correo adjunto sin hash ni verificación propios"
            )
        if english:
            return code
        return {
            "low": "bajo",
            "bank details": "Datos bancarios",
            "card details": "Datos de tarjeta",
            "transfer + urgency + secrecy": "Transferencia urgente y confidencial",
            "gift cards + codes": "Tarjetas regalo y códigos",
            "PDF link": "Enlace en PDF",
            "PDF text": "Texto de PDF",
            "password": "Contraseña",
            "credentials": "Credenciales",
            "Embedded URL": "Destino incluido",
            "medium": "medio",
            "high": "alto",
            "critical": "crítico",
            "unassessed": "sin evaluar",
            "completed": "completa",
            "partial": "parcial",
            "image": "imagen omitida",
            "mime": "MIME incompleto",
            "attachment": "adjunto sin inspección interna",
            "link": "enlace no interpretable",
            "encoding": "codificación",
            "limit": "límite alcanzado",
            "msg_subset": "soporte MSG limitado",
            "opaque": "contenido omitido",
        }.get(code, code)

    line(data["subject"], True, keep=54)
    line(
        labels["risk"]
        + "   "
        + (str(data["score"]) + " / 100   " if data["score"] is not None else "")
        + localized(data["level"]).upper(),
        True,
    )
    line(
        labels["coverage"]
        + "   "
        + localized(data.get("status", ""))
        + "   "
        + ", ".join(map(localized, data["coverage"]))
    )
    line(labels["recommendation"], prose=True)
    line("ID   " + data.get("id", ""))
    if "created" in data:
        line(datetime.fromtimestamp(data["created"], UTC).isoformat())
    line("SHA-256   " + data.get("sha256", ""))
    line(
        ("Engine " if english else "Motor ")
        + data.get("engine", "")
        + "   /   "
        + data.get("ruleset", "v1")
    )
    line(labels["evidence"], True, keep=46)
    if not data["findings"]:
        line(
            "No scoring rules fired." if english else "Ninguna regla ha sumado puntos.",
            prose=True,
        )
    for f in sorted(data["findings"], key=lambda item: -item["points"]):
        line(
            "+" + str(f["points"]) + "   " + f["rule_id"] + "   /   " + f["source"],
            keep=44,
        )
        reason = labels["rules"].get(f["rule_id"])
        if reason:
            line(reason, prose=True)
        for value in f["evidence"]:
            line(localized(value))
        y -= 5
    if data.get("format") not in ("pdf", "url"):
        line(labels["auth"], True, keep=16)
        line(", ".join(data["authentication"]) or "-")
    line(labels["indicators"], True, keep=16)
    for i in data["indicators"]:
        line(localized(i["source"]) + "   " + i["value"])
    line(labels["attachments"] + " / QR", True, keep=30)
    if not data["attachments"] and not data["qr"]:
        line("-")
    for a in data["attachments"]:
        line(a["declared"] + " -> " + a["observed"] + "   " + str(a["size"]) + " B")
        line(a["sha256"])
    for code in data["qr"]:
        line(localized(code))
    line(labels["optional"], True)
    doc.save()
    return out.getvalue()
