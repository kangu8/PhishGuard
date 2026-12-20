"""Shared scoring contract for the offline worker and API validator."""

ENGINE = "0.5.0"
VERSION = "v5"
WEIGHTS = {
    "INVISIBLE_HOST": 20,
    "HIDDEN_LOGIN": 25,
    "THIRD_DOMAIN": 15,
    "REPLY_DOMAIN": 15,
    "LABEL_TARGET": 35,
    "TYPE_CONFLICT": 20,
    "LOOKALIKE": 20,
    "PRESSURE": 10,
    "QR_DOMAIN": 15,
    "PASSWORD_FIELD": 55,
    "ACTIVE_ATTACHMENT": 30,
    "DOUBLE_EXTENSION": 25,
    "DISPLAY_DOMAIN": 25,
    "USERINFO_LINK": 30,
    "IP_LINK": 15,
    "SENDER_SUBDOMAIN": 35,
    "SECRET_REPLY": 60,
    "PAYMENT_CHANGE": 50,
    "EXTERNAL_ACCOUNT": 30,
    "ACCOUNT_THREAT": 25,
    "SENDER_LOOKALIKE": 25,
    "MIXED_SCRIPT": 25,
    "EXTERNAL_FORM": 45,
    "AUTO_REDIRECT": 25,
    "BRAND_SENDER": 25,
    "BRAND_DOMAIN": 35,
    "GIFT_CODE": 60,
    "PRIVATE_TRANSFER": 55,
    "INSECURE_ACCESS": 25,
    "CARD_REPLY": 60,
}


def level(n):
    return ["low", "medium", "high", "critical"][sum(n >= x for x in (25, 50, 80))]


def verdict(rules, coverage):
    """Keep observable signals, but never infer low risk from missing content."""
    if not rules and (
        "no_body" in coverage
        or "unreadable_pdf" in coverage
        or "unreadable_image" in coverage
    ):
        return None, "unassessed"
    score = min(100, sum(WEIGHTS[r] for r in rules))
    return score, level(score)
