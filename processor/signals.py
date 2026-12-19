"""Static indicators. No calls to destinations, resolvers or reputation services."""

import re
import unicodedata
from ipaddress import ip_address
from urllib.parse import parse_qsl, urljoin, urlsplit

from processor.context import INVISIBLE, WARNING, WEB_TEXT
from processor.identity import access_transport, inspect_brand

ACTIVE_EXTENSIONS = frozenset(
    [
        "exe",
        "scr",
        "com",
        "msi",
        "js",
        "jse",
        "vbs",
        "vbe",
        "wsf",
        "bat",
        "cmd",
        "hta",
        "ps1",
        "lnk",
        "pif",
        "jar",
        "reg",
        "iso",
        "img",
    ]
)
DECOY_EXTENSIONS = frozenset(
    ["pdf", "doc", "docx", "xls", "xlsx", "jpg", "jpeg", "png", "txt", "csv", "zip"]
)


def attachment_signals(filename, hit):
    name = unicodedata.normalize("NFKC", filename or "").casefold().rstrip(" .")
    parts = name.split(".")
    if len(parts) < 2 or parts[-1] not in ACTIVE_EXTENSIONS:
        return
    hit("ACTIVE_ATTACHMENT", "MIME", "[.]" + parts[-1])
    if len(parts) > 2 and parts[-2] in DECOY_EXTENSIONS:
        hit("DOUBLE_EXTENSION", "MIME", "[.]" + parts[-2] + "[.]" + parts[-1])


def resolve_target(value, base=""):
    value = value.strip().replace("\\", "/")
    try:
        return (
            urljoin(base, value)
            if base and value and not value.startswith("#")
            else value
        )
    except ValueError:
        return ""


def parse_target(value):
    """Return only the hostname and presence of user-info. Discard paths and secrets."""
    value = value.strip().replace("\\", "/")
    try:
        if value.startswith("//"):
            value = "https:" + value
        if not re.match(r"^https?://", value, re.IGNORECASE):
            return "", False
        u = urlsplit(value)
        host = (u.hostname or "").rstrip(".").encode("idna").decode("ascii").lower()
        if not host or len(host) > 253 or "%" in host:
            return "", False
        if ":" in host:
            host = str(ip_address(host))
        elif not re.fullmatch(r"[a-z0-9.-]+", host):
            return "", False
        return host, u.username is not None
    except (ValueError, UnicodeError):
        return "", False


def wrapped_links(value):
    """Only unwrap recognized, unambiguous HTTPS formats. Never follow a redirect."""
    for _ in range(2):
        if len(value) > 8192:
            return
        host, userinfo = parse_target(value)
        if not host or userinfo:
            return
        try:
            u = urlsplit(value)
            if u.scheme != "https" or u.port not in (443, None):
                return
            if (
                host == "safelinks.protection.outlook.com"
                or host.endswith(".safelinks.protection.outlook.com")
            ) and u.path in ("", "/"):
                keys = {"url"}
            elif host in ("www.google.com", "google.com") and u.path == "/url":
                keys = {"url", "q"}
            else:
                return
            urls = [
                v
                for k, v in parse_qsl(
                    u.query, keep_blank_values=True, max_num_fields=40
                )
                if k in keys
            ]
            if len(urls) != 1 or not parse_target(urls[0])[0]:
                return
            value = urls[0]
            yield value
        except ValueError:
            return


def inspect_target(value, source, senders, domain, observe, hit):
    host, userinfo = parse_target(value)
    if not host:
        return ""
    try:
        address = ip_address(host)
    except ValueError:
        address = None
        target = domain(host)
    else:
        target = str(address)
    if not target:
        return ""
    safe = observe(target, source)
    if address is None:
        inspect_brand(host, target, source, hit)
    access_transport(value, safe, source, hit)
    if userinfo:
        hit("USERINFO_LINK", source, "[…]@" + safe)
    if address is not None:
        hit("IP_LINK", source, safe)
    for sender in senders:
        if sender and target != sender and "." + sender + "." in "." + host + ".":
            hit("SENDER_SUBDOMAIN", source, sender.replace(".", "[.]") + " → " + safe)
    return safe


def pressure(text, source, hit):
    text = unicodedata.normalize(
        "NFKC", INVISIBLE.sub("", WEB_TEXT.sub(" ", text))
    ).casefold()
    for sentence in re.split(r"[.!?\n]", text):
        a = re.search(
            r"\b(urgente?|immediately|ahora|inmediatamente|today|hoy|en 24 horas|within 24 hours)\b",
            sentence,
        )
        b = re.search(
            r"\b(verify|send|confirm|enter|reset|update|envía|envie|verifica|confirma|introduce|ingresa|actualiza|restablece)\b.{0,50}?\b(password|credentials|contraseña|credenciales|pin|código de acceso|verification code)\b",
            sentence,
        )
        if a and b and not WARNING.search(sentence[: b.start()]):
            hit("PRESSURE", source, a[0] + " + " + b[1] + " … " + b[2])
