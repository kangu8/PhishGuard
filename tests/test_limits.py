import io
import socket
import subprocess
from email.message import EmailMessage

import pytest
import qrcode
from PIL import Image
from pypdf import PdfReader

from backend.report import pdf
from processor import worker
from processor.engine import analyze, domain


def message():
    m = EmailMessage()
    m["From"] = "a@one.example"
    m["Reply-To"] = "b@two.example"
    m["Subject"] = "Testing"
    m.set_content("Urgent verify password. Confirma la contraseña ahora.")
    return m


def test_a05_a06(monkeypatch):
    monkeypatch.setenv("BRANDS", "laboratory.example")
    m = message()
    m.add_alternative(
        '<img src="cid:test" alt="one.example">'
        + 2 * '<a href="https://laborat0ry.example">one.example</a>',
        subtype="html",
    )
    im = io.BytesIO()
    qrcode.make("https://two.example").save(im, format="PNG")
    m.add_attachment(im.getvalue(), maintype="image", subtype="png", cid="<test>")
    m.add_attachment(b"%PDF-1.0", maintype="image", subtype="png")
    r = analyze(m.as_bytes(), "eml")
    assert len(r["findings"]) == 6 and r["score"] == 100
    assert (
        len(
            next(f for f in r["findings"] if f["rule_id"] == "LABEL_TARGET")["evidence"]
        )
        == 2
    )
    assert domain("X.AbC.example.") == "abc.example"
    assert domain("a.b.co.uk") == "b.co.uk"
    assert domain("café.example").startswith("xn--")
    assert r["qr"] == ["two[.]example"]


def test_a04_a07(tmp_path, monkeypatch):
    for raw, fmt in [
        (b"", "eml"),
        (message().as_bytes(), "msg"),
        (b"fake", "eml"),
        (b"x" * 10485761, "eml"),
    ]:
        with pytest.raises((ValueError, OSError)):
            analyze(raw, fmt)
    assert analyze(
        b"From: a@one.example\nContent-Type: multipart/mixed; boundary=X\n\n--X\n\nabc",
        "eml",
    )["coverage"]
    m = message()
    for _ in range(51):
        m.add_attachment(b"1", maintype="text", subtype="plain")
    with pytest.raises(ValueError):
        analyze(m.as_bytes(), "eml")
    image = io.BytesIO()
    Image.new("1", (4001, 3000)).save(image, format="PNG")
    m = message()
    m.add_attachment(image.getvalue(), maintype="image", subtype="png")
    assert "image" in analyze(m.as_bytes(), "eml")["coverage"]

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("worker", 30)

    monkeypatch.setattr(subprocess, "run", timeout)
    path = tmp_path / "sample.eml"
    path.write_bytes(b"1")
    worker.process(path)
    assert not path.exists() and b"timeout" in path.with_suffix(".json").read_bytes()


def test_a08_a11(monkeypatch):
    attempts = []

    def blocked(*args):
        attempts.append(True)
        raise RuntimeError

    for item, key in [
        (socket, "getaddrinfo"),
        (socket.socket, "connect"),
        (socket, "gethostbyname"),
    ]:
        monkeypatch.setattr(item, key, blocked)
    with pytest.raises(RuntimeError):
        socket.getaddrinfo("demo.example", 80)
    assert attempts.pop()
    result = analyze(message().as_bytes(), "eml")
    for en in [True, False]:
        doc = PdfReader(io.BytesIO(pdf(result, en)))
        assert not doc.attachments
        assert all(not p.get("/Annots") for p in doc.pages)
        content = doc.pages[0].extract_text()
        assert "REPLY_DOMAIN" in content
        assert ("MEDIUM" if en else "MEDIO") in content
    assert attempts == []
