"""Build a bounded reading copy. Only text and predefined formatting roles leave the worker."""

import re
from email.utils import parsedate_to_datetime
from itertools import islice

from bs4 import BeautifulSoup, NavigableString, Tag

from processor.signals import parse_target, resolve_target, wrapped_links

MAX_BODY = 16000
MAX_PARTS = 400
MAX_INPUT = 120000
INVISIBLE = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]"
)
URL = re.compile(r"(?i)(?:\b(?:[a-z][a-z0-9+.-]{0,20}:)?//|\bwww\.)[^\s<>]+")
HIDDEN = re.compile(r"(?:display\s*:\s*none|visibility\s*:\s*hidden)", re.IGNORECASE)
SKIP = {
    "head",
    "title",
    "script",
    "style",
    "iframe",
    "frame",
    "object",
    "embed",
    "svg",
    "math",
    "template",
    "noscript",
    "input",
    "textarea",
    "select",
    "video",
    "audio",
    "canvas",
}
BLOCKS = {
    "p",
    "div",
    "article",
    "section",
    "li",
    "tr",
    "blockquote",
    "pre",
    "header",
    "footer",
    "address",
    "hr",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
}
STYLES = {
    "a": "link",
    "b": "bold",
    "strong": "bold",
    "em": "italic",
    "i": "italic",
    "blockquote": "quote",
    "th": "bold",
    "pre": "pre",
    "code": "pre",
    **{f"h{i}": "heading" for i in range(1, 7)},
}


def defang(host):
    return host.replace(".", "[.]").replace(":", "[:]")


def neutral(text):
    def hostname(match):
        value = match[0]
        if value.lower().startswith("www."):
            value = "https://" + value
        host, _ = parse_target(value)
        return defang(host) if host else "[…]"

    value = URL.sub(hostname, INVISIBLE.sub("", text))
    return re.sub(r"(?<=\w)\.(?=[^\W\d_])", "[.]", value)


def compact(text, limit=240):
    return neutral(" ".join(str(text or "")[: limit * 2].split()))[:limit]


def decode(part):
    data = part.get_payload(decode=True) or b""
    try:
        return data[:MAX_INPUT].decode(
            part.get_content_charset() or "utf-8-sig", "replace"
        ), len(data) > MAX_INPUT
    except (UnicodeError, LookupError):
        return data[:MAX_INPUT].decode("utf-8", "replace"), len(data) > MAX_INPUT


def hidden(node):
    return (
        node.name in SKIP
        or node.has_attr("hidden")
        or HIDDEN.search(node.get("style", ""))
    )


def readable(text):
    text = INVISIBLE.sub("", text).replace("\ufffd", "").strip()
    return bool(text) and not (
        text.startswith("-----BEGIN PGP MESSAGE-----")
        and text.endswith("-----END PGP MESSAGE-----")
    )


def has_visible_text(soup):
    # Skip whole hidden subtrees without modifying the tree used for analysis.
    stack = [soup.body or soup]
    while stack:
        node = stack.pop()
        if type(node) is NavigableString and readable(str(node)):
            return True
        if isinstance(node, Tag) and not hidden(node):
            stack.extend(reversed(node.contents))
    return False


def looks_like_html(text):
    return bool(
        re.match(
            r"^\s*(?:<!doctype\s+html\b|<html\b|<body\b)", text[:500], re.IGNORECASE
        )
    )


def rich_text(text):
    soup = BeautifulSoup(text, "html.parser")
    base = soup.find("base", href=True)
    base_url = base["href"] if base else ""
    parts = []
    size = 0
    truncated = False

    def add(kind, content, target="", embedded=""):
        nonlocal size, truncated
        if not content and kind not in ("image", "break"):
            return
        if kind == "break" and (not parts or parts[-1]["kind"] == "break"):
            return
        if len(parts) >= MAX_PARTS or size >= MAX_BODY:
            truncated = True
            return
        value = content[: MAX_BODY - size]
        truncated |= len(value) < len(content)
        size += len(value)
        item = {"kind": kind, "text": value}
        if target:
            item["target"] = target
        if embedded:
            item["embedded"] = embedded
        parts.append(item)

    def walk(node, kind="text", depth=0, target="", embedded=""):
        nonlocal truncated
        if depth > 40:
            truncated = True
            return
        if type(node) is NavigableString:
            value = neutral(str(node))
            if kind != "pre":
                value = re.sub(r"\s+", " ", value)
                if value == " " and (not parts or parts[-1]["kind"] == "break"):
                    return
            add(kind, value, target, embedded)
            return
        if not isinstance(node, Tag):
            return
        tag = node.name
        if hidden(node):
            return
        if tag == "img":
            add("image", compact(node.get("alt"), 100), target, embedded)
            return
        if tag in BLOCKS or tag == "br":
            add("break", "")
        if tag == "li":
            add("text", "• ")
        child_kind = STYLES.get(tag, kind) if kind != "link" else kind
        start = len(parts)
        if tag == "a":
            href = resolve_target(node.get("href", ""), base_url)
            host, _ = parse_target(href)
            target = defang(host)
            embedded = ""
            for url in wrapped_links(href):
                embedded = defang(parse_target(url)[0])
        for child in node.children:
            if truncated:
                break
            walk(child, child_kind, depth + 1, target, embedded)
        if (
            tag == "a"
            and len(parts) > start + 1
            and all(
                item["kind"] == "link"
                and item.get("target", "") == target
                and item.get("embedded", "") == embedded
                for item in parts[start:]
            )
        ):
            parts[start]["text"] = "".join(item["text"] for item in parts[start:])
            del parts[start + 1 :]
        if tag in BLOCKS:
            add("break", "")
        elif tag in ("td", "th"):
            add("text", "  ")

    walk(soup.body or soup)
    while parts and (
        parts[-1]["kind"] == "break"
        or (parts[-1]["kind"] == "text" and not parts[-1]["text"].strip())
    ):
        parts.pop()
    return parts, truncated


def reading_copy(message):
    def addresses(name):
        return ", ".join(compact(h, 300) for h in message.get_all(name, [])[:3])[:500]

    sender = next(
        (a for header in message.get_all("From", []) for a in header.addresses), None
    )
    try:
        sent = parsedate_to_datetime(str(message.get("Date", ""))).isoformat()
    except (ValueError, TypeError, OverflowError):
        sent = ""

    files = []
    for part in islice(message.iter_attachments(), 50):
        if part.get_content_disposition() == "inline" and not part.get_filename():
            continue
        name = part.get_filename()
        if name:
            name = re.split(r"[/\\]", name)[-1]
        files.append(INVISIBLE.sub("", name or part.get_content_type())[:150])

    parts = []
    plain = ""
    truncated = False
    for subtype in ("plain", "html"):
        body = message.get_body(preferencelist=(subtype,))
        if body is None or body.get_filename():
            continue
        content, cut = decode(body)
        truncated |= cut
        if subtype == "plain" and not looks_like_html(content):
            if not readable(content):
                continue
            content = neutral(content).strip()
            truncated |= len(content) > MAX_BODY
            plain = content[:MAX_BODY]
        else:
            parts, cut = rich_text(content)
            truncated |= cut

    return {
        "subject": compact(message.get("Subject"), 300),
        "sender": compact(sender.display_name) if sender else "",
        "address": compact(sender.addr_spec) if sender else "",
        "to": addresses("To"),
        "cc": addresses("Cc"),
        "reply": addresses("Reply-To"),
        "sent": sent,
        "parts": parts,
        "plain": plain,
        "files": files,
        "truncated": truncated,
    }
