import secrets
import socket
import time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event

from backend import db, jobs, main
from backend.setup import issue
from processor.worker import process


def test_a02_a09_a10_a11(tmp_path, monkeypatch):
    monkeypatch.setenv("EXCHANGE", str(tmp_path))
    eng = create_engine("sqlite:///" + str(tmp_path / "test.db"))
    event.listen(eng, "connect", db.config)
    for module in (db, main):
        monkeypatch.setattr(module, "engine", eng)
    for module in (db, main, jobs):
        monkeypatch.setattr(module, "exchange", tmp_path)

    team = main.build_app(direct=False)

    def client():
        return TestClient(
            team, base_url="http://localhost/api/v1/", headers={"X-PhishGuard": "1"}
        )

    attempts = []

    connect = socket.socket.connect

    def deny(*args):
        if isinstance(args[0], socket.socket) and args[1][0] in ("127.0.0.1", "::1"):
            return connect(*args)
        attempts.append(True)
        raise AssertionError("Unexpected network")

    for obj, attr in [
        (socket, "getaddrinfo"),
        (socket.socket, "connect"),
        (socket, "gethostbyname"),
    ]:
        monkeypatch.setattr(obj, attr, deny)
    pw = secrets.token_urlsafe(16)
    with client() as c:
        body = {"name": "root", "password": pw}
        code = issue()
        db.execute("update setup set expires=0")
        assert c.post("auth/setup", json=dict(body, code=code)).status_code == 403
        code = issue()
        assert c.post("auth/setup", json=dict(body, code=code)).status_code == 200
        assert c.post("auth/setup", json=dict(body, code=code)).status_code == 403
        assert c.post("auth/login", json=body).status_code == 200
        a, b, r = client(), client(), client()
        for name, other in [("one", a), ("two", b), ("reader", r)]:
            info = {"name": name, "password": pw}
            assert c.post(
                "users", json=dict(info, role="reader" if other == r else "analyst")
            ).is_success
            assert other.post("auth/login", json=info).is_success

        def upload():
            res = a.post(
                "analyses",
                files={
                    "file": (
                        "test.eml",
                        Path("tests/fixtures/synthetic/03-link.eml").read_bytes(),
                    )
                },
            )
            assert res.status_code == 202
            return "analyses/" + res.json()["id"]

        for name, raw, status in [
            ("empty.eml", b"", 422),
            ("bad.exe", b"1", 415),
            ("big.eml", b"1" * 10485761, 413),
        ]:
            assert a.post("analyses", files={"file": (name, raw)}).status_code == status
        assert (
            a.post(
                "auth/logout", headers={"Origin": "https://other.example"}
            ).status_code
            == 403
        )
        key = upload()
        for _ in range(60):
            if list(tmp_path.glob("*.eml")):
                break
            time.sleep(0.1)
        process(next(tmp_path.glob("*.eml")))
        for _ in range(60):
            if a.get(key).json()["status"] == "completed":
                break
            time.sleep(0.1)
        assert a.get(key).json()["score"] == 50
        for grant in (False, True, False):
            assert c.put(
                key + "/share", params={"name": "reader", "grant": grant}
            ).is_success
            for other, allowed in [(r, grant), (b, False), (a, True), (c, True)]:
                assert other.get(key).is_success == allowed
                assert bool(other.get("analyses").json()["items"]) == allowed
                assert bool(other.get("stats").json()["series"]) == allowed
                for fmt in ["pdf", "json", "csv"]:
                    assert (
                        other.get(key + "/report?format=" + fmt).is_success == allowed
                    )
            assert r.delete(key).status_code == 403
        assert c.put("users/reader?role=analyst").is_success
        assert r.get("auth/me").status_code == 401
        assert b.put("users/one?role=admin").status_code == 403
        assert c.put("users/root?role=reader").status_code == 403
        assert a.post(key + "/enrich?provider=ollama", json={}).json() == {
            "state": "disabled"
        }
        assert a.get(key + "/enrich").json()["n8n"] is None
        second = upload()
        assert a.delete(second).is_success
        assert jobs.finish({"id": second.split("/")[1]}, {"error": "invalid"}) == 0
        assert a.delete(key).is_success
        assert not a.get("analyses").json()["items"]
        third = upload()
        db.execute("update jobs set created=0")
        jobs.cleanup()
        assert a.get(third).status_code == 404
        assert not list(tmp_path.glob("*.raw"))
    assert attempts == []
    eng.dispose()
