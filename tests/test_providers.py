import pytest

from backend.providers import Adapter, dispatch, preview

job = {
    "score": 15,
    "ruleset": "v1",
    "findings": [{"rule_id": "REPLY_DOMAIN"}],
    "sha256": "a" * 64,
    "subject": "private",
}


@pytest.mark.parametrize("provider", ["virustotal", "ollama", "external_ai", "n8n"])
def test_a12_a13(provider):
    calls = []

    def send(payload, headers, timeout):
        calls.append((payload, headers))
        if status == 0:
            raise TimeoutError
        return status, response

    adapters = {provider: Adapter(send, "test", b"test")}
    data = preview(job, provider)
    assert dispatch(provider, job, data)["state"] == "disabled"
    assert dispatch(provider, job, {}, adapters)["state"] == "skipped"
    assert not calls
    response = {}
    for status, reason in [(0, "timeout"), (429, "quota"), (500, "http")]:
        assert dispatch(provider, job, data, adapters)["reason"] == reason
    status = 200
    if provider != "n8n":
        assert dispatch(provider, job, data, adapters)["reason"] == "format"
    response = {
        "explanation": "Review sender",
        "data": {"attributes": {"last_analysis_stats": {"malicious": 2}}},
    }
    assert dispatch(provider, job, data, adapters)["state"] == "checked"
    if provider == "n8n":
        assert calls[-1][1]["X-Signature"] != calls[-2][1]["X-Signature"]
    assert job["score"] == 15 and "private" not in str(calls)


def test_local_services(monkeypatch):
    import json
    import secrets

    from backend import local_services as local

    adapters = {}
    monkeypatch.setenv("PG_ENABLE_OLLAMA", "1")
    monkeypatch.setenv("PG_OLLAMA_MODEL", "test")
    monkeypatch.setenv("PG_ENABLE_N8N", "1")
    key = secrets.token_hex(32).encode()
    monkeypatch.setattr(local.Path, "read_bytes", lambda self: key)
    local.configure(adapters)
    guard = local.ReplayGuard()

    def fake(service, path, payload, headers, timeout):
        if service == "ollama":
            assert "private" not in payload["prompt"]
            return 200, {"response": json.dumps({"explanation": "Review sender"})}
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        signature = headers["X-Signature"]
        assert guard.accept(body, signature, key)
        assert not guard.accept(body, signature, key)
        return 200, {}

    monkeypatch.setattr(local, "post", fake)
    for provider in ("n8n", "ollama"):
        assert (
            dispatch(provider, job, preview(job, provider), adapters)["state"]
            == "checked"
        )
