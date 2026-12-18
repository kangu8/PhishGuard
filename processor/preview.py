"""Build a bounded reading copy. Only text and predefined formatting roles leave the worker."""

import re
from email.utils import parsedate_to_datetime
from itertools import islice

from bs4 import BeautifulSoup, NavigableString, Tag

from processor.signals import parse_target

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


def neutral(text):
    def hostname(match):
        value = match[0]
        if value.lower().startswith("www."):
            value = "https://" + value
        host, _ = parse_target(value)
        return host.replace(".", "[.]").replace(":", "[:]") if host else "[…]"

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


def rich_text(text):
    parts = []
    size = 0
    truncated = False

    def add(kind, content):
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
        parts.append({"kind": kind, "text": value})

    def walk(node, kind="text", depth=0):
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
            add(kind, value)
            return
        if not isinstance(node, Tag):
            return
        tag = node.name
        if (
            tag in SKIP
            or node.has_attr("hidden")
            or HIDDEN.search(node.get("style", ""))
        ):
            return
        if tag == "img":
            add("image", compact(node.get("alt"), 100))
            return
        if tag in BLOCKS or tag == "br":
            add("break", "")
        if tag == "li":
            add("text", "• ")
        child_kind = STYLES.get(tag, kind) if kind != "link" else kind
        for child in node.children:
            if truncated:
                break
            walk(child, child_kind, depth + 1)
        if tag in BLOCKS:
            add("break", "")
        elif tag in ("td", "th"):
            add("text", "  ")

    soup = BeautifulSoup(text, "html.parser")
    walk(soup.body or soup)
    if parts and parts[-1]["kind"] == "break":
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
        if subtype == "plain":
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
