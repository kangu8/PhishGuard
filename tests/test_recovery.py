import sqlite3

import pytest
from sqlalchemy import create_engine

from backend import db, jobs
from backend.backup import copy


def test_a10_a15(tmp_path, monkeypatch):
    source = tmp_path / "local.db"
    engine = create_engine("sqlite:///" + str(source))
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(jobs, "exchange", tmp_path)
    db.migrate()
    db.execute("insert into users values('test','unused','admin')")
    db.execute(
        "insert into jobs(id,owner,status,created,deadline) values('abc','test','running',:t,:d)",
        t=db.now(),
        d=db.now() + 60,
    )
    db.execute("insert into sessions values('abc','test',:t)", t=db.now() + 60)
    engine.dispose()
    db.migrate()
    target = tmp_path / "backup.db"
    copy(source, target)
    with pytest.raises(FileExistsError):
        copy(source, target)
    with sqlite3.connect(target) as conn:
        assert conn.execute("select * from sessions").fetchall() == []
        assert conn.execute("select status from jobs").fetchone() == ("failed",)
    conn.close()
    db.execute("update jobs set format='eml'")
    jobs.tick()
    assert db.execute("select status from jobs")[0]["status"] == "failed"
    assert not jobs.finish({"id": "abc"}, {"coverage": []})
    engine.dispose()
