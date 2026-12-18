"""Opt-in adapters. No transport is installed by default."""

import hashlib
import hmac
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from uuid import uuid4

names = (
    "virustotal",
    "abuseipdb",
    "urlhaus",
    "phishtank",
    "safe_browsing",
    "otx",
    "rdap",
    "dns",
    "ollama",
    "external_ai",
    "n8n",
)


def preview(job, provider):
    if provider == "virustotal":
        return {"sha256": job["sha256"]}
    if provider in ("ollama", "external_ai", "n8n"):
        return {
            "score": job["score"],
            "ruleset": job["ruleset"],
            "rules": [x["rule_id"] for x in job["findings"]],
        }
    return None


@dataclass(frozen=True)
class Adapter:
    send: Callable
    version: str
    signing_key: bytes = b""


registry: dict[str, Adapter] = {}


def dispatch(provider, job, confirmed, adapters=None):
    adapter = (registry if adapters is None else adapters).get(provider)
    payload = preview(job, provider)
    if not adapter or not payload:
        return {"state": "disabled"}
    if confirmed != payload or job.get("score") is None:
        return {"state": "skipped"}
    headers = {}
    if provider == "n8n":
        if not adapter.signing_key:
            return {"state": "disabled"}
        payload = dict(payload, event_id=uuid4().hex, timestamp=int(time.time()))
        signature = hmac.new(
            adapter.signing_key,
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(),
            hashlib.sha256,
        )
        headers["X-Signature"] = signature.hexdigest()
    try:
        status, response = adapter.send(payload, headers, timeout=4)
        if status == 429:
            return {"state": "unavailable", "reason": "quota"}
        if status == 404:
            return {"state": "unknown"}
        if not 200 <= status < 300:
            return {"state": "unavailable", "reason": "http"}
        if provider == "virustotal":
            count = response["data"]["attributes"]["last_analysis_stats"]["malicious"]
            if type(count) is not int or count < 0:
                raise ValueError
            result = {"malicious": count}
        elif provider == "n8n":
            result = {"event_id": payload["event_id"]}
        else:
            message = response["explanation"]
            if not isinstance(message, str) or not re.fullmatch(
                r"[\w ,áéíóúñ-]{1,400}", message
            ):
                raise ValueError
            result = {"ai_explanation": message}
        return dict(state="checked", version=adapter.version, **result)
    except (TimeoutError, OSError):
        return {"state": "unavailable", "reason": "timeout"}
    except (ValueError, TypeError, KeyError):
        return {"state": "unavailable", "reason": "format"}
