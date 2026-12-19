"""Versioned contracts for local-only analysis and new input types."""

import csv
import json
import socket
from email.message import EmailMessage
from io import BytesIO, StringIO

import pytest
import qrcode
from benchmark import evaluate
from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from backend.jobs import Result
from backend.report import indicators_csv, pdf
from processor.engine import analyze


def check(raw, fmt):
    result = analyze(raw, fmt, include_preview=True)
    result.pop("preview", None)
    Result.model_validate(dict(result, id="a" * 48))
    assert "private" not in json.dumps(result)
    return result


def make_pdf():
    out = BytesIO()
    canvas = Canvas(out)
    canvas.drawString(10, 700, "[test] https://printing.example/private")
    canvas.linkURL("https://lab.example/private?private=1", (5, 680, 200, 720))
    image = BytesIO()
    qrcode.make("https://192.0.2.39/private").convert("RGB").save(image, format="PNG")
    image.seek(0)
    canvas.drawImage(ImageReader(image), 10, 100, width=320, height=320)
    canvas.save()
    return out.getvalue()


@pytest.mark.parametrize("fmt", ["eml", "pdf"])
def test_pdf_sources_without_network(fmt, monkeypatch):
    raw = make_pdf()
    if fmt == "eml":
        msg = EmailMessage()
        msg["From"] = "lab@taller.example"
        msg.set_content("Test")
        msg.add_attachment(
            raw, maintype="application", subtype="pdf", filename="example.pdf"
        )
        raw = msg.as_bytes()
    attempts = []

    def deny(*args):
        attempts.append(True)
        raise AssertionError

    monkeypatch.setattr(socket, "getaddrinfo", deny)
    monkeypatch.setattr(socket.socket, "connect", deny)
    result = check(raw, fmt)
    assert not attempts
    assert result["coverage"] == ["pdf_limited"]
    assert {(i["source"], i["value"]) for i in result["indicators"]} >= {
        ("PDF link", "lab[.]example"),
        ("PDF text", "printing[.]example"),
        ("PDF QR", "192[.]0[.]2[.]39"),
    }
    assert result["qr"] == ["192[.]0[.]2[.]39"]
    assert result["score"] == 15
    for en in (True, False):
        report = PdfReader(BytesIO(pdf(result, en)))
        assert all(
            not p.get("/Annots") and "private?" not in p.extract_text()
            for p in report.pages
        )


def test_broken_and_encrypted_documents():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.encrypt("synthetic")
    out = BytesIO()
    writer.write(out)
    for data, reason in [
        (out.getvalue(), "pdf_encrypted"),
        (b"%PDF-1.6\nbroken", "pdf_error"),
    ]:
        result = check(data, "pdf")
        assert result["score"] is None and reason in result["coverage"]
    with pytest.raises(ValueError):
        analyze(b"invalid", "pdf")


def test_pdf_bounds():
    out = BytesIO()
    doc = Canvas(out)
    for i in range(11):
        doc.drawString(
            20, 300, "https://" + ("private" if i == 10 else "test") + ".example"
        )
        doc.showPage()
    doc.save()
    result = check(out.getvalue(), "pdf")
    assert result["coverage"] == ["limit", "pdf_limited"]


@pytest.mark.parametrize(
    "sender,text,rules",
    [
        ("Google", "Test", {"BRAND_SENDER"}),
        ("Google", "Test", set()),
        ("Google training", "Test", set()),
        (
            "Demo",
            "[test] Haz una transferencia ahora en secreto.",
            {"PRIVATE_TRANSFER"},
        ),
        ("Demo", "No realiza una transferencia urgente sin consultar.", set()),
        ("Demo", "[test] Purchase gift vouchers. Share their codes.", {"GIFT_CODE"}),
        ("Demo", "Don't buy gift vouchers and send codes.", set()),
        ("Demo", "[test] Reply with your card number.", {"CARD_REPLY"}),
        ("Demo", "Nunca facilites el número de tu tarjeta por correo.", set()),
        ("Demo", "We never ask you to reply with card details.", set()),
        ("Demo", "[test] Comparte los datos de tu tarjeta por correo.", {"CARD_REPLY"}),
    ],
)
def test_context_rules(sender, text, rules):
    msg = EmailMessage()
    domain = "google.com" if sender == "Google" and not rules else "taller.example"
    msg["From"] = f"{sender} <lab@{domain}>"
    msg.set_content(text)
    result = check(msg.as_bytes(), "eml")
    assert {i["rule_id"] for i in result["findings"]} == rules


@pytest.mark.parametrize(
    "value,score",
    [
        ("https://portal.example/private", 0),
        ("http://portal.example/login?private=1", 25),
        ("https://paypal.example/private", 35),
        ("https://portal.paypal.com/private", 0),
        ("http://dropbox.example/login", 60),
        ("https://demo:private@192.0.2.9/private", 45),
        (
            "https://test.safelinks.protection.outlook.com/?url=https%3A%2F%2Fpaypal.example%2Fprivate",
            35,
        ),
    ],
)
def test_direct_url(value, score):
    result = check(value.encode(), "url")
    assert result["score"] == score and result["coverage"] == ["url_only"]
    assert "private" not in indicators_csv(result)
    assert "://" not in indicators_csv(result)


def test_export_defuses_formula_cells():
    data = {
        "indicators": [{"source": "URL", "value": "-csv[.]example"}] * 2,
        "attachments": [],
    }
    rows = list(csv.reader(StringIO(indicators_csv(data))))
    assert rows == [["type", "source", "value"], ["domain", "URL", "'-csv[.]example"]]


def test_benchmark_counts():
    result = evaluate()
    assert sum(result.values()) == 30
    assert result["tp"] >= 14 and result["fp"] == result["unassessed"] == 0
