import hashlib
import json
import re
import threading
import tomllib
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend import preview as reading
from backend.db import engine, exchange, execute, migrate, now, text, token
from backend.guidance import explanations
from backend.jobs import clear, loop
from backend.local_services import configure
from backend.providers import dispatch, names, preview, registry
from backend.report import describe, indicators_csv, pdf
from scoring import ENGINE, VERSION


@asynccontextmanager
async def lifespan(app):
    migrate()
    configure(registry)
    stop = threading.Event()
    worker = threading.Thread(target=loop, args=(stop,), daemon=True)
    worker.start()
    yield
    stop.set()
    worker.join()


accounts = APIRouter(prefix="/api/v1")
api = APIRouter(prefix="/api/v1")
passwords = PasswordHasher()
attempts = []
lock = threading.Lock()


def error(req, status):
    en = req.headers.get("accept-language", "").startswith("en")
    return JSONResponse(
        {
            "code": "HTTP_" + str(status),
            "message": ("Request rejected" if en else "Petición rechazada"),
            "request_id": token(),
        },
        status,
    )


async def reject(req, exc):
    return error(req, exc.status_code)


async def invalid(req, exc):
    return error(req, 422)


async def guard(req: Request, next_handler):
    if req.method != "GET":
        if req.headers.get("x-phishguard") != "1" or req.headers.get("origin") not in (
            None,
            str(req.base_url).rstrip("/"),
        ):
            return error(req, 403)
        length = req.headers.get("content-length", "0")
        if not length.isdecimal() or len(length) > 8 or int(length) > 11 * 1048576:
            return error(req, 413)
    res = await next_handler(req)
    res.headers["Cache-Control"] = "no-store"
    return res


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def user(req: Request):
    rows = execute(
        "select users.name,role from users join sessions using(name) where hash=:h and expires>:t",
        h=digest(req.cookies.get("pg", "")),
        t=now(),
    )
    if not rows:
        raise HTTPException(401)
    return rows[0]


current_user = Depends(user)


def admin(u=current_user):
    if u["role"] != "admin":
        raise HTTPException(403)
    return u


administrator = Depends(admin)


def audit(u, action):
    execute("insert into audit values(:u,:a,:t)", u=u["name"], a=action, t=now())


class Login(BaseModel):
    name: str = Field(pattern="^[a-zA-Z0-9_-]{2,40}$")
    password: str = Field(min_length=12, max_length=128)


class Setup(Login):
    code: str


class Account(Login):
    role: Literal["analyst", "reader", "admin"]


@api.get("/health/live")
def live():
    return {"live": True}


@api.get("/health/ready")
def ready(req: Request):
    if req.app.state.direct:
        return {"ready": True, "mode": "local"}
    return {"setup": not execute("select 1 from users where role!='local' limit 1")}


def rate():
    with lock:
        attempts[:] = [t for t in attempts if t > now() - 60]
        if len(attempts) >= 10:
            raise HTTPException(429)
        attempts.append(now())


@accounts.post("/auth/setup")
def setup(body: Setup):
    rate()
    credential = passwords.hash(body.password)
    with engine.begin() as conn:
        if not conn.execute(
            text(
                "delete from setup where hash=:h and expires>:t and not exists(select 1 from users)"
            ),
            {"h": digest(body.code), "t": now()},
        ).rowcount:
            raise HTTPException(403)
        conn.execute(
            text("insert into users values(:n,:p,'admin')"),
            {"n": body.name, "p": credential},
        )
    return {"created": True}


@accounts.post("/auth/login")
def login(body: Login, res: Response, req: Request):
    rate()
    rows = execute("select credential from users where name=:n", n=body.name)
    try:
        if not rows or not passwords.verify(rows[0]["credential"], body.password):
            raise HTTPException(401)
    except VerifyMismatchError:
        raise HTTPException(401) from None
    sid = token()
    execute("delete from sessions where hash=:h", h=digest(req.cookies.get("pg", "")))
    execute(
        "insert into sessions values(:h,:n,:t)",
        h=digest(sid),
        n=body.name,
        t=now() + 28800,
    )
    res.set_cookie(
        "pg", sid, httponly=True, samesite="strict", secure=req.url.scheme == "https"
    )
    return {"ok": True}


@accounts.get("/auth/me")
def me(u=current_user):
    return u


@accounts.post("/auth/logout")
def logout(req: Request, res: Response):
    execute("delete from sessions where hash=:h", h=digest(req.cookies.get("pg", "")))
    res.delete_cookie("pg")
    return {}


@accounts.get("/users")
def users(u=administrator):
    return dict(
        users=execute("select name,role from users"),
        **execute("select * from settings")[0],
    )


@accounts.post("/users")
def create(body: Account, u=administrator):
    if not execute(
        "insert or ignore into users values(:n,:p,:r)",
        n=body.name,
        p=passwords.hash(body.password),
        r=body.role,
    ):
        raise HTTPException(409)
    audit(u, "create")
    return {}


@accounts.put("/users/{name}")
def role(name: str, role: Literal["admin", "analyst", "reader"], u=administrator):
    if u["name"] == name:
        raise HTTPException(403)
    with engine.begin() as conn:
        if not conn.execute(
            text("update users set role=:role where name=:name"),
            {"name": name, "role": role},
        ).rowcount:
            raise HTTPException(404)
        conn.execute(text("delete from sessions where name=:name"), {"name": name})
        conn.execute(text("delete from shares where name=:name"), {"name": name})
    audit(u, "role")
    return {}


@accounts.put("/retention")
def retention(days: int, u=administrator):
    if not 1 <= days <= 365:
        raise HTTPException(422)
    execute("update settings set days=:d", d=days)
    return {}


ACCESS = "((:role='admin' and owner not like 'local:%') or (:role in ('analyst','local') and owner=:name) or (:role='reader' and jobs.id in (select job from shares where name=:name)))"


def scoped(sql, u, **kw):
    return execute(
        sql.replace("{access}", ACCESS), role=u["role"], name=u["name"], **kw
    )


def unpack(row):
    result = json.loads(row.pop("result") or "{}")
    return {"score": None, "level": None} | row | result


def get(id, u):
    rows = scoped("select * from jobs where id=:key and {access}", u, key=id)
    if not rows:
        raise HTTPException(404)
    return unpack(rows[0])


def writer(u):
    if u["role"] == "reader":
        raise HTTPException(403)


EXAMPLES = {
    "account": "08-account.eml",
    "form": "04-form.eml",
    "filename": "05-filename.eml",
    "calendar": "06-calendar.eml",
    "qr": "07-qr.eml",
}


@api.post("/examples/{example}", status_code=202)
def example_analysis(example: str, response: Response, u=current_user):
    writer(u)
    if example not in EXAMPLES:
        raise HTTPException(404)
    raw = (Path("tests/fixtures/synthetic") / EXAMPLES[example]).read_bytes()
    return enqueue(raw, "eml", response, u)


@api.post("/analyses", status_code=202)
def upload(file: UploadFile, response: Response, u=current_user):
    writer(u)
    fmt = (file.filename or "").lower().rpartition(".")[2]
    if fmt in ("png", "jpg", "jpeg", "webp"):
        fmt = "image"
    if fmt not in ("eml", "msg", "pdf", "image"):
        raise HTTPException(415)
    raw = file.file.read(10485761)
    if not raw:
        raise HTTPException(422)
    if len(raw) > 10485760:
        raise HTTPException(413)
    if fmt == "pdf" and not raw.startswith(b"%PDF-"):
        raise HTTPException(422)
    if fmt == "image" and not (
        raw.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"))
        or (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")
    ):
        raise HTTPException(422)
    if fmt in ("pdf", "image") and len(raw) > 5242880:
        raise HTTPException(413)
    return enqueue(raw, fmt, response, u)


class LinkRequest(BaseModel):
    url: str = Field(min_length=8, max_length=8192)


@api.post("/links", status_code=202)
def inspect_link(link: LinkRequest, response: Response, u=current_user):
    writer(u)
    value = link.url.strip()
    try:
        if not re.fullmatch(r"https?://[^\s<>\\\x00-\x1f]+", value, re.IGNORECASE):
            raise ValueError
        parts = urlsplit(value)
        if not parts.hostname or parts.port == 0:
            raise ValueError
    except ValueError as exc:
        raise HTTPException(422) from exc
    return enqueue(value.encode(), "url", response, u)


def enqueue(raw, fmt, response, u):
    key = token()
    path = exchange / (key + ".raw")
    path.write_bytes(raw)
    try:
        params = {
            "id": key,
            "owner": u["name"],
            "t": now(),
            "fmt": fmt,
            "size": len(raw),
            "sha": hashlib.sha256(raw).hexdigest(),
            "deadline": now() + 270,
            "engine": ENGINE,
            "ruleset": VERSION,
        }
        with engine.begin() as conn:
            if u["role"] == "local":
                conn.execute(
                    text("insert or ignore into users values(:owner,'','local')"),
                    params,
                )
            if not conn.execute(
                text("""insert into jobs(id,owner,created,format,size,sha256,status,deadline,engine,ruleset)
            select :id,:owner,:t,:fmt,:size,:sha,'queued',:deadline,:engine,:ruleset where
            (select count(*) from jobs where status in ('running','queued'))<8"""),
                params,
            ).rowcount:
                raise HTTPException(429)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    response.headers["Location"] = "/api/v1/analyses/" + key
    return {"id": key, "status": "queued"}


@api.get("/analyses")
def history(
    q: str = "",
    review: str = "",
    campaign: str = "",
    status: str = "",
    level: str = "",
    format: str = "",
    start: int = 0,
    end: int = 9999999999,
    page: int = 1,
    u=current_user,
):
    rows = scoped(
        """WITH visible AS (
    SELECT jobs.*, jobs.rowid as seq, (select label from reviews where job=jobs.id and jobs.owner=:name) as review,
    case when format in ('eml','msg') and json_extract(result,'$.score')>=50 then (
       select json_extract(value,'$.value') from json_each(jobs.result,'$.indicators')
       where json_extract(value,'$.source') in ('HTML','Embedded URL','text','QR','PDF link','PDF QR','PDF text')
       order by case json_extract(value,'$.source') when 'Embedded URL' then 0 else 1 end, key limit 1
    ) end as destination from jobs where {access}
 ), groupset AS (
    SELECT destination, count(distinct sha256) as related from visible where destination is not null group by destination having count(distinct sha256)>1
 ), ranked AS (
    SELECT *,count(*) over(partition by sha256) as copies from visible
 )
 select ranked.*,groupset.related,groupset.destination as campaign from ranked left join groupset using(destination)
 where created between :start and :end
 and (:review='' or review=:review)
 and (:campaign='' or groupset.destination=:campaign)
 and (:status='' or status=:status) and (:fmt='' or format=:fmt)
 and (:level='' or json_extract(result,'$.level')=:level)
 and (:q='' or instr(search_text(json_extract(result,'$.subject')),search_text(:q)) or id=:q
 or (length(:q)>=8 and (instr(sha256,lower(:q)) or exists(select 1 from json_each(result,'$.attachments') where instr(json_extract(value,'$.sha256'),lower(:q)))))
 or exists(select 1 from json_each(result,'$.indicators') where instr(lower(json_extract(value,'$.value')),lower(:indicator))))
 order by created desc,seq desc limit 21 offset :offset""",
        u,
        start=start,
        end=end,
        status=status,
        fmt=format,
        level=level,
        q=q,
        review=review,
        campaign=campaign,
        indicator=q.lower()
        .replace("[.]", ".")
        .replace("[:]", ":")
        .replace(".", "[.]")
        .replace(":", "[:]"),
        offset=max(0, page - 1) * 20,
    )
    return {
        "items": [
            {
                k: v
                for k, v in unpack(r).items()
                if k
                in (
                    "id",
                    "created",
                    "format",
                    "subject",
                    "status",
                    "level",
                    "score",
                    "review",
                    "copies",
                    "related",
                    "campaign",
                )
            }
            for r in rows[:20]
        ],
        "more": len(rows) > 20,
    }


class Selection(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=20)


class Review(BaseModel):
    label: Literal["legitimate", "suspicious", "fraud", ""]


@api.put("/analyses/{id}/review")
def review_job(id: str, review: Review, u=current_user):
    writer(u)
    job = get(id, u)
    if job["owner"] != u["name"]:
        raise HTTPException(404)
    if job["status"] not in ("completed", "partial"):
        raise HTTPException(409)
    if review.label:
        if not execute(
            "insert or replace into reviews(job,label) select id,:label from jobs where owner=:owner and id=:id",
            owner=u["name"],
            id=id,
            label=review.label,
        ):
            raise HTTPException(404)
    else:
        execute("delete from reviews where job=:id", id=id)
    return review


@api.post("/selection/{action}")
def selection(action: Literal["export", "delete"], batch: Selection, u=current_user):
    writer(u)
    ids = set(batch.ids)
    with engine.begin() as conn:
        params = {"owner": u["name"], "ids": json.dumps(sorted(ids))}
        rows = (
            conn.execute(
                text(
                    """select * from jobs where owner=:owner and id in (select value from json_each(:ids)) order by created desc,id"""
                ),
                params,
            )
            .mappings()
            .all()
        )
        if len(rows) != len(ids):
            raise HTTPException(404)
        if action == "export":
            if any(r["status"] not in ("completed", "partial") for r in rows):
                raise HTTPException(409)
            return [
                unpack(
                    {
                        k: v
                        for k, v in row.items()
                        if k not in ("owner", "attempt", "deadline")
                    }
                )
                for row in rows
            ]
        conn.execute(
            text(
                "delete from jobs where owner=:owner and id in (select value from json_each(:ids))"
            ),
            params,
        )
    for key in ids:
        clear(key)
    audit(u, "delete")
    return {"deleted": len(ids)}


@api.get("/stats")
def stats(start: int = 0, u=current_user):
    return {
        "series": scoped(
            "select date(created,'unixepoch') as day,json_extract(result,'$.level') as level,count(*) as n from jobs where {access} and created>=:start group by day,level order by day",
            u,
            start=start,
        ),
        "rules": scoped(
            "select json_extract(value,'$.rule_id') as rule,count(*) as n from jobs,json_each(jobs.result,'$.findings') where {access} and created>=:start group by rule order by n desc",
            u,
            start=start,
        ),
    }


@api.get("/analyses/{id}")
def detail(id: str, lang: Literal["es", "en"] = "es", u=current_user):
    data = get(id, u)
    owner = data.pop("owner")
    if owner == u["name"]:
        data.update(
            execute(
                """select (select label from reviews where job=:id) as review,count(*) as copies from jobs where owner=:name and sha256=:sha""",
                id=id,
                name=owner,
                sha=data["sha256"],
            )[0]
        )
    if owner == u["name"] and data["status"] in ("completed", "partial"):
        data["preview"], data["preview_ttl"] = reading.read_with_ttl(id)
    data["explanations"] = explanations(data, lang == "en")
    return data


@accounts.put("/analyses/{id}/share")
def share(id: str, name: str, grant: bool, u=administrator):
    get(id, u)
    if not execute("select 1 from users where name=:n and role='reader'", n=name):
        raise HTTPException(422)
    execute(
        "insert or ignore into shares values(:id,:n)"
        if grant
        else "delete from shares where job=:id and name=:n",
        id=id,
        n=name,
    )
    audit(u, "grant" if grant else "revoke")
    return {}


@api.delete("/analyses/{id}")
def delete(id: str, u=current_user):
    writer(u)
    get(id, u)
    execute("delete from jobs where id=:k", k=id)
    clear(id)
    audit(u, "delete")
    return {}


@api.get("/analyses/{id}/report")
def report(
    id: str,
    format: Literal["pdf", "json", "csv"],
    lang: Literal["es", "en"] = "es",
    u=current_user,
):
    data = get(id, u)
    if data["status"] not in ("completed", "partial"):
        raise HTTPException(409)
    data.pop("owner")
    if format == "csv":
        return Response(
            indicators_csv(data),
            media_type="text/csv",
            headers={
                "Content-Disposition": 'attachment; filename="phishguard-ioc.csv"'
            },
        )
    data["language"] = lang
    data["labels"] = describe(data, lang == "en")
    return Response(
        pdf(data, lang == "en") if format == "pdf" else json.dumps(data),
        media_type="application/" + format,
        headers={
            "Content-Disposition": 'attachment; filename="phishguard.' + format + '"'
        },
    )


@api.get("/analyses/{id}/enrich")
def options(id: str, u=current_user):
    writer(u)
    job = get(id, u)
    return {
        p: preview(job, p) if p in registry and job["score"] is not None else None
        for p in names
    }


@api.post("/analyses/{id}/enrich")
def enrich(id: str, provider: str, confirmed: dict, u=current_user):
    writer(u)
    if provider not in names:
        raise HTTPException(422)
    result = dispatch(provider, get(id, u), confirmed)
    audit(u, provider + "_" + result["state"])
    return result


@accounts.get("/auth/session")
def session(req: Request):
    try:
        return user(req)
    except HTTPException:
        return None


def workspace(req: Request, response: Response):
    # Local access is bound to this browser, never to a pre-existing account.
    sid = req.cookies.get("pg_local", "")
    if len(sid) != 48 or any(c not in "0123456789abcdef" for c in sid):
        sid = token()
    if req.method == "POST":
        response.set_cookie(
            "pg_local",
            sid,
            httponly=True,
            samesite="strict",
            secure=req.url.scheme == "https",
            max_age=30 * 86400,
        )
    return {"role": "local", "name": "local:" + digest(sid)}


def build_app(*, direct=True):
    service = FastAPI(
        title="PhishGuard",
        version=tomllib.loads(
            (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text("utf8")
        )["project"]["version"],
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json",
    )
    service.state.direct = direct
    service.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"]
    )
    service.add_exception_handler(HTTPException, reject)
    service.add_exception_handler(RequestValidationError, invalid)
    service.middleware("http")(guard)
    service.include_router(api)
    if direct:
        service.dependency_overrides[user] = workspace
    else:
        service.include_router(accounts)
    return service


app = build_app()
