"""Optional private services on a dedicated, operator-managed network."""

import hashlib
import hmac
import json
import os
import time
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from threading import Lock

from backend.providers import Adapter


def post(service, path, payload, headers, timeout):
    host, port = {"ollama": ("ollama", 11434), "n8n": ("n8n", 5678)}[service]
    conn = HTTPConnection(host, port, timeout=timeout)
    try:
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        conn.request(
            "POST", path, body, {"Content-Type": "application/json", **headers}
        )
        response = conn.getresponse()
        raw = response.read(32769)
        if len(raw) > 32768:
            raise ValueError
        return response.status, json.loads(
            raw
        ) if service == "ollama" and response.status == 200 else {}
    except HTTPException as exc:
        raise OSError from exc
    finally:
        conn.close()


def configure(registry):
    model = os.getenv("PG_OLLAMA_MODEL")
    if model and os.getenv("PG_ENABLE_OLLAMA") == "1":

        def generate(data, headers, timeout):
            request = {
                "model": model,
                "stream": False,
                "format": "json",
                "prompt": "Return JSON with a single short explanation string, words and commas only. Explain these rule IDs. "
                + json.dumps(data),
                "options": {"num_predict": 128},
            }
            status, response = post(
                "ollama", "/api/generate", request, headers, timeout
            )
            if status != 200:
                return status, {}
            return status, json.loads(response["response"])

        registry["ollama"] = Adapter(generate, model)
    if os.getenv("PG_ENABLE_N8N") == "1":
        key = Path("/run/secrets/n8n").read_bytes().strip()
        if len(key) < 32:
            raise ValueError("Webhook secret too short")

        def send(data, headers, timeout):
            return post("n8n", "/webhook/phishguard", data, headers, timeout)

        registry["n8n"] = Adapter(send, "v1", key)


class ReplayGuard:
    def __init__(self):
        self.seen = {}
        self.lock = Lock()

    def accept(self, body, signature, key):
        if not hmac.compare_digest(
            hmac.new(key, body, hashlib.sha256).hexdigest(), signature
        ):
            return False
        data = json.loads(body)
        now = time.time()
        if abs(now - data["timestamp"]) > 60:
            return False
        with self.lock:
            self.seen = {k: v for k, v in self.seen.items() if v > now}
            if data["event_id"] in self.seen:
                return False
            self.seen[data["event_id"]] = now + 125
            return True
