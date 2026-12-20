export type MailPreview = {
  subject: string;
  sender: string;
  address: string;
  to: string;
  cc: string;
  reply: string;
  sent: string;
  parts: {
    kind:
      | "text"
      | "bold"
      | "italic"
      | "quote"
      | "pre"
      | "link"
      | "heading"
      | "image"
      | "break";
    text: string;
    target?: string;
    embedded?: string;
  }[];
  plain: string;
  files: string[];
  truncated: boolean;
};

export type Job = {
  review?: string | null;
  copies?: number;
  campaign?: string;
  related?: number;
  preview?: MailPreview | null;
  preview_ttl?: number;
  explanations?: Record<string, string>;
  id: string;
  size: number;
  engine: string;
  subject: string;
  status: string;
  created: number;
  format: string;
  level: string;
  score: number | null;
  error: string;
  sha256: string;
  ruleset: string;
  coverage: string[];
  authentication: string[];
  indicators: { source: string; value: string; scripts?: string }[];
  attachments: {
    declared: string;
    observed: string;
    size: number;
    sha256: string;
  }[];
  qr: string[];
  findings: {
    rule_id: string;
    points: number;
    source: string;
    evidence: string[];
  }[];
};
export const base = "/api/v1/";
export function preference(key: "lang" | "theme", value?: string) {
  try {
    if (value) localStorage.setItem(key, value);
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
export const en =
  (new URLSearchParams(location.search).get("lang") || preference("lang")) ===
  "en";
export const t = (es: string, eng: string) => (en ? eng : es);
document.documentElement.lang = t("es", "en");
export const labels: Record<string, string> = {
  INVISIBLE_HOST: t(
    "Caracteres invisibles en el servidor",
    "Invisible characters in host",
  ),
  HIDDEN_LOGIN: t("Acceso oculto en HTML", "Hidden sign-in link"),
  THIRD_DOMAIN: t("Tres dominios distintos", "Three unrelated domains"),
  BRAND_SENDER: t(
    "La marca y el remitente no coinciden",
    "Brand and sender mismatch",
  ),
  BRAND_DOMAIN: t("Dominio parecido al de una marca", "Brand-like domain"),
  GIFT_CODE: t(
    "Compra y envío de tarjetas regalo",
    "Gift card purchase and code request",
  ),
  PRIVATE_TRANSFER: t(
    "Transferencia urgente y confidencial",
    "Urgent, confidential transfer",
  ),
  INSECURE_ACCESS: t("Inicio de sesión sin cifrar", "Unencrypted sign-in link"),
  CARD_REPLY: t(
    "Petición de datos de tarjeta por correo",
    "Card details requested by email",
  ),
  "card details": t("Datos de tarjeta", "Card details"),
  "gift cards + codes": t("Tarjetas regalo y códigos", "Gift cards and codes"),
  "transfer + urgency + secrecy": t(
    "Transferencia, urgencia y secreto",
    "Transfer, urgency and secrecy",
  ),
  url_only: t("Solo estructura de la URL", "URL structure only"),
  ocr_partial: t("Texto estimado por OCR", "Text estimated by OCR"),
  ocr_failed: t(
    "OCR no disponible o fuera de plazo",
    "OCR unavailable or timed out",
  ),
  ocr_empty: t("OCR sin texto legible", "No readable text from OCR"),
  image_partial: t("Solo texto y QR de la imagen", "Image text and QR only"),
  unreadable_image: t("Sin contenido interpretable", "No readable content"),
  beneficiary: t("Cambio de beneficiario", "Beneficiary change"),
  "PDF OCR": t("OCR en PDF", "PDF OCR"),
  pdf_limited: t("PDF sin renderizar", "PDF not rendered"),
  legitimate: t("Legítimo", "Legitimate"),
  suspicious: t("Sospechoso", "Suspicious"),
  fraud: t("Fraude", "Fraud"),

  pdf_error: t("No se pudo leer todo el PDF", "Incomplete PDF"),
  pdf_encrypted: t("PDF cifrado", "Encrypted PDF"),
  unreadable_pdf: t("PDF sin contenido legible", "Unreadable PDF"),
  "PDF link": t("Enlace en PDF", "PDF link"),
  "PDF text": t("Texto de PDF", "PDF text"),
  "PDF QR": t("QR en PDF", "PDF QR"),
  unassessed: t("Sin evaluar", "Unassessed"),
  no_body: t("Sin cuerpo legible", "No readable message body"),
  low: t("Bajo", "Low"),
  medium: t("Medio", "Medium"),
  high: t("Alto", "High"),
  critical: t("Crítico", "Critical"),
  queued: t("En cola", "Queued"),
  running: t("Analizando", "Analyzing"),
  completed: t("Completado", "Completed"),
  partial: t("Parcial", "Partial"),
  failed: t("Fallo", "Failed"),
  SECRET_REPLY: t(
    "Petición de contraseña o código de acceso",
    "Request to share a password or access code",
  ),
  PAYMENT_CHANGE: t(
    "Cambio de cuenta bancaria para un pago",
    "Request to change payment details",
  ),
  EXTERNAL_ACCOUNT: t(
    "Acceso a la cuenta en otro dominio",
    "Account access on another domain",
  ),
  ACCOUNT_THREAT: t(
    "Aviso de bloqueo o caducidad con acceso externo",
    "Lockout or expiry warning with an external sign-in link",
  ),
  SENDER_LOOKALIKE: t(
    "El dominio de acceso se parece al del remitente",
    "Sign-in domain resembles the sender’s domain",
  ),
  MIXED_SCRIPT: t("Un dominio mezcla alfabetos", "Mixed alphabets in a domain"),
  EXTERNAL_FORM: t(
    "Formulario de datos sensibles con destino externo",
    "Sensitive form with an external destination",
  ),
  AUTO_REDIRECT: t("Redirección automática en HTML", "Automatic HTML redirect"),
  "Embedded URL": t("Destino incluido", "Embedded destination"),
  "bank details": t("Datos bancarios", "Bank details"),
  password: t("Contraseña", "Password"),
  credentials: t("Credenciales", "Credentials"),
  REPLY_DOMAIN: t(
    "La respuesta se dirige a otro dominio",
    "Replies go to another domain",
  ),
  LABEL_TARGET: t(
    "El enlace apunta a un dominio distinto del visible",
    "Link target differs from displayed domain",
  ),
  PRESSURE: t("Urgencia y petición sensible", "Urgent sensitive request"),
  TYPE_CONFLICT: t(
    "El contenido no coincide con PNG",
    "Content differs from PNG",
  ),
  LOOKALIKE: t("Dominio parecido a una marca", "Brand similarity"),
  QR_DOMAIN: t("El QR contradice su etiqueta", "QR conflicts with its label"),
  PASSWORD_FIELD: t(
    "Campo de contraseña en el mensaje",
    "Password field inside the message",
  ),
  ACTIVE_ATTACHMENT: t(
    "Archivo con extensión de riesgo",
    "Potentially active file extension",
  ),
  DOUBLE_EXTENSION: t("Doble extensión en el adjunto", "Double file extension"),
  DISPLAY_DOMAIN: t(
    "El nombre visible indica otro dominio",
    "The display name claims another domain",
  ),
  USERINFO_LINK: t(
    "El enlace contiene datos antes del servidor",
    "User information in link",
  ),
  IP_LINK: t(
    "Enlace directo a una dirección IP",
    "Direct link to an IP address",
  ),
  SENDER_SUBDOMAIN: t(
    "El dominio del remitente está dentro de otro",
    "Sender domain embedded in another hostname",
  ),
  attachment: t(
    "Adjunto sin inspección interna",
    "Attachment contents not inspected",
  ),
  link: t("Enlace ilegible", "Unreadable link"),
  From: t("Remitente", "From"),
  Subject: t("Asunto", "Subject"),
  "Reply-To": t("Responder a", "Reply-To"),
  label: t("Texto del enlace", "Link text"),
  "display-name": t("Nombre visible", "Display name"),
  text: t("Texto", "Text"),
  opaque: t("Contenido no web omitido", "Non-web content omitted"),
  "HTML attachment": t("Adjunto HTML", "HTML attachment"),
  "Attached email": t("Correo adjunto", "Attached email"),
  forwarded: t(
    "Correo adjunto analizado sin verificar su autenticación ni calcular su hash individual",
    "Attached email analyzed without verifying authentication or computing an individual hash",
  ),

  invalid: t(
    "Formato no válido o límite superado",
    "Invalid format or limit exceeded",
  ),
  timeout: t("Tiempo agotado", "Timed out"),
  interrupted: t("Trabajo interrumpido", "Job interrupted"),
  mime: t("MIME incompleto", "Incomplete MIME"),
  encoding: t("Codificación", "Encoding"),
  image: t("Imagen omitida", "Image skipped"),
  limit: t("Límite", "Limit"),
  msg_subset: t("Soporte MSG limitado", "Limited MSG support"),
};
