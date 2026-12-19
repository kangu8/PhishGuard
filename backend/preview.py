"""Owner-only short-lived reading copies, outside SQLite and exports."""

from threading import RLock
from time import monotonic
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

TTL = 15 * 60
CAPACITY = 32
lock = RLock()
_copies: dict[str, tuple[float, dict]] = {}


Host = Annotated[str, Field(max_length=509, pattern=r"^(?:[a-z0-9-]|\[[.:]\])+$")]


class Part(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=16000)
    kind: Literal[
        "text", "bold", "italic", "quote", "heading", "pre", "break", "link", "image"
    ]
    text: str
    target: Host | None = None
    embedded: Host | None = None


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=500)
    subject: str
    sender: str
    address: str
    to: str
    cc: str
    reply: str
    sent: str
    parts: list[Part] = Field(max_length=400)
    plain: str = Field(max_length=16000)
    files: list[str] = Field(max_length=50)
    truncated: bool


def expire():
    with lock:
        now = monotonic()
        for key in [key for key, (deadline, _) in _copies.items() if deadline <= now]:
            del _copies[key]


def remember(key, raw):
    try:
        data = Preview.model_validate(raw).model_dump(exclude_none=True)
    except ValidationError:
        return
    with lock:
        expire()
        if len(_copies) >= CAPACITY:
            del _copies[next(iter(_copies))]
        _copies[key] = (monotonic() + TTL, data)


def forget(key):
    with lock:
        _copies.pop(key, None)


def read_with_ttl(key):
    with lock:
        expire()
        entry = _copies.get(key)
        if entry is None:
            return None, 0
        return entry[1], max(0, int(entry[0] - monotonic()))


def read(key):
    return read_with_ttl(key)[0]
