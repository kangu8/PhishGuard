import hashlib
import io
import os
import re
import unicodedata
from difflib import SequenceMatcher
from email import policy
from email.parser import BytesParser
from ipaddress import ip_address
from urllib.parse import urlsplit

import olefile
import tldextract
import zxingcpp
from bs4 import BeautifulSoup
from PIL import Image

from processor.preview import has_visible_text, readable, reading_copy
from processor.signals import (
    attachment_signals,
    inspect_target,
    pressure,
    resolve_target,
)
from scoring import ENGINE, VERSION, WEIGHTS, verdict

suffix = tldextract.TLDExtract(
    suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True
)


def domain(name):
    try:
        host = name.strip().lower().rstrip(".").encode("idna").decode()
        if not re.fullmatch(r"(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z0-9-]+", host):
            return ""
        return suffix(host).top_domain_under_public_suffix or ".".join(
            host.split(".")[-2:]
        )
    except (ValueError, AttributeError):
        return ""


def web(s):
    try:
        u = urlsplit(s if "://" in s else "https://" + s)
        if u.scheme not in ("http", "https"):
            return ""
        try:
            return str(ip_address(u.hostname))
        except ValueError:
            return domain(u.hostname)
    except ValueError:
        return ""


def safe(s):
    s = re.sub(r"\S*(?:@|://|\?|=)\S*", "[…]", str(s)[:600])
    return re.sub(r"[^\w \[\]…()-]", " ", s)[:90]


def msg(raw):
    from email.message import EmailMessage

    with olefile.OleFileIO(io.BytesIO(raw)) as obj:

        def read(tag, path=""):
            key = path + "__substg1.0_" + tag
            return obj.openstream(key).read() if obj.exists(key) else b""

        def string(tag):
            return read(tag + "001F").decode("utf-16-le", "replace").strip("\x00")

        if not obj.exists("__properties_version1.0") or not string("001A").startswith(
            "IPM.Note"
        ):
            raise ValueError
        m = (
            BytesParser(policy=policy.default).parsebytes(
                string("007D").encode() + b"\n\n", headersonly=True
            )
            if string("007D")
            else EmailMessage()
        )
        for k, v in [
            ("From", string("5D01") or string("0C1F")),
            ("Subject", string("0037")),
        ]:
            if v and not m[k]:
                m[k] = v
        m.set_content(string("1000"))
        if read("10130102"):
            m.add_alternative(read("10130102").decode(errors="replace"), subtype="html")
        for path in obj.listdir(storages=True, streams=False):
            if len(path) == 1 and path[0].startswith("__attach"):
                p = path[0] + "/"
                mime = read("370E001F", p).decode("utf-16-le", "replace").strip("\0")
                a, b = (
                    mime.split("/", 1)
                    if "/" in mime
                    else ("application", "octet-stream")
                )
                m.add_attachment(read("37010102", p), maintype=a, subtype=b)
        return m


def analyze(raw, fmt, *, include_preview=False):
    if not raw or len(raw) > 10485760:
        raise ValueError
    m = msg(raw) if fmt == "msg" else BytesParser(policy=policy.default).parsebytes(raw)
    if not (m["From"] or m["Subject"] or m["Date"]):
        raise ValueError
    gaps = set(["msg_subset"] if fmt == "msg" else [])
    hits = {}
    indicators = []
    attachments = []
    qr = []

    def hit(rule, source, evidence):
        item = hits.setdefault(
            rule,
            {
                "rule_id": rule,
                "points": WEIGHTS[rule],
                "source": source,
                "evidence": [],
            },
        )
        if len(item["evidence"]) < 30:
            item["evidence"].append(evidence)
        else:
            gaps.add("limit")

    def observe(d, source):
        if not d:
            return ""
        try:
            display = d.encode("ascii").decode("idna").split(".")[0]
        except UnicodeError:
            display = d.split(".")[0]
        scripts = {
            unicodedata.name(ch, "").split(" ")[0] for ch in display if ch.isalpha()
        }
        value = d.replace(".", "[.]").replace(":", "[:]")
        if len(indicators) < 200:
            indicators.append(
                {
                    "source": source,
                    "value": value,
                    "scripts": ", ".join(sorted(scripts)) if len(scripts) > 1 else "",
                }
            )
        else:
            gaps.add("limit")
        for brand in os.getenv("BRANDS", "").lower().split(","):
            if (
                brand
                and d != brand
                and SequenceMatcher(None, d.split(".")[0], brand.split(".")[0]).ratio()
                >= 0.8
            ):
                hit("LOOKALIKE", source, value + " / " + brand.replace(".", "[.]"))
        return value

    def inspect_headers(message, origin):
        def addresses(k):
            return [
                observe(domain(a.domain), origin or k)
                for header in message.get_all(k, [])
                for a in header.addresses
                if a.username and a.domain
            ]

        senders = addresses("From")
        sender_domains = {s.replace("[.]", ".") for s in senders if s}
        for header in message.get_all("From", []):
            for addr in header.addresses:
                actual = domain(addr.domain)
                for name in re.findall(r"@([\w.-]+)", addr.display_name or ""):
                    display = domain(name)
                    if actual and display and display != actual:
                        hit(
                            "DISPLAY_DOMAIN",
                            origin or "From",
                            observe(display, "display-name")
                            + " → "
                            + actual.replace(".", "[.]"),
                        )
        pressure(str(message.get("Subject", ""))[:500], origin or "Subject", hit)

        for reply in addresses("Reply-To"):
            for sender in senders:
                if reply and sender and sender != reply:
                    hit("REPLY_DOMAIN", origin or "Reply-To", sender + " → " + reply)
        for row in message.get_all("Received", [])[:20]:
            for h in re.findall(r"(?:from|by)\s+([\w.-]+)", str(row), re.IGNORECASE):
                observe(domain(h), "Received")
        return sender_domains

    auth = re.findall(
        r"\b(?:spf|dkim|dmarc)=(?:pass|fail|softfail|neutral|none|temperror|permerror)\b",
        " ".join(map(str, m.get_all("Authentication-Results", []))).lower(),
    )[:40]
    parts = []
    total = 0

    def collect(part, context, depth=0):
        if depth > 8 or len(parts) >= 50:
            raise ValueError
        parts.append((part, context))
        if part.is_multipart():
            nested = part.get_content_type() in ("message/rfc822", "message/global")
            for child in part.iter_parts():
                if nested:
                    gaps.add("forwarded")
                collect(child, child if nested else context, depth + 1)

    collect(m, m)
    domains = {m: inspect_headers(m, "")}
    labels = {}

    def scan_url(value, source, context):
        return inspect_target(value, source, domains[context], domain, observe, hit)

    def scan_text(t, html, source, context):
        markup = False
        if len(t) > 300000:
            gaps.add("limit")
            t = t[:300000]
        if html:
            soup = BeautifulSoup(t, "html.parser")
            markup = soup.find(True) is not None
            base = soup.find("base", href=True)
            for img in soup.select('img[src^="cid:"][alt]'):
                labels[context, img["src"][4:]] = img["alt"]
            for field in soup.find_all("input"):
                if field.get("type", "").strip().lower() == "password":
                    hit("PASSWORD_FIELD", source, "input[type=password]")
            for link in soup.select("a[href],area[href]"):
                raw_href = link["href"].strip()
                href = resolve_target(raw_href, base["href"] if base else "")
                dest = scan_url(href, source, context)
                if (
                    not dest
                    and raw_href
                    and not raw_href.lower().startswith(
                        ("#", "mailto:", "tel:", "cid:")
                    )
                ):
                    gaps.add("link")
                label = link.get_text(strip=True) or link.get("alt", "")
                if not label and (image := link.find("img", alt=True)):
                    label = image["alt"].strip()
                if re.fullmatch(
                    r"(?:https?://)?[\w.-]+\.[\w-]+(?:/\S*)?", label, re.IGNORECASE
                ):
                    shown = observe(web(label), "label")
                    if shown and dest and shown != dest:
                        hit("LABEL_TARGET", source, shown + " → " + dest)
            t = soup.get_text(" ", strip=True)
        for url in re.findall(r"https?://[^\s<>]+", t, re.IGNORECASE):
            scan_url(url.rstrip(".,;:!?)"), "text", context)
        pressure(t, source, hit)
        return markup, has_visible_text(soup) if html else readable(t)

    images = []
    has_body = False
    for p, context in parts:
        if context not in domains:
            domains[context] = inspect_headers(context, "Attached email")
        if p.defects:
            gaps.add("mime")
        if p.is_multipart():
            continue
        data = p.get_payload(decode=True) or b""
        total += len(data)
        if total > 20971520:
            raise ValueError
        mime = p.get_content_type()
        filename = p.get_filename() or ""
        is_file = bool(filename) or p.get_content_disposition() == "attachment"
        is_html = mime == "text/html" or filename.lower().endswith(
            (".html", ".htm", ".shtml", ".xhtml")
        )
        markup = False
        if mime == "text/plain" or is_html:
            try:
                t = data.decode(p.get_content_charset() or "utf-8-sig")
            except (UnicodeError, LookupError):
                gaps.add("encoding")
                t = data.decode(errors="replace")
            markup, has_text = scan_text(
                t,
                is_html,
                "Attached email"
                if context is not m
                else "HTML attachment"
                if is_html and is_file
                else "HTML"
                if is_html
                else "text/plain",
                context,
            )
            if context is m and not is_file and has_text:
                has_body = True
        if is_file or mime not in ("text/plain", "text/html"):
            attachment_signals(filename, hit)
            kind = next(
                (
                    v
                    for k, v in [
                        (b"%PDF-", "pdf"),
                        (b"PK\x03\x04", "zip"),
                        (b"\xff\xd8\xff", "jpeg"),
                        (b"GIF8", "gif"),
                        (b"\x89PNG\r\n\x1a\n", "png"),
                    ]
                    if data.startswith(k)
                ),
                "unknown",
            )
            if kind == "unknown" and markup:
                kind = "html"
            if kind in ("pdf", "zip") or (kind == "unknown" and mime != "text/plain"):
                gaps.add("attachment")
            item = {
                "declared": safe(mime.replace("/", " ")),
                "observed": kind,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            attachments.append(item)
            if mime == "image/png" and kind not in ("unknown", "png", "html"):
                hit("TYPE_CONFLICT", "MIME", "PNG → " + kind)
            if kind in ("png", "jpeg", "gif"):
                images.append(
                    (data, item, context, str(p.get("Content-ID", "")).strip("<>"))
                )
            elif mime.startswith("image/"):
                gaps.add("image")
        if p.defects:
            gaps.add("mime")
    for data, item, context, cid in images:
        try:
            with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "GIF"]) as im:
                if im.width * im.height > 12000000:
                    raise ValueError
                item["pixels"] = list(im.size)
                for code in zxingcpp.read_barcodes(
                    im.convert("RGB"), formats=zxingcpp.BarcodeFormat.QRCode
                ):
                    target = (
                        scan_url(code.text, "QR", context)
                        if re.match("https?://", code.text, re.IGNORECASE)
                        else ""
                    )
                    qr.append(target or "opaque")
                    label = labels.get((context, cid), "") if cid else ""
                    shown = (
                        web(label).replace(".", "[.]")
                        if re.fullmatch(r"(?:https?://)?[\w.-]+", label)
                        else ""
                    )
                    if target and shown and target != shown:
                        hit("QR_DOMAIN", "QR", shown + " → " + target)
        except (OSError, ValueError, RuntimeError, Image.DecompressionBombError):
            gaps.add("image")
    if not has_body:
        gaps.add("no_body")
    score, risk = verdict(hits, gaps)
    preview = {}
    if include_preview:
        try:
            preview["preview"] = reading_copy(m)
        except (ValueError, TypeError, LookupError, AttributeError, RecursionError):
            # A malformed optional reading copy must not replace the verdict.
            pass
    return {
        **preview,
        "ruleset": VERSION,
        "engine": ENGINE,
        "subject": safe(m["Subject"] or ""),
        "score": score,
        "level": risk,
        "findings": list(hits.values()),
        "coverage": sorted(gaps),
        "authentication": auth,
        "spf_verified": False,
        "attachments": attachments,
        "indicators": indicators,
        "qr": qr,
        "optional": "skipped",
    }
