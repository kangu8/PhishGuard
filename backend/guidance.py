"""Explanations shared by the detail view and the local reports."""

REASONS = {
    "REPLY_DOMAIN": (
        "Al responder, tu mensaje llegaría a otro dominio. Comprueba si el remitente utiliza ese servicio.",
        "A reply would go to another domain. Check whether the sender uses that service.",
    ),
    "LABEL_TARGET": (
        "El texto y el destino del enlace no coinciden. Entra en el servicio desde un marcador de confianza.",
        "The link leads elsewhere. Go to the service using a trusted bookmark.",
    ),
    "TYPE_CONFLICT": (
        "El archivo se anuncia como PNG, pero su firma corresponde a otro formato. Evita abrirlo.",
        "The file claims to be a PNG while its signature identifies another format. Keep it closed.",
    ),
    "LOOKALIKE": (
        "Compara el dominio letra por letra con el de la marca. Un nombre parecido puede inducir a error.",
        "Compare each character with the known brand domain. Similar names can be misleading.",
    ),
    "PRESSURE": (
        "El mensaje pide datos sensibles con urgencia. Verifica la solicitud por un canal conocido.",
        "The message urgently requests sensitive details. Verify the request through a known channel.",
    ),
    "QR_DOMAIN": (
        "El dominio codificado difiere del que indica la imagen. Evita abrir el destino desde el móvil.",
        "The QR destination differs from the image label. Avoid opening it on your phone.",
    ),
    "PASSWORD_FIELD": (
        "El HTML incluye un campo de contraseña, incluso si está desactivado. No introduzcas datos en el correo.",
        "The HTML includes a password field, which may be disabled. Never enter credentials in a message.",
    ),
    "ACTIVE_ATTACHMENT": (
        "La extensión puede corresponder a un programa o script. El nombre por sí solo no confirma su contenido.",
        "This extension may indicate a program or script. The name alone cannot confirm its contents.",
    ),
    "DOUBLE_EXTENSION": (
        "La última extensión puede quedar oculta y hacer que el archivo parezca un documento corriente.",
        "A hidden final extension can make the file look like an ordinary document.",
    ),
    "DISPLAY_DOMAIN": (
        "El remitente puede elegir cualquier nombre visible. Compáralo con la dirección que figura a su lado.",
        "Senders can choose their display name. Compare it with the address in angle brackets.",
    ),
    "USERINFO_LINK": (
        "El texto anterior a la arroba puede ocultar el destino real. Comprueba el servidor que aparece después.",
        "Text before the at sign may obscure the destination. Check the host that follows it.",
    ),
    "IP_LINK": (
        "El enlace usa una IP directa. Comprueba que esa dirección sea la esperada para este servicio.",
        "The link uses a literal IP address. Check that the service is expected to use it.",
    ),
    "SENDER_SUBDOMAIN": (
        "El dominio conocido aparece al principio de un nombre más largo. El destino pertenece a otro dominio.",
        "The familiar domain appears at the start of a longer name. The destination belongs to another domain.",
    ),
}


def explanations(data, english):
    return {
        item["rule_id"]: REASONS[item["rule_id"]][int(english)]
        for item in data.get("findings", [])
        if item["rule_id"] in REASONS
    }
