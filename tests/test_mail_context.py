"""Static, synthetic EML regression pairs. No real mail, accounts or network."""

import json
import socket
from email import policy
from email.message import EmailMessage
from io import BytesIO
from urllib.parse import quote

import pytest
from pypdf import PdfReader

from backend.jobs import Result
from backend.report import pdf
from processor.engine import analyze


def envelope(subject="Laboratorio", sender="taller.example"):
    m = EmailMessage(policy=policy.SMTP)
    m["From"] = f"Laboratorio <test@{sender}>"
    m["To"] = "Pruebas <reader@lab.example>"
    m["Subject"] = subject
    m["Date"] = "Wed, 18 Feb 2026 10:00:00 +0100"
    m["Authentication-Results"] = "mx.lab.example; spf=pass; dkim=pass; dmarc=pass"
    return m


def scan(m, expected):
    result = analyze(m.as_bytes(), "eml", include_preview=True)
    view = result.pop("preview", None)
    assert {f["rule_id"] for f in result["findings"]} == set(expected)
    assert result["score"] == min(100, sum(expected.values()))
    Result.model_validate({"id": "a" * 48, **result})
    assert "private" not in json.dumps(result)
    return result, view


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    attempted = []

    def block(*args, **kwargs):
        attempted.append(True)
        raise AssertionError("Unexpected network access")

    for obj, key in [
        (socket, "getaddrinfo"),
        (socket, "gethostbyname"),
        (socket.socket, "connect"),
    ]:
        monkeypatch.setattr(obj, key, block)
    yield
    assert not attempted


@pytest.mark.parametrize(
    "text,expected",
    [
        ("[test] Responde con tu código de verificación.", {"SECRET_REPLY": 60}),
        ("[test] Share your one-time code.", {"SECRET_REPLY": 60}),
        ("[test] Envía tu contra\u200bseña.", {"SECRET_REPLY": 60}),
        (
            "[test] Cambia la cuenta bancaria para el próximo pago.",
            {"PAYMENT_CHANGE": 50},
        ),
        ("[test] Use the new bank details for the invoice.", {"PAYMENT_CHANGE": 50}),
        ("Tu código de verificación es un dato privado. Nunca lo compartas.", {}),
        ("Nunca envíes tu contraseña. No compartas tu PIN.", {}),
        ("We will never ask you to send your password.", {}),
        ("Do not reply with your verification code.", {}),
        ("La cuenta bancaria no ha cambiado. Resumen de pago.", {}),
        ("Payment received. The invoice is available.", {}),
        ("Cómo cambiar la cuenta bancaria de tu perfil.", {}),
        ("Please reset your password using the official app.", {}),
    ],
)
def test_request_and_notification_pairs(text, expected):
    m = envelope()
    m.set_content(text, cte="quoted-printable")
    scan(m, expected)


@pytest.mark.parametrize(
    "subject,host,label,expected",
    [
        (
            "Cuenta suspendida",
            "otro.example",
            "Verificar cuenta",
            {"EXTERNAL_ACCOUNT": 30, "ACCOUNT_THREAT": 25},
        ),
        (
            "Password expires today",
            "other.example",
            "Sign in",
            {"EXTERNAL_ACCOUNT": 30, "ACCOUNT_THREAT": 25},
        ),
        ("Prueba", "taller.example", "Iniciar sesión", {}),
        ("Prueba", "portal.taller.example", "Verifica tu identidad", {}),
        ("Prueba", "otro.example", "Calendario", {}),
        ("Aviso de cuenta suspendida", "otro.example", "Cancelar suscripción", {}),
        ("Account locked", "other.example", "Privacy policy", {}),
        ("Aviso", "other.example", "Acceder a mi cuenta", {"EXTERNAL_ACCOUNT": 30}),
        (
            "Prueba",
            "talller.example",
            "Iniciar sesión",
            {"SENDER_LOOKALIKE": 25, "EXTERNAL_ACCOUNT": 30},
        ),
        ("Prueba", "tаller.example", "Documento", {"MIXED_SCRIPT": 25}),
        ("Prueba", "cafetería.example", "Agenda", {}),
        ("Prueba", "пример.example", "Agenda", {}),
    ],
)
def test_encoded_link_context(subject, host, label, expected):
    m = envelope(subject)
    m.set_content("Test")
    m.add_alternative(
        f'<p><a href="https://{host}/private?id=private"><span>{label}</span></a></p>',
        subtype="html",
        cte="base64",
    )
    result, _ = scan(m, expected)
    assert result["authentication"] == ["spf=pass", "dkim=pass", "dmarc=pass"]
    if "ACCOUNT_THREAT" in expected:
        for en in (True, False):
            doc = PdfReader(BytesIO(pdf(result, en)))
            text = "".join(p.extract_text() for p in doc.pages)
            assert all(code in text for code in expected)
            assert "private?id" not in text and "55 / 100" in text


@pytest.mark.parametrize(
    "target,expected",
    [
        ("portal.taller.example", {}),
        ("otro.example", {"LABEL_TARGET": 35}),
        ("192.0.2.7", {"LABEL_TARGET": 35, "IP_LINK": 15}),
    ],
)
def test_wrapped_destinations(target, expected):
    m = envelope()
    inner = quote("https://" + target + "/private?private=1", safe="")
    url = (
        "https://test.safelinks.protection.outlook.com/?url="
        + inner
        + "&amp;data=private"
    )
    m.set_content(
        f'<a href="{url}">https://taller.example/?ref=private</a>', subtype="html"
    )
    result, view = scan(m, expected)
    assert "private" not in json.dumps(view)
    assert view["parts"][0]["target"] == "test[.]safelinks[.]protection[.]outlook[.]com"
    assert view["parts"][0]["embedded"] == target.replace(".", "[.]")
    assert any(i["source"] == "Embedded URL" for i in result["indicators"])


@pytest.mark.parametrize(
    "html,expected",
    [
        (
            '<form action="https://otro.example/private"><input disabled autocomplete="one-time-code"></form>',
            {"EXTERNAL_FORM": 45},
        ),
        (
            '<form action="https://otro.example/private"><input type="search"></form>',
            {},
        ),
        (
            '<form action="https://taller.example/private"><input autocomplete="one-time-code" disabled></form>',
            {},
        ),
        (
            '<meta http-equiv="Refresh" content="0; URL=https://other.example/private">',
            {"AUTO_REDIRECT": 25},
        ),
        ('<meta http-equiv="refresh" content="30">', {}),
        (
            '<a href="https://other.example/?url=https://taller.example">taller.example</a>',
            {"LABEL_TARGET": 35},
        ),
    ],
)
def test_static_html_controls(html, expected):
    m = envelope()
    m.set_content("Control")
    m.add_alternative(html, subtype="html")
    scan(m, expected)


@pytest.mark.parametrize("kind", ["message/rfc822", "application/octet-stream"])
def test_wrapped_eml_uses_inner_identity(kind):
    m = envelope()
    m.set_content("Test")
    inner = envelope("Account locked", "inner.example")
    inner.set_content(
        '<a href="https://taller.example/private">Sign in</a>', subtype="html"
    )
    m.add_attachment(
        inner.as_bytes(),
        maintype=kind.split("/")[0],
        subtype=kind.split("/")[1],
        filename="sample.eml",
        cte="base64",
    )
    result, view = scan(m, {"EXTERNAL_ACCOUNT": 30, "ACCOUNT_THREAT": 25})
    assert "forwarded" in result["coverage"]
    assert all(f["source"] == "Attached email" for f in result["findings"])
    assert "Sign in" not in json.dumps(view)


def test_plain_url_and_coded_subject():
    m = envelope("Cuenta bloqueada")
    m.set_content(
        "Verificar identidad: https://other.example/private",
        charset="iso-8859-1",
        cte="quoted-printable",
    )
    result, _ = scan(m, {"EXTERNAL_ACCOUNT": 30, "ACCOUNT_THREAT": 25})
    threat = next(f for f in result["findings"] if f["rule_id"] == "ACCOUNT_THREAT")
    assert threat["source"] == "Subject" and threat["evidence"] == [
        "cuenta … bloqueada → other[.]example"
    ]


def test_bom_and_authentication_claims_do_not_decide_risk():
    m = envelope()
    m.replace_header(
        "Authentication-Results",
        "mx.lab.example; spf = fail (dkim=pass); dkim = fail; dmarc = fail",
    )
    m.set_content("Control")
    r = analyze(b"\xef\xbb\xbf" + m.as_bytes(), "eml")
    assert r["authentication"] == ["spf=fail", "dkim=fail", "dmarc=fail"]
    assert r["score"] == 0 and not r["spf_verified"]


def test_missing_html_type_and_table_layout():
    m = envelope()
    m.set_content(
        "<html><body><table><tr><td>Cuenta bloqueada. Verifica tu identidad.</td></tr>"
        '<tr><td><a href="https://otro.example/private">Continuar</a></td></tr></table></body></html>',
        subtype="plain",
        cte="base64",
    )
    result, view = scan(m, {"EXTERNAL_ACCOUNT": 30, "ACCOUNT_THREAT": 25})
    assert "mime" in result["coverage"]
    assert not view["plain"] and "private" not in json.dumps(view)


def test_different_links_and_mime_parts_are_not_combined():
    m = envelope("Account locked")
    m.set_content("Verify your identity.")
    m.add_alternative(
        '<p><a href="https://taller.example/">Sign in</a></p>'
        '<p><a href="https://lab.example/">Newsletter</a></p>',
        subtype="html",
    )
    scan(m, {})


@pytest.mark.parametrize(
    "wrapper",
    [
        "https://test.safelinks.protection.outlook.com.example/?url=",
        "https://www.google.com/url?q=https%3A%2F%2Fone.example&url=",
        "https://lab.example/?url=",
    ],
)
def test_ambiguous_or_unknown_wrappers_are_not_trusted(wrapper):
    m = envelope()
    m.set_content(
        f'<a href="{wrapper}https%3A%2F%2Ftaller.example">taller.example</a>',
        subtype="html",
    )
    result, view = scan(m, {"LABEL_TARGET": 35})
    assert "embedded" not in view["parts"][0]
    assert not any(i["source"] == "Embedded URL" for i in result["indicators"])


def test_mixed_mime_repeats_are_not_extra_points():
    m = envelope("Cuenta suspendida")
    m.set_content(
        "Verifica tu cuenta: https://otro.example/private", cte="quoted-printable"
    )
    m.add_alternative(
        '<a href="https://otro.example/private">Verificar cuenta</a>' * 3,
        subtype="html",
    )
    result, _ = scan(m, {"EXTERNAL_ACCOUNT": 30, "ACCOUNT_THREAT": 25})
    assert len(result["findings"]) == 2 and all(
        len(f["evidence"]) == 4 for f in result["findings"]
    )


def test_link_limit_is_visible():
    m = envelope()
    m.set_content('<a href="https://lab.example/">Agenda</a>' * 510, subtype="html")
    result, _ = scan(m, {})
    assert "limit" in result["coverage"]


def test_invalid_attached_eml_is_partial():
    m = envelope()
    m.set_content("Test")
    m.add_attachment(
        b"plain", maintype="application", subtype="octet-stream", filename="test.eml"
    )
    result, _ = scan(m, {})
    assert "mime" in result["coverage"] and "forwarded" not in result["coverage"]


@pytest.mark.parametrize(
    "subject,marker",
    [
        ("Código de verificación 123456", "123456"),
        ("Your one-time code is 789 012", "789"),
        ("OTP 123-456", "123"),
    ],
)
def test_numeric_access_codes_never_enter_history_or_reports(subject, marker):
    m = envelope(subject)
    m.set_content("Test")
    result, _ = scan(m, {})
    assert marker not in result["subject"]
    text = PdfReader(BytesIO(pdf(result, False))).pages[0].extract_text()
    assert marker not in text


def test_plain_notice_in_html_is_not_a_request():
    m = envelope()
    m.set_content(
        "<p>We will never ask you to <b>send your password</b>.</p>", subtype="html"
    )
    scan(m, {})


@pytest.mark.parametrize(
    "body,expected",
    [
        ("[test] Responde con tu\ncódigo de verificación.", {"SECRET_REPLY": 60}),
        ("[test] Never\nsend your password.", {}),
        ("[test] No compartas tu PIN.\nLa cuenta bancaria no ha cambiado.", {}),
        (
            "[test] No compartas tu PIN\n\nResponde con tu código de acceso.",
            {"SECRET_REPLY": 60},
        ),
        (
            "Cuenta suspendida. Verifica tu identidad.\nhttps://otro.example/",
            {"EXTERNAL_ACCOUNT": 30, "ACCOUNT_THREAT": 25},
        ),
        ("Verify your account.\nhttps://taller.example/\nhttps://otro.example/", {}),
        (
            "Verifica tu cuenta en la aplicación.\n\nAviso legal: https://otro.example/",
            {},
        ),
        ("Verifica tu cuenta en la aplicación.\nPrivacidad: https://otro.example/", {}),
        ("Never verify your account here.\nhttps://otro.example/", {}),
    ],
)
def test_plain_text_line_wrapping(body, expected):
    m = envelope()
    m.set_content(body, cte="quoted-printable")
    scan(m, expected)


def test_long_link_does_not_hide_unrelated_evidence():
    m = envelope()
    m.set_content(
        '<a href="https://lab.example/' + "x" * 8300 + '">Control</a>'
        '<a href="https://192.0.2.31/">Test</a>',
        subtype="html",
    )
    result, _ = scan(m, {"IP_LINK": 15})
    assert "limit" in result["coverage"]
