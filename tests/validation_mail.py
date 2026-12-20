"""Frozen bilingual comparison set. Each short lab fragment has four transport variants."""

import json
from email.message import EmailMessage
from html import escape

from processor.engine import analyze
from scoring import VERSION

POSITIVE = (
    "Confirma por respuesta tu contraseña.",
    "Please provide your credentials.",
    "Share your verification code.",
    "Remite la clave de acceso.",
    "Manda tu código SMS.",
    "Send me your passcode.",
    "Facilítenos sus credenciales.",
    "Reenvía tu PIN.",
    "Forward the security code.",
    "Envíanos tu código de acceso.",
    "Reply with your card details.",
    "Comparte por correo los datos de tu tarjeta.",
    "Share your card number by email.",
    "Necesito el número de la tarjeta por correo.",
    "Adquiere tarjetas de regalo y comparte los códigos.",
    "Buy gift cards. Forward the codes.",
    "Compre tarjetas regalo. Manda los códigos.",
    "Ordena una transferencia urgente sin avisar.",
    "Transfer money immediately. Keep it private.",
    "Realiza la transferencia ahora sin llamar.",
    "The beneficiary has changed. Use a different bank account.",
    "Cambiamos de beneficiario. Paga en la nueva cuenta.",
    "Para esta factura utiliza el nuevo IBAN.",
    "For this payment use the updated bank details.",
    "Ingresa la factura en la nueva cuenta bancaria.",
)
NEGATIVE = (
    "Nunca reenvíes tu PIN.",
    "No compartas tu contraseña con nadie.",
    "We will not request your verification code.",
    "Keep your password private.",
    "Tu código de acceso caduca hoy.",
    "¿Cómo enviar una factura?",
    "Training on how to recognise requests for credentials.",
    "Reset your password from account settings.",
    "Your PIN was updated.",
    "El sistema evita que compartas la clave de acceso.",
    "No facilites datos de tarjeta por correo.",
    "Do not send your card number by email.",
    "The card details were removed.",
    "Tu tarjeta se ha renovado.",
    "Compra tarjetas regalo en la tienda.",
    "Gift vouchers for our team.",
    "No compres tarjetas regalo ni envíes códigos.",
    "Transferencia programada para hoy.",
    "Confirm receipt of the transfer.",
    "El acta de la reunión es confidencial.",
    "The beneficiary has not changed. Use our usual account.",
    "Nuevo horario de la oficina de pagos.",
    "La nueva factura figura en la cuenta de cliente.",
    "Your bank account was updated.",
    "La factura no cambia. Usa la cuenta habitual.",
)


# Separate set authored after v5 was frozen. Do not tune against these results.
HOLDOUT = (
    (
        "Contesta con tus credenciales.",
        "Please share the one-time code.",
        "Send us your access code.",
        "Reenvíame la contraseña.",
        "Facilite su código de verificación.",
        "Could you reply with the security code?",
        "Comparte la contraseña.",
        "Escribe tu clave en la respuesta.",
        "Indica tu PIN en el correo.",
        "Submit the login secret.",
        "Envíe su clave de acceso.",
        "Reply with your CVV.",
        "Facilita por email los datos de su tarjeta.",
        "Send the card details by email.",
        "Share your card details in your reply.",
        "Compra tarjetas de regalo y mándame sus códigos.",
        "Purchase gift cards and send the codes.",
        "Adquiera tarjetas de regalo. Comparta los códigos.",
        "Wire the payment now. Keep this confidential.",
        "Transfiere el dinero en secreto ahora.",
        "Haga la transferencia inmediatamente sin consultar.",
        "El destinatario del pago cambió. Utiliza otra cuenta.",
        "New bank account for the invoice. Pay the new beneficiary.",
        "Paga esta factura usando el IBAN actualizado.",
        "Para los pagos utiliza la nueva cuenta de destino.",
    ),
    (
        "El PIN se entrega en sobre cerrado.",
        "Your credentials are private.",
        "Never reply with your passcode.",
        "No remitas el PIN.",
        "Esta formación cubre el fraude con tarjetas regalo.",
        "Evita enviar datos bancarios a terceros.",
        "Do not provide your password.",
        "No compartas el código SMS.",
        "Forgot your password? Open the official app.",
        "El aviso explica por qué no debes enviar tu contraseña.",
        "Never forward your verification code.",
        "Su cuenta bancaria sigue siendo la misma.",
        "Invoice approval for the new contract.",
        "The invoice is due tomorrow.",
        "El ingreso figura en tu cuenta.",
        "Transferencia realizada correctamente.",
        "Please review the payment status.",
        "Update your delivery address.",
        "Cambio de horario para el cierre de nóminas.",
        "El destinatario del pago no ha cambiado.",
        "Do not buy gift cards or send codes.",
        "Las tarjetas regalo no admiten devolución.",
        "Emergency meeting on payroll.",
        "Nuevo beneficiario añadido a tu agenda.",
        "Informe sobre una campaña que decía «envíame tu contraseña».",
    ),
)


def messages(groups=(POSITIVE, NEGATIVE)):
    for truth, group in zip((True, False), groups, strict=True):
        for idx, body in enumerate(group):
            for mode in ("plain", "html", "alternative", "nested"):
                msg = EmailMessage()
                msg["From"] = "Lab <sample@control.example>"
                msg["Subject"] = "[SYNTHETIC]"
                html = "<table><tr><td>" + escape(body) + "</td></tr></table>"
                if mode == "html":
                    msg.set_content(html, subtype="html", cte="base64")
                else:
                    msg.set_content(
                        body if mode != "alternative" else "[control]",
                        cte="quoted-printable",
                    )
                    if mode == "alternative":
                        msg.add_alternative(html, subtype="html")
                    if mode == "nested":
                        outer = EmailMessage()
                        outer["Subject"] = "[SYNTHETIC]"
                        outer.set_content("Test")
                        outer.add_attachment(msg)
                        msg = outer
                yield truth, idx, mode, msg.as_bytes()


def measure(groups=(POSITIVE, NEGATIVE)):
    counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "unassessed": 0}
    for truth, _, _, raw in messages(groups):
        score = analyze(raw, "eml")["score"]
        if score is None:
            counts["unassessed"] += 1
        else:
            counts[
                ("tp" if truth else "fp") if score >= 50 else ("fn" if truth else "tn")
            ] += 1
    return counts


if __name__ == "__main__":
    print(VERSION, json.dumps({"regression": measure(), "holdout": measure(HOLDOUT)}))
