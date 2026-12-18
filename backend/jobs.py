import hashlib
import json
import logging
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.exc import SQLAlchemyError

from backend import preview
from backend.db import exchange, execute, now
from scoring import ENGINE, VERSION, WEIGHTS, level


class Finding(BaseModel):
    rule_id: str
    points: int
    evidence: list[str]
    source: str


class Attachment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    declared: str = Field(max_length=90)
    observed: Literal["jpeg", "gif", "png", "html", "pdf", "zip", "unknown"]
    size: int = Field(ge=0, le=20971520)
    sha256: str = Field(pattern="^[a-f0-9]{64}$")
    pixels: list[int] | None = None


class Result(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    ruleset: str
    engine: str
    subject: str = Field(max_length=90)
    score: int = Field(ge=0, le=100)
    level: Literal["low", "medium", "high", "critical"]
    coverage: list[str]
    authentication: list[str]
    spf_verified: Literal[False]
    optional: Literal["skipped"]
    attachments: list[Attachment]
    indicators: list[dict[str, str]]
    qr: list[str]
    findings: list[Finding]

    @model_validator(mode="after")
    def consistent(self):
        if self.ruleset != VERSION or self.engine != ENGINE:
            raise ValueError("version")
        weights = WEIGHTS
        seen = set()
        for f in self.findings:
            if (
                f.rule_id in seen
                or f.points != weights.get(f.rule_id)
                or not f.evidence
            ):
                raise ValueError("rule")
            seen.add(f.rule_id)
        if self.score != min(100, sum(weights[r] for r in seen)):
            raise ValueError("score")
        if self.level != level(self.score):
            raise ValueError("level")
        return self


def clear(key):
    preview.forget(key)
    for suffix in ("raw", "eml", "msg", "json", "part"):
        (exchange / (key + "." + suffix)).unlink(missing_ok=True)


def finish(job, value, reading=None):
    key = job["id"]
    state = (
        "failed"
        if "error" in value
        else "partial"
        if value["coverage"]
        else "completed"
    )
    clear(key)
    with preview.lock:
        updated = execute(
            "update jobs set status=:state,result=:r where id=:key and status in ('running','queued')",
            state=state,
            key=key,
            r=json.dumps(value),
        )
        if updated and reading and state != "failed":
            preview.remember(key, reading)
        return updated


def tick():
    active = execute(
        "select * from jobs where status in ('running','queued') order by status desc,created"
    )
    for job in active:
        key = job["id"]
        src = exchange / (key + ".raw")
        dest = src.with_suffix("." + job["format"])
        output = src.with_suffix(".json")
        if job["deadline"] <= now():
            finish(job, {"error": "timeout"})
            continue
        if job["status"] == "queued":
            if (
                not src.exists()
                or hashlib.sha256(src.read_bytes()).hexdigest() != job["sha256"]
            ):
                finish(job, {"error": "interrupted"})
                continue
            if execute(
                "update jobs set status='running',attempt=1,deadline=:d where id=:key and status='queued'",
                key=key,
                d=now() + 33,
            ):
                src.replace(dest)
        elif output.exists():
            reading = None
            try:
                if output.is_symlink() or output.stat().st_size > 512000:
                    raise ValueError
                value = json.loads(output.read_bytes())
                if isinstance(value, dict):
                    reading = value.pop("preview", None)
                if value not in ({"error": "invalid"}, {"error": "timeout"}):
                    value = Result.model_validate(value).model_dump()
                    if value["id"] != key:
                        raise ValueError
            except (ValueError, TypeError):
                value = {"error": "invalid"}
            finish(job, value, reading)
        elif not dest.exists():
            finish(job, {"error": "interrupted"})
        break


def cleanup():
    preview.expire()
    execute("delete from sessions where expires<=:t", t=now())
    execute("delete from setup where expires<=:t", t=now())
    cutoff = now() - execute("select days from settings")[0]["days"] * 86400
    for job in execute("delete from jobs where created<:t returning id", t=cutoff):
        clear(job["id"])
    execute(
        "delete from users where role='local' and not exists(select 1 from jobs where owner=users.name)"
    )
    execute("delete from audit where created<:t", t=cutoff)
    keys = {
        j["id"]
        for j in execute("select id from jobs where status in ('queued','running')")
    }
    for f in exchange.iterdir():
        if f.stem not in keys and f.is_file() and f.stat().st_mtime < now() - 15:
            f.unlink(missing_ok=True)


def loop(stop):
    count = 0
    while not stop.wait(0.25):
        try:
            if count % 120 == 0:
                cleanup()
            tick()
        except (OSError, ValueError, SQLAlchemyError):
            logging.getLogger(__name__).warning("Job cycle interrupted")
        count += 1
