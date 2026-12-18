"""Shared v2 scoring contract for the offline worker and its API validator."""

ENGINE = "0.2.1"
VERSION = "v2"
WEIGHTS = {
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
}


def level(n):
    return ["low", "medium", "high", "critical"][sum(n >= x for x in (25, 50, 80))]


def verdict(rules, coverage):
    """Keep observable signals, but never infer low risk from missing content."""
    if not rules and "no_body" in coverage:
        return None, "unassessed"
    score = min(100, sum(WEIGHTS[r] for r in rules))
    return score, level(score)
