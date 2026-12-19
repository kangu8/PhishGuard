"""Small offline reference list. Membership is never proof of authenticity."""

import re
from urllib.parse import urlsplit

from processor.context import normalized, similar_domain

BRANDS = {
    "microsoft": (
        "microsoft.com",
        "microsoftonline.com",
        "live.com",
        "outlook.com",
        "office.com",
        "microsoft365.com",
    ),
    "paypal": ("paypal.com", "paypal.es", "paypal.co.uk", "paypalobjects.com"),
    "google": (
        "google.com",
        "google.es",
        "google.co.uk",
        "googlemail.com",
        "googleapis.com",
    ),
    "apple": ("apple.com", "icloud.com", "appleid.com"),
    "amazon": (
        "amazon.com",
        "amazon.es",
        "amazon.co.uk",
        "amazon.de",
        "amazon.fr",
        "amazon.it",
        "amazonaws.com",
    ),
    "netflix": ("netflix.com", "netflix.net"),
    "dropbox": ("dropbox.com", "dropboxmail.com"),
}


def claimed_brand(display, sender, source, hit):
    if not sender:
        return
    name = normalized(display or "")[:100]
    for brand, allowed in BRANDS.items():
        if sender not in allowed and re.fullmatch(
            brand
            + r"(?: (?:support|team|security|soporte|seguridad|payments|billing|365)){0,2}",
            name,
        ):
            hit(
                "BRAND_SENDER",
                source,
                allowed[0].replace(".", "[.]") + " → " + sender.replace(".", "[.]"),
            )


def inspect_brand(host, registered, source, hit):
    if not registered or ":" in registered:
        return
    label = registered.partition(".")[0]
    for brand, allowed in BRANDS.items():
        if registered in allowed:
            continue
        if (
            brand == label
            or brand in re.split(r"[-.]", host)
            or similar_domain(brand + ".test", label + ".test")
        ):
            hit(
                "BRAND_DOMAIN",
                source,
                allowed[0].replace(".", "[.]") + " → " + registered.replace(".", "[.]"),
            )
            break


def access_transport(url, target, source, hit):
    parsed = urlsplit(url.strip().replace("\\", "/"))
    if parsed.scheme == "http" and re.search(
        r"(?i)(?:^|/)(?:sign-in|signin|login|password|acceso|sesion)(?:/|$)",
        parsed.path,
    ):
        hit("INSECURE_ACCESS", source, "HTTP → " + target)
