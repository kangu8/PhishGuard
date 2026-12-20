import json
from email.message import EmailMessage
from io import BytesIO

import pytest
import qrcode
from benchmark import VALIDATION, evaluate
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from backend.jobs import Result
from processor import ocr
from processor.engine import analyze


def html(body, display="Lab"):
    m = EmailMessage()
    m["From"] = display + " <lab@training.example>"
    m["Subject"] = "[SYNTHETIC]"
    m.set_content(body, subtype="html")
    result = analyze(m.as_bytes(), "eml")
    Result.model_validate({"id": "a" * 48, **result})
    return result


@pytest.mark.parametrize(
    "body,expected",
    [
        (
            '<a href="https://other.example/">https://lab.example/</a>',
            {"LABEL_TARGET", "THIRD_DOMAIN"},
        ),
        (
            '<a href="https://other.example/">https://training.example/</a>',
            {"LABEL_TARGET"},
        ),
        (
            '<div style="display:none"><a href="https://lab.example/">Sign in</a></div>',
            {"HIDDEN_LOGIN", "EXTERNAL_ACCOUNT"},
        ),
        ('<div hidden><a href="https://lab.example/">Privacy policy</a></div>', set()),
        ('<a href="https://ex\u200bample.test/">Sample</a>', {"INVISIBLE_HOST"}),
        ('<a href="https://example.test/\u200b">Sample</a>', set()),
        ("No facilites las credenciales.", set()),
        ("El beneficiario ha cambiado. No uses otra cuenta.", set()),
        ("The payee changed. Use a new account.", {"PAYMENT_CHANGE"}),
        ("[test] Facilita las credenciales.", {"SECRET_REPLY"}),
        ("[test] Provide your PIN.", {"SECRET_REPLY"}),
    ],
)
def test_signals(body, expected):
    result = html(body)
    assert {f["rule_id"] for f in result["findings"]} == expected


def test_new_brands_and_lookalikes():
    for name in ("Correos", "BBVA", "DHL", "Agencia Tributaria"):
        assert html("Training", name)["score"] == 25
    assert analyze(b"https://paypa1.example/", "url")["score"] == 35


def test_previous_misses_are_now_regressions():
    assert evaluate(VALIDATION) == {
        "tp": 10,
        "tn": 10,
        "fp": 0,
        "fn": 0,
        "unassessed": 0,
    }


def image_bytes(fmt="PNG"):
    image = BytesIO()
    Image.new("RGB", (640, 360), "white").save(image, format=fmt)
    return image.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP", "PDF"])
def test_private_text(monkeypatch, fmt):
    monkeypatch.setattr(
        ocr,
        "recognize",
        lambda *_: "[test] Share your password. https://lab.example/private?private=1",
    )
    raw = image_bytes() if fmt == "PDF" else image_bytes(fmt)
    if fmt == "PDF":
        out = BytesIO()
        c = Canvas(out)
        c.drawImage(ImageReader(BytesIO(raw)), 0, 0)
        c.save()
        raw = out.getvalue()
    r = analyze(raw, "pdf" if fmt == "PDF" else "image", include_preview=True)
    Result.model_validate({"id": "a" * 48, **r})
    assert r["score"] == 60 and "ocr_partial" in r["coverage"]
    assert (
        "private" not in json.dumps(r)
        and "preview" not in r
        and "Share" not in json.dumps(r)
    )
    assert r["indicators"][0]["value"] == "lab[.]example"


def test_qr_without_ocr(monkeypatch):
    def offline(*args):
        raise OSError

    monkeypatch.setattr(ocr, "recognize", offline)
    blank = analyze(image_bytes(), "image")
    assert blank["score"] is None and "ocr_failed" in blank["coverage"]
    out = BytesIO()
    qrcode.make("https://192.0.2.10/private").save(out, format="PNG")
    r = analyze(out.getvalue(), "image")
    assert r["score"] == 15 and r["qr"] == ["192[.]0[.]2[.]10"]
    assert "private" not in json.dumps(r)
    with pytest.raises(ValueError):
        analyze(b"invalid", "image")
