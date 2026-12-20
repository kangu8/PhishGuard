"""Explanations shared by the detail view and the local reports."""

REASONS = {
    "INVISIBLE_HOST": (
        "La dirección contiene marcas invisibles en el nombre del servidor. Comprueba el dominio fuera del mensaje.",
        "The host name contains invisible formatting marks. Verify the domain separately.",
    ),
    "HIDDEN_LOGIN": (
        "Hay un enlace de acceso externo oculto en el HTML. El lector omite ese contenido.",
        "HTML hides an external sign-in link. The reader omits this content.",
    ),
    "THIRD_DOMAIN": (
        "El remitente, la URL completa que se muestra y el destino pertenecen a dominios diferentes. Comprueba el destino por separado.",
        "The sender, displayed URL and destination use three different domains. Check the destination independently.",
    ),
    "CARD_REPLY": (
        "Se solicitan datos de tarjeta por correo. Comprueba la petición desde el servicio de pago habitual.",
        "The message asks for card details by email. Check the request through your usual payment service.",
    ),
    "BRAND_SENDER": (
        "El nombre del remitente coincide con una marca, pero el dominio está fuera de su lista local de referencia. Puede ser un intermediario.",
        "The sender name matches a brand while its domain is outside the local reference list. An intermediary may be involved.",
    ),
    "BRAND_DOMAIN": (
        "El dominio contiene el nombre de una marca o una variante parecida. Compara los dos dominios antes de confiar en el mensaje.",
        "This domain contains a brand name or a close spelling. Compare both domains before trusting the message.",
    ),
    "GIFT_CODE": (
        "Se pide comprar tarjetas regalo y compartir los códigos. Confirma la solicitud por otro canal.",
        "The request combines buying gift cards with sharing their codes. Verify it through a separate channel.",
    ),
    "PRIVATE_TRANSFER": (
        "Se pide una transferencia urgente con instrucciones de mantenerla en secreto o evitar comprobaciones. Confirma el pago por teléfono.",
        "An urgent transfer request includes secrecy or instructions to skip checks. Verify the payment by phone.",
    ),
    "INSECURE_ACCESS": (
        "La dirección de acceso emplea HTTP sin cifrar. Abre el servicio desde tu aplicación habitual.",
        "The sign-in address uses unencrypted HTTP. Use your usual app to access the service.",
    ),
    "SECRET_REPLY": (
        "El texto pide compartir una contraseña, un PIN o un código de acceso. No lo envíes. Contacta con el servicio desde su aplicación oficial.",
        "The message asks you to share a password, PIN or access code. Keep it private and contact the service through its official app.",
    ),
    "PAYMENT_CHANGE": (
        "El mensaje pide cambiar los datos bancarios de un pago. Confirma la cuenta por un teléfono que ya tuvieras antes de ordenar la transferencia.",
        "The message requests different bank details for a payment. Confirm the account using a previously known phone number before transferring funds.",
    ),
    "EXTERNAL_ACCOUNT": (
        "El acceso o la verificación apunta a un dominio distinto del remitente. Puede ser un proveedor de identidad legítimo. Compruébalo desde la aplicación habitual.",
        "The sign-in or verification link points outside the sender’s domain. It could be an identity provider. Check through your usual app.",
    ),
    "ACCOUNT_THREAT": (
        "Junto al acceso externo se menciona un bloqueo, una suspensión o una caducidad. Comprueba el estado de la cuenta por un canal conocido.",
        "An external account link appears with a lockout, suspension or expiration notice. Check the account through a known channel.",
    ),
    "SENDER_LOOKALIKE": (
        "El dominio del enlace de acceso se parece al del remitente. Compara los caracteres antes de confiar en ese destino.",
        "The sign-in domain closely resembles the sender’s domain. Compare the characters before trusting that destination.",
    ),
    "MIXED_SCRIPT": (
        "Una etiqueta del dominio mezcla letras latinas, cirílicas o griegas. Algunas se parecen visualmente. Revisa el dominio completo.",
        "A domain label mixes Latin, Cyrillic or Greek letters. Some look similar. Check the full domain.",
    ),
    "EXTERNAL_FORM": (
        "Un formulario con campos sensibles declara un destino externo al dominio del remitente. No introduzcas datos. PhishGuard no envía el formulario.",
        "A form with sensitive fields names a destination outside the sender’s domain. Do not enter data. PhishGuard never submits the form.",
    ),
    "AUTO_REDIRECT": (
        "El HTML contiene una instrucción para ir automáticamente a otra página. Se extrajo el dominio sin visitar el sitio.",
        "The HTML requests automatic navigation to a web page. PhishGuard extracted its domain without visiting the site.",
    ),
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
