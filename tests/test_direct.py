from email.message import EmailMessage
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event

from backend import db, jobs, main
from processor.engine import analyze


@pytest.fixture
def local(tmp_path, monkeypatch):
    eng = create_engine("sqlite:///" + str(tmp_path / "direct.db"))
    event.listen(eng, "connect", db.config)
    for module in (db, main):
        monkeypatch.setattr(module, "engine", eng)
    for module in (db, main, jobs):
        monkeypatch.setattr(module, "exchange", tmp_path)

    def client():
        return TestClient(
            main.app, base_url="http://localhost/api/v1/", headers={"X-PhishGuard": "1"}
        )

    with client() as c:
        yield c, client()
    eng.dispose()


def test_link_privacy_and_csv_access(local):
    c, other = local
    for bad in [
        "file:///tmp/test",
        "https://[broken",
        "javascript:void(0)",
        "http://",
        "https://host.example/" + "x" * 8192,
    ]:
        assert c.post("links", json={"url": bad}).status_code == 422
    value = "http://paypal.example/login?private=1"
    response = c.post("links", json={"url": value})
    assert response.status_code == 202
    key = response.json()["id"]
    path = "analyses/" + key
    assert jobs.finish({"id": key}, analyze(value.encode(), "url"))
    assert c.get(path).json()["score"] == 60
    report = path + "/report?format=csv"
    assert other.get(report).status_code == 404
    assert "paypal[.]example" in c.get(report).text
    for uri in (path, report, path + "/report?format=json", "analyses"):
        assert "private" not in c.get(uri).text
    assert c.get("analyses?format=url").json()["items"][0]["id"] == key
    assert c.get("stats").json()["series"][0]["n"] == 1
    assert not other.get("stats").json()["series"]
    assert c.delete(path).is_success
    assert c.get(report).status_code == 404
    assert c.post("analyses", files={"file": ("x.pdf", b"bad")}).status_code == 422


def test_direct_upload_is_private(local):
    c, other = local
    db.execute("insert into users values('previous','unused','admin')")
    db.execute(
        "insert into jobs(id,owner,status,created) values('old','previous','completed',:t)",
        t=db.now(),
    )
    assert c.get("analyses").json() == {"items": [], "more": False}
    assert c.get("analyses/old").status_code == 404
    assert c.post("auth/setup", json={}).status_code == 404
    assert c.get("users").status_code == 404
    raw = Path("tests/fixtures/synthetic/03-link.eml").read_bytes()
    response = c.post("analyses", files={"file": ("test.eml", raw)})
    assert response.status_code == 202
    path = "analyses/" + response.json()["id"]
    assert c.get(path).status_code == 200
    assert other.get(path).status_code == 404
    assert other.get(path + "/report?format=pdf").status_code == 404
    assert other.get("stats").json()["series"] == []
    assert other.delete(path).status_code == 404
    assert (
        c.delete(path, headers={"Origin": "https://other.example"}).status_code == 403
    )
    assert c.delete(path).is_success


def test_v2_history_and_reports_keep_original_score(local):
    c, other = local
    message = EmailMessage()
    message["From"] = "lab@taller.example"
    message["Subject"] = "Cuenta suspendida"
    message.set_content(
        '<a href="https://otro.example">Verificar cuenta</a>', subtype="html"
    )
    raw = message.as_bytes()
    key = c.post("analyses", files={"file": ("saved.eml", raw)}).json()["id"]
    current = analyze(raw, "eml")
    assert current["score"] == 55
    previous = dict(
        current, engine="0.2.1", ruleset="v2", score=0, level="low", findings=[]
    )
    db.execute("update jobs set engine='0.2.1', ruleset='v2' where id=:key", key=key)
    assert jobs.finish({"id": key}, previous)
    path = "analyses/" + key
    for uri in (path, path + "/report?format=json&lang=en"):
        saved = c.get(uri).json()
        assert (saved["engine"], saved["ruleset"]) == ("0.2.1", "v2")
        assert (saved["score"], saved["level"], saved["findings"]) == (0, "low", [])
        assert other.get(uri).status_code == 404
    assert c.get("analyses").json()["items"][0]["score"] == 0


def test_html_attachment():
    m = EmailMessage()
    m["From"] = "lab@one.example"
    m.set_content("Synthetic rendering test")
    m.add_attachment(
        b'<input disabled type="password">',
        maintype="text",
        subtype="html",
        filename="sample.html",
    )
    r = analyze(m.as_bytes(), "eml")
    assert r["score"] == 55
    assert r["findings"][0]["rule_id"] == "PASSWORD_FIELD"


@pytest.mark.parametrize("expire", [True, False])
def test_preview_is_owner_only_temporary_and_never_exported(local, monkeypatch, expire):
    from backend import preview

    c, other = local
    marker = "SYNTHETICBODYONLY"
    m = EmailMessage()
    m["From"] = "lab@one.example"
    m.set_content(marker)
    raw = m.as_bytes()
    key = c.post("analyses", files={"file": ("test.eml", raw)}).json()["id"]
    result = analyze(raw, "eml", include_preview=True)
    view = result.pop("preview")
    assert jobs.finish({"id": key}, result, view)
    path = "analyses/" + key
    assert c.get(path).json()["preview"]["plain"] == marker
    assert 0 < c.get(path).json()["preview_ttl"] <= preview.TTL
    assert other.get(path).status_code == 404
    assert marker not in c.get("analyses").text
    assert (
        marker
        not in db.execute("select result from jobs where id=:key", key=key)[0]["result"]
    )
    export = c.get(path + "/report?format=json")
    assert (
        export.is_success
        and "preview" not in export.json()
        and marker not in export.text
    )
    if expire:
        future = preview.monotonic() + preview.TTL + 1
        monkeypatch.setattr(preview, "monotonic", lambda: future)
        detail = c.get(path).json()
        assert detail["preview"] is None and detail["score"] == 0
        assert detail["preview_ttl"] == 0
    else:
        assert c.delete(path).is_success
    assert preview.read(key) is None


@pytest.mark.parametrize(
    "body",
    [
        b"\n \t\n",
        b"Content-Type: text/html\n\n<p hidden>Hidden</p><aside style='display:none'>Hidden</aside>",
        b"\n-----BEGIN PGP MESSAGE-----\nsynthetic\n-----END PGP MESSAGE-----\n",
        b"Content-Type: text/html\n\n<html><head><title>Title</title></head><body><br></body></html>",
        b"Content-Type: application/pkcs7-mime; smime-type=enveloped-data\n\nopaque",
        b"Content-Type: text/plain\nContent-Transfer-Encoding: base64\n\n***",
    ],
)
def test_unreadable_body_has_no_low_risk_score(local, body):
    from io import BytesIO

    from pydantic import ValidationError
    from pypdf import PdfReader

    c, other = local
    raw = b"Subject: Agenda\n" + body
    key = c.post("analyses", files={"file": ("sample.eml", raw)}).json()["id"]
    result = analyze(raw, "eml", include_preview=True)
    reading = result.pop("preview")
    assert "no_body" in result["coverage"]
    assert result["score"] is None and result["level"] == "unassessed"
    jobs.Result.model_validate(dict(result, id=key))
    with pytest.raises(ValidationError):
        jobs.Result.model_validate(dict(result, id=key, score=0, level="low"))
    assert jobs.finish({"id": key}, result, reading)
    path = "analyses/" + key
    assert c.get(path).json()["preview"]["subject"] == "Agenda"
    (row,) = c.get("analyses?level=unassessed").json()["items"]
    assert row["status"] == "partial" and row["score"] is None
    assert other.get(path).status_code == 404
    for language, phrase in [("es", "SIN EVALUAR"), ("en", "UNASSESSED")]:
        export = c.get(path + "/report?format=json&lang=" + language).json()
        assert export["level"] == "unassessed" and export["score"] is None
        assert "preview" not in export
        pdf = c.get(path + "/report?format=pdf&lang=" + language)
        text = PdfReader(BytesIO(pdf.content)).pages[0].extract_text()
        assert phrase in text and "/ 100" not in text


def test_header_signal_is_retained_without_body():
    raw = b"From: lab@one.example\nReply-To: lab@other.example\n\n"
    result = analyze(raw, "eml")
    assert result["coverage"] == ["no_body"]
    assert result["score"] == 15
    jobs.Result.model_validate(dict(result, id="demo"))


def test_history_matches_accents_and_case(local):
    c, other = local
    raw = Path("tests/fixtures/synthetic/04-form.eml").read_bytes()
    key = c.post("analyses", files={"file": ("sample.eml", raw)}).json()["id"]
    assert jobs.finish({"id": key}, analyze(raw, "eml"))
    for query in ["comite", "COMITÉ", "revisio\u0301n", "REVISION"]:
        url = "analyses?q=" + query
        assert c.get(url).json()["items"][0]["id"] == key
        assert not other.get(url).json()["items"]


def test_selection_and_reviews(local):
    c, other = local
    sample = Path("tests/fixtures/synthetic/08-account.eml").read_bytes()
    ids = []
    for raw in (sample, sample, sample + b" "):
        key = c.post("analyses", files={"file": ("a.eml", raw)}).json()["id"]
        assert jobs.finish({"id": key}, analyze(raw, "eml"))
        ids.append(key)
    path = "analyses/" + ids[0]
    entry = c.get(path).json()
    assert entry["copies"] == 2
    assert (
        c.get("analyses", params={"q": entry["sha256"]}).json()["items"][0]["copies"]
        == 2
    )
    rows = c.get("analyses", params={"q": "otro.example"}).json()["items"]
    assert (
        len(rows) == 3
        and rows[0]["related"] == 2
        and rows[0]["campaign"] == "otro[.]example"
    )
    assert not other.get("analyses", params={"q": "otro.example"}).json()["items"]
    for client, status in [(other, 404), (c, 200)]:
        assert (
            client.put(path + "/review", json={"label": "fraud"}).status_code == status
        )
    assert c.get(path).json()["score"] == 55
    assert len(c.get("analyses?review=fraud").json()["items"]) == 1
    assert other.post("selection/export", json={"ids": ids}).status_code == 404
    assert other.post("selection/delete", json={"ids": ids}).status_code == 404
    assert (
        c.post("selection/delete", json={"ids": ids + ["missing"]}).status_code == 404
    )
    data = c.post("selection/export", json={"ids": ids}).json()
    assert len(data) == 3 and all(
        "owner" not in item and "preview" not in item for item in data
    )
    assert c.post("selection/delete", json={"ids": ids}).json()["deleted"] == 3
    assert not db.execute("select * from reviews")
    assert not c.get("analyses").json()["items"]


def test_image_input(local):
    from test_analysis_v5 import image_bytes

    c, _ = local
    for ext in ("jpg", "png", "webp"):
        assert (
            c.post("analyses", files={"file": ("test." + ext, b"invalid")}).status_code
            == 422
        )
    r = c.post("analyses", files={"file": ("test.png", image_bytes())})
    assert r.status_code == 202
    path = "analyses/" + r.json()["id"]
    assert c.get(path).json()["format"] == "image"
    assert c.delete(path).status_code == 200
