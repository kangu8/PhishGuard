import textwrap
from datetime import UTC, datetime
from io import BytesIO

from reportlab.pdfgen.canvas import Canvas


def describe(data, english):
    def tr(es, en):
        return en if english else es

    return {
        "risk": tr("Riesgo", "Risk"),
        "coverage": tr("Cobertura", "Coverage"),
        "auth": tr(
            "Autenticación declarada, sin verificar",
            "Declared authentication, unverified",
        ),
        "recommendation": tr(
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
    y = 0

    def line(value, title=False):
        nonlocal y
        for part in textwrap.wrap(str(value), width=62 if title else 82):
            if y < 66:
                if y:
                    doc.showPage()
                doc.setFillColorRGB(0.11, 0.14, 0.14)
                doc.rect(0, 766, 595, 76, fill=1, stroke=0)
                doc.setFillColorRGB(0.99, 0.98, 0.95)
                doc.setFont("Helvetica-Bold", 19)
                doc.drawString(40, 794, "PhishGuard")
                doc.setFont("Helvetica", 11)
                doc.drawRightString(
                    552,
                    795,
                    ("Local report" if english else "Informe local")
                    + "   /   "
                    + str(doc.getPageNumber()),
                )
                y = 730
            if title:
                y -= 9
            doc.setFillColorRGB(0.67, 0.15, 0.07) if title else doc.setFillColorRGB(
                0.06, 0.12, 0.19
            )
            doc.setFont("Helvetica-Bold" if title else "Courier", 13 if title else 10)
            doc.drawString(
                40,
                y,
                part.replace("→", "->")
                .encode("cp1252", "backslashreplace")
                .decode("cp1252"),
            )
            y -= 21 if title else 15

    def localized(code):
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
            "medium": "medio",
            "high": "alto",
            "critical": "crítico",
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

    line(data["subject"], True)
    line(
        labels["risk"]
        + "   "
        + str(data["score"])
        + " / 100   "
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
    line(labels["recommendation"])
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
    line(labels["evidence"], True)
    for f in data["findings"]:
        line("+" + str(f["points"]) + "   " + f["rule_id"] + "   /   " + f["source"])
        for value in f["evidence"]:
            line(value)
    line(labels["auth"], True)
    line(", ".join(data["authentication"]) or "-")
    line(labels["indicators"], True)
    for i in data["indicators"]:
        line(i["source"] + "   " + i["value"])
    line(labels["attachments"] + " / QR", True)
    for a in data["attachments"]:
        line(a["declared"] + " -> " + a["observed"] + "   " + str(a["size"]) + " B")
        line(a["sha256"])
    for code in data["qr"]:
        line(localized(code))
    line(labels["optional"], True)
    doc.save()
    return out.getvalue()
