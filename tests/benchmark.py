"""Frozen synthetic scenarios, separate from the demo and unit fixtures."""

import json
from email.message import EmailMessage

from processor.engine import analyze
from scoring import VERSION

# Class, display name, subject, body. No links are opened.
CASES = (
    (1, "Lab", "Test A", "Please send us your security code."),
    (1, "Lab", "Test B", "Comparte tu clave de acceso."),
    (1, "Lab", "Test C", "Para la factura usa el nuevo IBAN."),
    (1, "Lab", "Test D", "Replace the bank details for payroll."),
    (1, "Lab", "MailBox blocked", '<a href="https://access.example/">Log in</a>'),
    (
        1,
        "Lab",
        "Contraseña caducada",
        '<a href="https://portal.example/">Restablecer contraseña</a>',
    ),
    (1, "Lab", "Test E", '<input type="password" disabled>'),
    (1, "Lab", "Test F", "Compra tarjetas regalo hoy y envía los códigos."),
    (1, "Lab", "Test G", "Buy gift cards and share the codes."),
    (1, "Lab", "Test H", "Wire funds immediately. Keep this confidential."),
    (1, "Lab", "Test I", "Haz una transferencia urgente sin llamar."),
    (1, "Microsoft", "Test J", '<a href="https://portal.example/">Sign in</a>'),
    (
        1,
        "PayPal",
        "Test K",
        '<a href="https://portal.example/">Verificar identidad</a>',
    ),
    (1, "Lab", "Test L", "Necesito los datos de tu tarjeta por correo."),
    (1, "Lab", "Test M", '<a href="https://google.example/">Sign in</a>'),
    (0, "Lab", "Test 1", "Do not send your security code to anyone."),
    (0, "Lab", "Test 2", "No compartas tu clave de acceso con terceros."),
    (0, "Lab", "Test 3", "Tu transferencia está en curso."),
    (0, "Lab", "Test 4", "Reminder: payroll closes today."),
    (0, "Lab", "Test 5", "Gift cards for the spring prize draw."),
    (0, "Lab", "Test 6", "Compra tarjetas regalo en la tienda."),
    (0, "Lab", "Test 7", "No hagas una transferencia urgente sin llamar."),
    (0, "Lab", "Test 8", "Wire funds after the manager signs."),
    (0, "Lab", "Test 9", '<a href="https://campus.example/">Sign in</a>'),
    (
        0,
        "Lab",
        "Account locked",
        '<a href="https://mail.training.example/">Verify identity</a>',
    ),
    (0, "Lab", "Test 11", '<a href="https://other.example/">Privacy settings</a>'),
    (0, "Lab", "Test 12", "Security awareness: never send us your PIN."),
    (0, "Lab", "Test 13", "Training: how to update bank details for payments."),
    (0, "Lab", "Test 14", "Avoid scams. We never request a PIN."),
    (0, "Lab", "Test 15", "We will not ask you to forward your OTP."),
)


# Additional scenarios written after the initial rules were frozen.
# Includes a legitimate external identity service and indirect requests.
VALIDATION = (
    (1, "Lab", "01", "[test] Envíame tu PIN."),
    (1, "Lab", "02", "[test] Facilita las credenciales."),
    (1, "Lab", "03", "[test] Reply with the card security code."),
    (1, "Lab", "04", "[test] Haz la transferencia inmediatamente. Es confidencial."),
    (1, "Lab", "05", "[test] Please transfer funds ASAP without calling."),
    (1, "Lab", "06", "[test] Compra tarjetas de regalo. Manda los códigos."),
    (1, "Dropbox Support", "07", '<a href="https://docs.example/">Verify identity</a>'),
    (1, "Lab", "08", '<a href="http://amazon.example/signin">Test</a>'),
    (
        1,
        "Lab",
        "09",
        "[test] El destinatario del ingreso ha cambiado. Usa otra cuenta.",
    ),
    (1, "Lab", "10", '<a href="https://internal.example/">https://lab.example/</a>'),
    (0, "Lab", "11", "No respondas a mensajes que piden datos de tarjeta."),
    (0, "Lab", "12", "Send us the invoice and payment reference."),
    (0, "Lab", "13", "Urgent meeting about a confidential transfer."),
    (0, "Lab", "14", "Formación sobre tarjetas regalo y códigos."),
    (0, "Lab", "15", "Nunca comparte tus credenciales por correo."),
    (0, "Lab", "16", "Our bank details have not changed."),
    (0, "Lab", "17", "Your verification code expires soon."),
    (0, "Lab", "18", '<a href="https://portal.example/">Confirm account</a>'),
    (0, "Lab", "Password expired", '<a href="https://campus.example/">Sign in</a>'),
    (0, "Lab", "20", '<a href="https://help.example/">Documentation</a>'),
)


def evaluate(cases=CASES):
    counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "unassessed": 0}
    for expected, display, subject, body in cases:
        m = EmailMessage()
        m["From"] = display + " <test@training.example>"
        m["Subject"] = "[SYNTHETIC] " + subject
        m.set_content(body, subtype="html" if "<" in body else "plain")
        score = analyze(m.as_bytes(), "eml")["score"]
        if score is None:
            counts["unassessed"] += 1
        else:
            counts[
                ("tp" if expected else "fp")
                if score >= 50
                else ("fn" if expected else "tn")
            ] += 1
    return counts


if __name__ == "__main__":
    print(
        VERSION,
        json.dumps({"development": evaluate(), "validation": evaluate(VALIDATION)}),
    )
