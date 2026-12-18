import hashlib
import io
import os
import re
import unicodedata
from difflib import SequenceMatcher
from email import policy
from email.parser import BytesParser
from urllib.parse import urlsplit

import olefile
import tldextract
import zxingcpp
from bs4 import BeautifulSoup
from PIL import Image

suffix = tldextract.TLDExtract(
    suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True
)
weights = {
    "REPLY_DOMAIN": 15,
    "LABEL_TARGET": 35,
    "TYPE_CONFLICT": 20,
    "LOOKALIKE": 20,
    "PRESSURE": 10,
    "QR_DOMAIN": 15,
}


def level(n):
    return ["low", "medium", "high", "critical"][sum(n >= x for x in (25, 50, 80))]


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
        return domain(u.hostname) if u.scheme in ("http", "https") else ""
    except ValueError:
        return ""


def safe(s):
    s = re.sub(r"\S*(?:@|://|\?|=)\S*", "[…]", str(s))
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


def analyze(raw, fmt):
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
                "points": weights[rule],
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
        value = d.replace(".", "[.]")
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

    def addresses(k):
        return [
            observe(domain(a.domain), k)
            for header in m.get_all(k, [])
            for a in header.addresses
            if a.username and a.domain
        ]

    senders = addresses("From")
    for reply in addresses("Reply-To"):
        for sender in senders:
            if reply and sender and sender != reply:
                hit("REPLY_DOMAIN", "Reply-To", sender + " → " + reply)
    auth = re.findall(
        r"\b(?:spf|dkim|dmarc)=(?:pass|fail|softfail|neutral|none|temperror|permerror)\b",
        " ".join(map(str, m.get_all("Authentication-Results", []))).lower(),
    )[:40]
    for row in m.get_all("Received", [])[:20]:
        for h in re.findall(r"(?:from|by)\s+([\w.-]+)", str(row), re.IGNORECASE):
            observe(domain(h), "Received")
    parts = list(m.walk())
    labels = {}
    total = 0

    def depth(p, n=0):
        if n > 8:
            raise ValueError
        if p.is_multipart():
            for child in p.iter_parts():
                depth(child, n + 1)

    depth(m)
    if len(parts) > 50:
        raise ValueError
    images = []
    for p in parts:
        if p.defects:
            gaps.add("mime")
        if p.is_multipart():
            continue
        data = p.get_payload(decode=True) or b""
        total += len(data)
        if total > 20971520:
            raise ValueError
        mime = p.get_content_type()
        if (
            mime in ("text/plain", "text/html")
            and not p.get_filename()
            and p.get_content_disposition() != "attachment"
        ):
            try:
                t = data.decode(p.get_content_charset() or "ascii")
            except (UnicodeError, LookupError):
                gaps.add("encoding")
                t = data.decode(errors="replace")
            if len(t) > 300000:
                gaps.add("limit")
                t = t[:300000]
            if mime == "text/html":
                soup = BeautifulSoup(t, "html.parser")
                for img in soup.select('img[src^="cid:"][alt]'):
                    labels[img["src"][4:]] = img["alt"]
                for link in soup.select("a[href]"):
                    dest = observe(web(link["href"]), "href")
                    label = link.get_text(strip=True)
                    if re.fullmatch(
                        r"(?:https?://)?[\w.-]+\.[\w-]+(?:/\S*)?", label, re.IGNORECASE
                    ):
                        shown = observe(web(label), "label")
                        if shown and dest and shown != dest:
                            hit("LABEL_TARGET", "HTML", shown + " → " + dest)
                t = soup.get_text(" ", strip=True)
            for url in re.findall(r"https?://[^\s<>]+", t, re.IGNORECASE):
                observe(web(url), "text")
            for sentence in re.split(r"[.!?\n]", t.lower()):
                a = re.search(
                    r"\b(urgent[e]?|immediately|ahora|inmediatamente)\b", sentence
                )
                b = re.search(
                    r"\b(verify|send|confirm|envía|verifica|confirma)\b.{0,50}\b(password|credentials|contraseña|credenciales)\b",
                    sentence,
                )
                if a and b:
                    hit("PRESSURE", mime, a[0] + " + " + b[1] + " … " + b[2])
        else:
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
            item = {
                "declared": safe(mime.replace("/", " ")),
                "observed": kind,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            attachments.append(item)
            if mime == "image/png" and kind not in ("unknown", "png"):
                hit("TYPE_CONFLICT", "MIME", "PNG → " + kind)
            if kind in ("png", "jpeg", "gif"):
                images.append((data, item, str(p.get("Content-ID", "")).strip("<>")))
            elif mime.startswith("image/"):
                gaps.add("image")
        if p.defects:
            gaps.add("mime")
    for data, item, cid in images:
        try:
            with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "GIF"]) as im:
                if im.width * im.height > 12000000:
                    raise ValueError
                item["pixels"] = list(im.size)
                for code in zxingcpp.read_barcodes(
                    im.convert("RGB"), formats=zxingcpp.BarcodeFormat.QRCode
                ):
                    target = (
                        observe(web(code.text), "QR")
                        if re.match("https?://", code.text, re.IGNORECASE)
                        else ""
                    )
                    qr.append(target or "opaque")
                    label = labels.get(cid, "")
                    shown = (
                        web(label).replace(".", "[.]")
                        if re.fullmatch(r"(?:https?://)?[\w.-]+", label)
                        else ""
                    )
                    if target and shown and target != shown:
                        hit("QR_DOMAIN", "QR", shown + " → " + target)
        except (OSError, ValueError, RuntimeError, Image.DecompressionBombError):
            gaps.add("image")
    score = min(100, sum(i["points"] for i in hits.values()))
    return {
        "subject": safe(m["Subject"] or ""),
        "score": score,
        "level": level(score),
        "findings": list(hits.values()),
        "coverage": sorted(gaps),
        "authentication": auth,
        "spf_verified": False,
        "attachments": attachments,
        "indicators": indicators,
        "qr": qr,
        "optional": "skipped",
    }
