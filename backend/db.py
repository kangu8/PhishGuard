import os
import secrets
import time
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, text

data = Path(os.getenv("DATA", "data"))
exchange = Path(os.getenv("EXCHANGE", "tmp/jobs"))
for folder in (data, exchange):
    folder.mkdir(parents=True, exist_ok=True)
engine = create_engine("sqlite:///" + (data / "local.db").as_posix())


@event.listens_for(engine, "connect")
def config(conn, _):
    for opt in ("foreign_keys=ON", "busy_timeout=4000", "secure_delete=ON"):
        conn.execute("PRAGMA " + opt)


def migrate():
    cfg = Config()
    cfg.set_main_option("script_location", "backend/migrations")
    with engine.begin() as conn:
        conn.exec_driver_sql("pragma journal_mode=WAL")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


def execute(sql, **kw):
    with engine.begin() as conn:
        result = conn.execute(text(sql), kw)
        return (
            [dict(row) for row in result.mappings()]
            if result.returns_rows
            else result.rowcount
        )


def token():
    return secrets.token_hex(24)


def now():
    return int(time.time())
