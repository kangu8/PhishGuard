import json
from email.message import EmailMessage

import pytest
from pydantic import ValidationError

from backend.jobs import Result
from processor.engine import analyze


def scan(html):
    m = EmailMessage()
    m["From"] = "a@one.example"
    m["Authentication-Results"] = "mx.one.example; dkim=fail; spf=fail"
    m.set_content("Test only")
    m.add_alternative(html, subtype="html", cte="base64")
    r = analyze(m.as_bytes(), "eml")
    Result.model_validate({"id": "a" * 48, **r})
    with pytest.raises(ValidationError):
        Result.model_validate({"id": "a" * 48, **r, "score": r["score"] + 1})
    return r


@pytest.mark.parametrize(
    "html,score",
    [
        ('<a href="//one.example">other.example</a>', 35),
        ('<a href="https://sub.one.example/">one.example</a>', 0),
        ('<base href="https://other.example/"><a href="/qa">one.example</a>', 35),
        ('<a href="https://one.example.host.example/">Test</a>', 35),
        ('<a href="https://192.0.2.1/">Test</a>', 15),
        ('<a href="https://[2001:db8::1]/">Test</a>', 15),
        ('<a href="mailto:test@one.example">Test</a>', 0),
        ("<p>Never send a password immediately.</p>", 0),
        ("<p>Nunca envía credenciales ahora.</p>", 0),
        ('<input type="text" disabled>', 0),
        ("<p>Example: &lt;input type=password&gt;</p>", 0),
    ],
)
def test_url_context(html, score):
    assert scan(html)["score"] == score


def test_redaction():
    result = scan(
        2
        * '<a href="https://test:private@other.example/private?private=1#private">Test</a>'
    )
    assert result["score"] == 30
    assert "private" not in json.dumps(result)
    assert len(result["findings"][0]["evidence"]) == 2


@pytest.mark.parametrize(
    "inner_host,expected", [("inner.example", 50), ("outer.example", 15)]
)
def test_forwarded_message_has_its_own_sender(inner_host, expected):
    outer = EmailMessage()
    outer["From"] = "lab@outer.example"
    outer["Authentication-Results"] = "mx.outer.example; spf=none"
    outer.set_content("Test")
    inner = EmailMessage()
    inner["From"] = "lab@inner.example"
    inner["Reply-To"] = "office@another.example"
    inner["Authentication-Results"] = "mx.inner.example; spf=pass"
    inner.set_content("Test")
    inner.add_alternative(
        f'<a href="https://{inner_host}.host.example/">Test</a>', subtype="html"
    )
    outer.add_attachment(inner)
    result = analyze(outer.as_bytes(), "eml")
    assert result["score"] == expected
    assert result["authentication"] == ["spf=none"]
    assert result["coverage"] == ["forwarded"]
    assert {f["source"] for f in result["findings"]} == {"Attached email"}


def test_ipv6_is_neutralized():
    result = scan('<a href="https://[2001:db8::1]/">Example</a>')
    assert "2001:db8" not in json.dumps(result)
    assert result["findings"][0]["evidence"] == ["2001[:]db8[:][:]1"]


def test_file_name_is_not_file_content():
    message = EmailMessage()
    message["From"] = "demo@outer.example"
    message.set_content("Test")
    message.add_attachment(
        b"Plain text",
        maintype="application",
        subtype="octet-stream",
        filename="case.html",
    )
    result = analyze(message.as_bytes(), "eml")
    assert result["attachments"][0]["observed"] == "unknown"
    assert result["coverage"] == ["attachment"]
    assert result["score"] == 0
