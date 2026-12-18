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
