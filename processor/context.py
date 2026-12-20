"""Local, rule-based context. Evidence contains categories and defanged domains only."""

import re
import unicodedata

INVISIBLE = re.compile(r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")
WARNING = re.compile(
    r"\b(?:never|do not|don['’]t|will not|won['’]t|not to|beware|avoid|no|nunca|jam[aá]s|"
    r"evita|desconfia|como|how to)\b"
)
SECRET = re.compile(
    r"\b(?:reply (?:to this (?:email|message) )?with|send(?: us| me)?|share|forward|respond[ae] (?:a este (?:correo|mensaje) )?con|"
    r"contesta con|envia(?:nos|me)?|envie(?:nos|me)?|comparte|comparta|facilita(?:nos|me)?|facilite(?:nos|me)?|remite|proporciona|manda(?:me|nos)?|reenvia(?:me|nos)?|provide|disclose|confirma por respuesta)"
    r"\s+(?:(?:your|tu|su|the|el|la|las|los|sus|tus|us|me|nos)\s+){0,3}"
    r"(?P<secret>password|credentials|pin|otp|passcode|(?:one[- ]time|verification|security|2fa|mfa|access) code|"
    r"contrasena|credenciales|clave de acceso|codigo (?:de (?:acceso|seguridad|verificacion|un solo uso)|sms|otp))\b"
)
PAYMENT = re.compile(
    r"\b(?:pagos?|transferencias?|facturas?|payment[s]?|wire|invoice[s]?|payroll|nomina)\b"
)
BANK = re.compile(
    r"\b(?:iban|cuenta (?:bancaria|de destino)|datos bancarios|bank (?:account|details)|banking details|routing number)\b"
)
CHANGE = re.compile(
    r"\b(?:nuev[oa]s?|cambi(?:a|e|o|ado)|actualiz(?:a|e|ados?)|new|updat(?:e|ed)|chang(?:e|ed)|replac(?:e|ed))\b"
)
INSTRUCTION = re.compile(
    r"\b(?:cambia|cambie|actualiza|actualice|utiliza|utilice|usa|use|realiza|realice|abona|paga|ingresa|transfiere|change|update|pay|send|transfer|replace|wire)\b"
)
ACCESS = re.compile(
    r"\b(?:sign[ -]?in|log[ -]?in|inic(?:ia|ie|iar) sesion|"
    r"(?:verify|confirm|validate|secure|restore|unlock|recover|update|reset|access|"
    r"verific(?:a|ar)|verifique|"
    r"confirm(?:a|ar|e)|valid(?:a|ar|e)|restablec(?:e|er)|recuper(?:a|ar)|desbloque(?:a|ar)|"
    r"acced(?:e|er)|actualiz(?:a|ar)|reactiv(?:a|ar))\b.{0,30}?\b"
    r"(?:account|identity|password|credentials|mailbox|cuenta|identidad|contrasena|credenciales|buzon))\b"
)
THREAT = re.compile(
    r"\b(account|password|mailbox|access|cuenta|contrasena|buzon|acceso)\b[^.!?;]{0,38}?\b"
    r"(suspend(?:ed|ida|ido|era)|locked|blocked|disable[ds]?|expir(?:es?|ed|ing|a|ada|ado)|"
    r"bloquead[ao]|bloqueara|restringid[ao]|caduc(?:a|ara|ad[ao])|desactivad[ao])\b"
)
FOOTER = re.compile(
    r"\b(?:unsubscribe|privacy|support|privacidad|cancelar suscripcion|darse de baja|ayuda)\b"
)
WEB_TEXT = re.compile(r"(?i)\bhttps?://[^\s<>]+")
PARAGRAPH_BREAK = re.compile(r"\r?\n[ \t]*\r?\n")
VOUCHERS = re.compile(r"\b(?:tarjetas? (?:de )?regalo|gift cards?|gift vouchers?)\b")
CARD_REQUEST = re.compile(
    r"\b(?:necesito|envia(?:me|nos)?|comparte|facilita|send|share|reply with|provide)\b.{0,30}\b(?:datos de (?:tu|su|la) tarjeta|numero de (?:tu|su|la) tarjeta|cvv|card (?:number|details|security code))\b"
)
CHANNEL = re.compile(
    r"\b(?:por (?:correo|email|e-mail)|respondiendo|en respuesta|by (?:email|e-mail)|in (?:your )?reply|reply with)\b"
)
BUY = re.compile(r"\b(?:buy|purchase|compra|compre|adquiere|adquiera)\b")
SEND_CODE = re.compile(
    r"\b(?:send|share|forward|envia(?:me|nos)?|comparte|manda(?:me)?)\b.{0,32}\b(?:codes?|pins?|codigos?)\b"
)
WIRE = re.compile(
    r"\b(?:wire (?:funds|money|the payment)|transfer (?:funds|money)|(?:haz|realiza|haga|realice|ordena) (?:una |la )?transferencia|transfiere (?:el |los )?(?:dinero|fondos))\b"
)
RUSH = re.compile(
    r"\b(?:urgente?|inmediatamente|ahora|ahora mismo|immediately|asap|right now)\b"
)
SECRECY = re.compile(
    r"\b(?:keep (?:this|it) (?:secret|confidential|private)|sin llamar|en secreto|sin avisar|confidencial|without calling|sin consultar)\b"
)


def normalized(text):
    text = unicodedata.normalize("NFKD", INVISIBLE.sub("", text).casefold())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


BENEFICIARY = re.compile(
    r"\b(?:beneficiario|destinatario del (?:pago|ingreso)|beneficiary|payee)\b"
)
REDIRECT = re.compile(
    r"\b(?:(?:usa|use|utiliza|paga|ingresa|transfiere)(?: en| a)? (?:la )?(?:nueva|otra) cuenta|(?:use|pay|send|wire)(?: to)? (?:a |the )?(?:different|new|another) (?:bank )?account)\b"
)
MODIFIED = re.compile(
    r"\b(?:cambi(?:amos|ado|a|o)|distinto|modificado|changed|different|new)\b"
)
ADVICE = re.compile(
    r"\b(?:not|sin cambios|formacion|simulacion|ejemplo de|training|example of|beware|avoid|do not)\b"
)


def inspect_requests(text, source, hit):
    # Split the text before matching. Never include a matched phrase or a value in evidence.
    text = WEB_TEXT.sub(" ", text)
    for block in PARAGRAPH_BREAK.split(text):
        sentences = re.split(r"[.!?;]+", normalized(block))
        for i, sentence in enumerate(sentences):
            if WARNING.search(sentence):
                continue
            if CARD_REQUEST.search(sentence) and CHANNEL.search(sentence):
                hit("CARD_REPLY", source, "card details")
            next_line = sentences[i + 1] if i + 1 < len(sentences) else ""
            nearby = sentence + (
                " " + next_line[:100] if not WARNING.search(next_line) else ""
            )
            if (
                VOUCHERS.search(sentence)
                and BUY.search(sentence)
                and SEND_CODE.search(nearby)
            ):
                hit("GIFT_CODE", source, "gift cards + codes")
            if (
                BENEFICIARY.search(sentence)
                and MODIFIED.search(sentence)
                and not ADVICE.search(nearby)
                and REDIRECT.search(nearby)
            ):
                hit("PAYMENT_CHANGE", source, "beneficiary")
            for match in WIRE.finditer(sentence):
                window = nearby[max(0, match.start() - 80) : match.end() + 150]
                if RUSH.search(window) and SECRECY.search(window):
                    hit("PRIVATE_TRANSFER", source, "transfer + urgency + secrecy")
                    break
    # Hard-wrapped mail can split either a request or its negation across lines.
    for phrase in re.split(r"[.!?;]|\r?\n[ \t]*\r?\n", text):
        if len(phrase) < 8:
            continue
        value = normalized(phrase)
        if WARNING.search(value) or ADVICE.search(value):
            continue
        if match := SECRET.search(value):
            secret = match["secret"]
            category = {
                "password": "password",
                "contrasena": "password",
                "pin": "PIN",
                "credentials": "credentials",
                "credenciales": "credentials",
                "clave de acceso": "credentials",
            }.get(secret, "OTP")
            hit("SECRET_REPLY", source, category)
        if (
            PAYMENT.search(value)
            and BANK.search(value)
            and CHANGE.search(value)
            and INSTRUCTION.search(value)
        ):
            hit("PAYMENT_CHANGE", source, "IBAN" if "iban" in value else "bank details")


def plain_link_context(before):
    """Keep instructions adjacent to the URL and an optional preceding notice."""
    paragraph = PARAGRAPH_BREAK.split(before)[-1].rstrip(" \r\n\t.!?;")
    sentences = re.split(r"[.!?;]+", paragraph)
    last = normalized(sentences[-1])
    if not ACCESS.search(last) or WARNING.search(last) or FOOTER.search(last):
        return ""
    if len(sentences) > 1:
        notice = normalized(sentences[-2])
        if THREAT.search(notice) and not WARNING.search(notice):
            return notice + ". " + last
    return last


def similar_domain(sender, target):
    left, _, suffix = sender.partition(".")
    right, _, other = target.partition(".")
    if (
        left == right
        or suffix != other
        or min(len(left), len(right)) < 6
        or abs(len(left) - len(right)) > 1
        or left.startswith("xn--")
        or right.startswith("xn--")
    ):
        return False
    if len(left) == len(right):
        differences = [i for i, (a, b) in enumerate(zip(left, right)) if a != b]
        if len(differences) == 1:
            return True
        if len(differences) == 2:
            a, b = differences
            return a + 1 == b and left[a] == right[b] and left[b] == right[a]
        return False
    short, long = sorted((left, right), key=len)
    i = next((i for i, c in enumerate(short) if c != long[i]), len(short))
    return short[i:] == long[i + 1 :]


def account_link(label, nearby, subject, destination, senders, source, hit):
    if not destination or not senders:
        return
    actual = destination.replace("[.]", ".")
    if actual in senders:
        return
    action = normalized(WEB_TEXT.sub(" ", label[:360]))
    context = normalized(WEB_TEXT.sub(" ", nearby[-240:]))
    if FOOTER.search(action) or WARNING.search(action):
        return
    if not ACCESS.search(action) and (
        not ACCESS.search(context) or WARNING.search(context)
    ):
        return
    sender = min(senders)
    evidence = sender.replace(".", "[.]") + " → " + destination
    hit("EXTERNAL_ACCOUNT", source, evidence)
    if similar_domain(sender, actual):
        hit("SENDER_LOOKALIKE", source, evidence)
    for location, clause in (
        ("Subject" if source != "Attached email" else source, subject),
        (source, context),
        (source, action),
    ):
        match = THREAT.search(clause)
        if match and not WARNING.search(clause):
            # A routine expiry notice plus generic SSO alone is weak evidence.
            if (
                match[1] in ("password", "contrasena")
                and re.fullmatch(r"(?:sign[ -]?in|log[ -]?in|iniciar sesion)", action)
                and not re.search(
                    r"\b(today|hoy|ahora|ahora mismo|urgente|immediately|now|within|hours?|horas?)\b",
                    clause,
                )
            ):
                continue
            # Only emit controlled vocabulary, never the intervening private text.
            hit(
                "ACCOUNT_THREAT",
                location,
                match[1] + " … " + match[2] + " → " + destination,
            )
            break


def authentication_claims(message):
    """Read declared method results, ignoring comments and quoted properties."""
    claims = []
    for header in message.get_all("Authentication-Results", [])[:20]:
        text = str(header)[:8192].lower()
        text = re.sub(r'"(?:[^"\\]|\\.)*"', " ", text)
        for _ in range(4):
            text = re.sub(r"\([^()]*\)", " ", text)
        for field in text.split(";"):
            match = re.match(
                r"\s*(spf|dkim|dmarc)(?:/\d+)?\s*=\s*(pass|fail|softfail|neutral|none|temperror|permerror)\b",
                field,
            )
            if match:
                claims.append("=".join(match.groups()))
                if len(claims) >= 40:
                    return claims
    return claims
