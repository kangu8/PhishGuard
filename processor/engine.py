import base64
import binascii
import hashlib
import io
import os
import re
import unicodedata
from difflib import SequenceMatcher
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from ipaddress import ip_address
from itertools import islice
from urllib.parse import urlsplit

import olefile
import tldextract
import zxingcpp
from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image

from processor.context import (
    ACCESS,
    INVISIBLE,
    WEB_TEXT,
    account_link,
    authentication_claims,
    inspect_requests,
    normalized,
    plain_link_context,
)
from processor.identity import claimed_brand, inspect_brand
from processor.ocr import Reader
from processor.preview import (
    has_visible_text,
    hidden,
    looks_like_html,
    readable,
    reading_copy,
)
from processor.signals import (
    attachment_signals,
    inspect_target,
    pressure,
    resolve_target,
    wrapped_links,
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
    if re.search(
        r"\b(?:otp|pin|2fa|mfa|passcode|codigo|code|one[- ]time)\b", normalized(s)
    ):
        s = re.sub(r"(?<!\d)\d(?:[ \t-]?\d){3,9}(?!\d)", "[…]", INVISIBLE.sub("", s))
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


def parse_eml(raw):
    return BytesParser(policy=policy.default).parsebytes(
        raw.removeprefix(b"\xef\xbb\xbf")
    )


def before_link(link):
    """Keep local text near a button. Stop at other links and hidden containers."""
    fragments = []
    for node in islice(link.previous_elements, 16):
        if isinstance(node, Tag) and (
            node.name in ("a", "hr", "footer") or hidden(node)
        ):
            break
        if type(node) is NavigableString:
            if any(
                parent.name == "a" or hidden(parent)
                for parent in islice(node.parents, 10)
            ):
                break
            fragments.append(str(node)[-240:])
            if sum(map(len, fragments)) >= 240:
                break
    return " ".join(reversed(fragments))[-240:]


def analyze(raw, fmt, *, include_preview=False):
    if not raw or len(raw) > 10485760:
        raise ValueError
    if fmt in ("pdf", "url", "image"):
        m = EmailMessage()
        m["Subject"] = fmt.upper()
        if fmt == "image":
            if len(raw) > 5242880:
                raise ValueError
            kind = (
                "png"
                if raw.startswith(b"\x89PNG\r\n\x1a\n")
                else "jpeg"
                if raw.startswith(b"\xff\xd8\xff")
                else "webp"
                if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
                else ""
            )
            if not kind:
                raise ValueError
            m.set_content(raw, maintype="image", subtype=kind)
        if fmt == "pdf":
            if not raw.startswith(b"%PDF-"):
                raise ValueError
            m.set_content(raw, maintype="application", subtype="pdf")
    elif fmt in ("eml", "msg"):
        m = msg(raw) if fmt == "msg" else parse_eml(raw)
    else:
        raise ValueError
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
        if (
            source not in ("Received", "label", "display-name")
            and len(scripts & {"LATIN", "CYRILLIC", "GREEK"}) >= 2
        ):
            hit(
                "MIXED_SCRIPT",
                source,
                value
                + " / "
                + ", ".join(sorted(scripts & {"LATIN", "CYRILLIC", "GREEK"})),
            )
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
                claimed_brand(addr.display_name, actual, origin or "From", hit)
                inspect_brand(addr.domain or "", actual, origin or "From", hit)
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
        subject = str(message.get("Subject", ""))[:500]
        subjects[message] = normalized(subject)
        pressure(subject, origin or "Subject", hit)
        inspect_requests(subject, origin or "Subject", hit)

        for reply in addresses("Reply-To"):
            for sender in senders:
                if reply and sender and sender != reply:
                    hit("REPLY_DOMAIN", origin or "Reply-To", sender + " → " + reply)
        for row in message.get_all("Received", [])[:20]:
            for h in re.findall(r"(?:from|by)\s+([\w.-]+)", str(row), re.IGNORECASE):
                observe(domain(h), "Received")
        return sender_domains

    auth = authentication_claims(m)
    parts = []
    total = 0
    subjects = {}
    nested_bytes = 0

    def collect(part, context, depth=0):
        nonlocal nested_bytes
        if depth > 8 or len(parts) >= 50:
            raise ValueError
        parts.append((part, context))
        kind = part.get_content_type()
        nested = kind in ("message/rfc822", "message/global")
        raw_inner = None
        if (
            nested
            and str(part.get("Content-Transfer-Encoding", "")).lower().strip()
            == "base64"
        ):
            # email.parser exposes the encoded block as a headerless child.
            gaps.add("forwarded")
            try:
                children = list(part.iter_parts())
                if len(children) != 1 or children[0].keys():
                    raise ValueError
                block = children[0].get_payload(decode=True) or b""
                raw_inner = base64.b64decode(b"".join(block.split()), validate=True)
            except (ValueError, binascii.Error):
                gaps.add("mime")
                return
        elif not part.is_multipart() and (
            part.get_filename() or ""
        ).casefold().endswith(".eml"):
            raw_inner = part.get_payload(decode=True) or b""
        if raw_inner is not None:
            nested_bytes += len(raw_inner)
            if nested_bytes > 20971520 or depth >= 8:
                raise ValueError
            child = parse_eml(raw_inner)
            if child["From"] or child["Subject"] or child["Date"]:
                gaps.add("forwarded")
                collect(child, child, depth + 1)
            else:
                gaps.add("mime")
            return
        if part.is_multipart():
            for child in part.iter_parts():
                if nested:
                    gaps.add("forwarded")
                collect(child, child if nested else context, depth + 1)

    collect(m, m)
    domains = {m: inspect_headers(m, "")}
    labels = {}

    link_count = 0

    def scan_url(value, source, context):
        nonlocal link_count
        if link_count >= 500 or len(value) > 8192:
            gaps.add("limit")
            return ""
        link_count += 1
        netloc = (
            value.split("://", 1)[-1]
            .split("/", 1)[0]
            .split("?", 1)[0]
            .split("#", 1)[0]
            .rsplit("@", 1)[-1]
        )
        if INVISIBLE.search(netloc):
            value = INVISIBLE.sub("", value)
            if name := web(value):
                hit(
                    "INVISIBLE_HOST",
                    source,
                    name.replace(".", "[.]").replace(":", "[:]"),
                )
        dest = inspect_target(value, source, domains[context], domain, observe, hit)
        for embedded in wrapped_links(value):
            dest = inspect_target(
                embedded, "Embedded URL", domains[context], domain, observe, hit
            )
        return dest

    def scan_text(t, html, source, context):
        markup = False
        if len(t) > 300000:
            gaps.add("limit")
            t = t[:300000]

        def action(label, nearby, dest):
            account_link(
                label, nearby, subjects[context], dest, domains[context], source, hit
            )

        if html:
            soup = BeautifulSoup(t, "html.parser")
            markup = soup.find(True) is not None
            base = soup.find("base", href=True)
            base_url = base["href"] if base else ""
            for img in soup.select('img[src^="cid:"][alt]'):
                labels[context, img["src"][4:]] = img["alt"]
            for field in soup.find_all("input"):
                if field.get("type", "").strip().lower() == "password":
                    hit("PASSWORD_FIELD", source, "input[type=password]")
            for form in soup.find_all("form", action=True, limit=50):
                dest = scan_url(
                    resolve_target(form["action"], base_url), source, context
                )
                if (
                    not dest
                    or not domains[context]
                    or dest.replace("[.]", ".") in domains[context]
                ):
                    continue
                for field in form.find_all("input", limit=100):
                    if field.get("type", "").lower() in ("hidden", "submit"):
                        continue
                    attrs = " ".join(
                        str(field.get(k, ""))[:80]
                        for k in ("type", "name", "autocomplete", "id")
                    )
                    if re.search(
                        r"\b(?:password|passwd|passcode|otp|pin|one-time-code|cc-number|cc-csc|cardnumber|cvv)\b",
                        attrs,
                        re.IGNORECASE,
                    ):
                        hit("EXTERNAL_FORM", source, "form[action] → " + dest)
                        break
            for meta in soup.find_all(
                "meta", attrs={"http-equiv": True, "content": True}, limit=50
            ):
                if meta["http-equiv"].strip().lower() != "refresh":
                    continue
                target = re.fullmatch(
                    r"\s*\d+(?:\.\d+)?\s*;\s*(?:url\s*=\s*)?(.+)",
                    meta["content"][:8192],
                    re.IGNORECASE,
                )
                if target:
                    dest = scan_url(
                        resolve_target(target[1].strip(" '\""), base_url),
                        source,
                        context,
                    )
                    if dest:
                        hit("AUTO_REDIRECT", source, "meta[refresh] → " + dest)
                    else:
                        gaps.add("link")
            for link in soup.select("a[href],area[href]"):
                if link_count >= 500:
                    gaps.add("limit")
                    break
                raw_href = link["href"].strip()
                href = resolve_target(raw_href, base_url)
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
                visible = (
                    link.get_text(" ", strip=True)
                    or label
                    or link.get("aria-label", "")
                )
                if (
                    dest
                    and domains[context]
                    and dest.replace("[.]", ".") not in domains[context]
                    and ACCESS.search(normalized(visible[:360]))
                    and (
                        hidden(link)
                        or any(hidden(node) for node in islice(link.parents, 16))
                    )
                ):
                    hit("HIDDEN_LOGIN", source, dest)
                action(visible, before_link(link) if dest else "", dest)
                if re.fullmatch(
                    r"(?:https?://)?[\w.-]+\.[\w-]+(?::\d+)?(?:[/?#]\S*)?",
                    label,
                    re.IGNORECASE,
                ):
                    shown = observe(web(label), "label")
                    if shown and dest and shown != dest:
                        hit("LABEL_TARGET", source, shown + " → " + dest)
                        if (
                            re.match("https?://", label, re.IGNORECASE)
                            and len(domains[context]) == 1
                            and not (
                                {shown.replace("[.]", "."), dest.replace("[.]", ".")}
                                & domains[context]
                            )
                        ):
                            hit(
                                "THIRD_DOMAIN",
                                source,
                                min(domains[context]).replace(".", "[.]")
                                + " → "
                                + shown
                                + " → "
                                + dest,
                            )
            t = soup.get_text(" ", strip=True)
        previous_end = 0
        for match in WEB_TEXT.finditer(t):
            if link_count >= 500:
                gaps.add("limit")
                break
            dest = scan_url(match[0].rstrip(".,;:!?)"), "text", context)
            if not html:
                before = t[max(previous_end, match.start() - 240) : match.start()]
                action("", plain_link_context(before), dest)
                previous_end = match.end()
        pressure(t, source, hit)
        inspect_requests(t, source, hit)
        return markup, has_visible_text(soup) if html else readable(t)

    def scan_ocr(value, source):
        inspect_requests(value, source, hit)
        pressure(value, source, hit)
        for link in islice(WEB_TEXT.finditer(value), 100):
            scan_url(link[0].rstrip(".,;:!?)"), source, m)

    ocr = Reader(gaps, scan_ocr)
    title = (
        "PDF · " + hashlib.sha256(raw).hexdigest()[:12]
        if fmt == "pdf"
        else safe(m["Subject"] or "")
    )
    if fmt == "image":
        title = "IMG · " + hashlib.sha256(raw).hexdigest()[:12]
        gaps.add("image_partial")
    if fmt == "url":
        value = raw.decode().strip()
        if not re.fullmatch(r"https?://[^\s<>]+", value, re.IGNORECASE):
            raise ValueError
        dest = scan_url(value, "URL", m)
        if not dest:
            raise ValueError
        title = dest[:90]
        gaps.add("url_only")
        parts.clear()
    images = []
    documents = 0
    has_body = fmt in ("pdf", "url", "image")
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
            if not is_html and looks_like_html(t):
                is_html = True
                gaps.add("mime")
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
            if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
                kind = "webp"
            if kind == "unknown" and markup:
                kind = "html"
            if kind == "pdf":
                from processor.documents import PDF_ERRORS, inspect_pdf

                documents += 1
                readable_pdf = False
                if documents > 3:
                    gaps.add("limit")
                else:
                    try:
                        readable_pdf = inspect_pdf(
                            data,
                            gaps,
                            lambda value, src, ctx=context: scan_url(value, src, ctx),
                            qr,
                            lambda content: inspect_requests(content, "PDF text", hit),
                            ocr,
                        )
                    except PDF_ERRORS:
                        # A damaged attachment must not discard evidence in the outer email.
                        gaps.add("pdf_error")
                if not readable_pdf:
                    gaps.add("unreadable_pdf")
            elif kind == "zip" or (kind == "unknown" and mime != "text/plain"):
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
            if kind in ("png", "jpeg", "gif", "webp"):
                images.append(
                    (data, item, context, str(p.get("Content-ID", "")).strip("<>"))
                )
            elif mime.startswith("image/"):
                gaps.add("image")
        if p.defects:
            gaps.add("mime")
    image_read = False
    for data, item, context, cid in images:
        try:
            with Image.open(
                io.BytesIO(data), formats=["PNG", "JPEG", "GIF", "WEBP"]
            ) as im:
                if im.width * im.height > 12000000:
                    raise ValueError
                item["pixels"] = list(im.size)
                if fmt == "image":
                    image_read = ocr(im, "OCR")
                for code in islice(
                    zxingcpp.read_barcodes(
                        im.convert("RGB"), formats=zxingcpp.BarcodeFormat.QRCode
                    ),
                    10,
                ):
                    target = (
                        scan_url(code.text, "QR", context)
                        if re.match("https?://", code.text, re.IGNORECASE)
                        else ""
                    )
                    qr.append(target or "opaque")
                    if target:
                        image_read = True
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
    if fmt == "image" and not image_read:
        gaps.add("unreadable_image")
    if not has_body:
        gaps.add("no_body")
    score, risk = verdict(hits, gaps)
    preview = {}
    if include_preview and fmt in ("eml", "msg"):
        try:
            preview["preview"] = reading_copy(m)
        except (ValueError, TypeError, LookupError, AttributeError, RecursionError):
            # A malformed optional reading copy must not replace the verdict.
            pass
    return {
        **preview,
        "ruleset": VERSION,
        "engine": ENGINE,
        "subject": title,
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
