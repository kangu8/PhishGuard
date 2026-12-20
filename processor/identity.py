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
    "santander": ("bancosantander.es", "santander.com", "santander.co.uk"),
    "bbva": ("bbva.es", "bbva.com", "bbva.mx"),
    "caixabank": ("caixabank.es", "caixabank.com"),
    "correos": ("correos.es", "correos.com"),
    "dhl": ("dhl.com", "dhl.de", "dhl.es"),
    "fedex": ("fedex.com",),
    "agencia tributaria": (
        "agenciatributaria.gob.es",
        "aeat.es",
        "agenciatributaria.es",
    ),
    "dgt": ("dgt.es",),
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


def skeleton(label):
    try:
        display = label.encode("ascii").decode("idna")
    except UnicodeError:
        display = label
    return normalized(display).translate(
        str.maketrans("01іаеорсху", "oli a e o p c x y".replace(" ", ""))
    )


def inspect_brand(host, registered, source, hit):
    if not registered or ":" in registered:
        return
    label = registered.partition(".")[0]
    # Avoid accidental fuzzy matches on very short brand names.
    for brand, allowed in BRANDS.items():
        brand = brand.replace(" ", "")
        if registered in allowed:
            continue
        if (
            brand == label
            or brand in re.split(r"[-.]", host)
            or similar_domain(brand + ".test", label + ".test")
            or (
                len(brand) >= 5
                and skeleton(label) == skeleton(brand)
                and label != brand
            )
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
