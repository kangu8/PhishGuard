import json
from email.message import EmailMessage
from pathlib import Path

from processor.engine import analyze


def test_preview_is_inert_and_scoring_is_unchanged():
    mail = EmailMessage()
    mail["Subject"] = "Prueba: día 1"
    mail["From"] = "Equipo <office@one.example>"
    mail["To"] = "Reader <user@two.example>"
    mail["Cc"] = "test@three.example"
    mail["Reply-To"] = "box@other.example"
    mail["Date"] = "Thu, 01 Jan 2026 10:00:00 +0100"
    mail.set_content("Alternative body\nhttps://one.example/?private=1")
    mail.add_alternative(
        "<html><head><title>hidden</title><style>hidden</style></head>"
        "<body><p>Hola <b>equipo</b></p><script>hidden</script>"
        '<img src="https://remote.example/?private=1" alt="Logo">'
        '<a href="https://one.example/private" onclick="hidden">Agenda</a>'
        '<p style="display: none">hidden</p><svg><text>hidden</text></svg>'
        '<a href="javascript:hidden">Test</a><input value="hidden"></body></html>',
        subtype="html",
        cte="base64",
    )
    mail.add_attachment(
        b"hidden", maintype="text", subtype="html", filename="área.html"
    )
    raw = mail.as_bytes()
    result = analyze(raw, "eml", include_preview=True)
    view = result.pop("preview")
    assert result == analyze(raw, "eml")
    assert view["subject"] == "Prueba: día 1"
    assert view["sender"] == "Equipo" and view["address"] == "office@one[.]example"
    assert "two[.]example" in view["to"] and "three[.]example" in view["cc"]
    assert view["reply"] == "box@other[.]example"
    assert view["sent"] == "2026-01-01T10:00:00+01:00"
    assert view["files"] == ["área.html"]
    assert "Alternative body" in view["plain"]
    assert {"text": "equipo", "kind": "bold"} in view["parts"]
    assert {"text": "", "kind": "break"} in view["parts"]
    assert {"text": "Agenda", "kind": "link"} in view["parts"]
    assert {"text": "Logo", "kind": "image"} in view["parts"]
    assert all(
        x not in json.dumps(view)
        for x in ["private", "hidden", "remote", "https://", "javascript:", "<img"]
    )


def test_preview_for_plain_eml_and_all_demos():
    root = Path("tests/fixtures/synthetic")
    for case in json.loads((root / "expected.json").read_text("utf8"))["cases"]:
        path = root / case["file"]
        result = analyze(path.read_bytes(), "eml", include_preview=True)
        view = result["preview"]
        assert view["plain"] or view["parts"]
        assert view["address"] and view["sent"]
        if path.name.startswith("01"):
            assert not view["parts"] and "sintética" in view["plain"]
        if path.name.startswith("07"):
            assert any(p["kind"] == "image" for p in view["parts"])


def test_preview_is_bounded():
    m = EmailMessage()
    m["From"] = "lab@one.example"
    m.set_content("Test " * 9000)
    m.add_alternative("<b>abc</b>" * 600, subtype="html")
    view = analyze(m.as_bytes(), "eml", include_preview=True)["preview"]
    assert view["truncated"]
    assert len(view["parts"]) <= 400 and len(view["plain"]) <= 16000
