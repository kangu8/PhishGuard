import { useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  Eye,
  EyeOff,
  File,
  ImageOff,
  Paperclip,
  ShieldCheck,
} from "lucide-react";
import { t, type MailPreview } from "./mail";

function sentAt(value: string) {
  const time = new Date(value);
  return Number.isNaN(time.getTime())
    ? ""
    : time.toLocaleString(document.documentElement.lang, {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
}

function MessageBody({
  message,
  plain,
}: {
  message: MailPreview;
  plain: boolean;
}) {
  if (plain || !message.parts.length) {
    return (
      <p className="mail-plain">
        {message.plain ||
          t(
            "Este correo no tiene texto visible.",
            "There is no visible text in this message.",
          )}
      </p>
    );
  }
  return (
    <>
      {message.parts.map(({ kind, text }, i) => {
        switch (kind) {
          case "break":
            return <span className="mail-break" key={i} />;
          case "image":
            return (
              <span className="mail-image" key={i}>
                <ImageOff aria-hidden="true" />
                {t("Imagen bloqueada", "Image blocked")}
                {text && " · " + text}
              </span>
            );
          case "link":
            return (
              <span
                className="mail-link"
                title={t("Enlace desactivado", "Link disabled")}
                key={i}
              >
                {text}
              </span>
            );
          case "bold":
            return <strong key={i}>{text}</strong>;
          case "italic":
            return <em key={i}>{text}</em>;
          case "heading":
            return (
              <strong key={i} className="mail-heading">
                {text}
              </strong>
            );
          case "quote":
            return (
              <span key={i} className="mail-quote">
                {text}
              </span>
            );
          case "pre":
            return (
              <span className="mail-plain" key={i}>
                {text}
              </span>
            );
          default:
            return <span key={i}>{text}</span>;
        }
      })}
    </>
  );
}

export function ReadingPane({
  message,
  format,
}: {
  message: MailPreview;
  format: string;
}) {
  const [open, toggle] = useState(true);
  const [plain, showPlain] = useState(false);
  const [expanded, expand] = useState(false);
  const name =
    message.sender ||
    message.address ||
    t("Remitente desconocido", "Unknown sender");
  const fields = [
    [t("De", "From"), message.address],
    [t("Para", "To"), message.to],
    [t("Cc", "Cc"), message.cc],
    [t("Responder a", "Reply-To"), message.reply],
    [t("Fecha", "Date"), message.sent && sentAt(message.sent)],
  ].filter(([, value]) => value);
  return (
    <>
      <button
        className="toggle-mail"
        aria-expanded={open}
        aria-controls="reading"
        onClick={() => toggle(!open)}
      >
        {open ? <EyeOff /> : <Eye />}
        {open
          ? t("Ocultar correo", "Hide email")
          : t("Ver correo", "Show email")}
      </button>
      <section
        className="reading"
        aria-label={t("Vista del correo", "Email preview")}
        id="reading"
      >
        <div className="mail-subject">
          <h1 dir="auto">{message.subject || t("Sin asunto", "No subject")}</h1>
          <span>{format.toUpperCase()}</span>
        </div>
        {open && (
          <>
            <div className="mail-from">
              <span className="mail-avatar" aria-hidden="true">
                {Array.from(name)[0].toLocaleUpperCase()}
              </span>
              <div className="mail-identity">
                <div className="sender-line">
                  <strong>
                    <bdi>{name}</bdi>
                  </strong>
                  {message.sender && message.address && (
                    <span>
                      &lt;<bdi>{message.address}</bdi>&gt;
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  className="mail-to"
                  aria-expanded={expanded}
                  aria-controls="mail-fields"
                  onClick={() => expand(!expanded)}
                >
                  <span>
                    {message.to ? (
                      <>
                        {t("para ", "to ")}
                        <bdi>{message.to}</bdi>
                      </>
                    ) : (
                      t("Ver cabeceras", "View headers")
                    )}
                  </span>
                  {expanded ? <ChevronUp /> : <ChevronDown />}
                </button>
              </div>
              {message.sent && (
                <time dateTime={message.sent}>{sentAt(message.sent)}</time>
              )}
            </div>
            <div className="mail-content">
              <dl id="mail-fields" className="mail-fields" hidden={!expanded}>
                {fields.map(([label, value]) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>
                      <bdi>{value}</bdi>
                    </dd>
                  </div>
                ))}
                {!fields.length && (
                  <div>
                    <dt>
                      {t("Sin datos de cabecera", "No header information")}
                    </dt>
                  </div>
                )}
              </dl>
              <div
                className="mail-body"
                dir="auto"
                tabIndex={0}
                role="region"
                aria-label={t("Contenido del mensaje", "Message body")}
              >
                <MessageBody message={message} plain={plain} />
                {message.truncated && (
                  <p className="fine">
                    {t(
                      "Vista recortada por longitud.",
                      "Preview shortened due to length.",
                    )}
                  </p>
                )}
              </div>
              {message.files.length > 0 && (
                <div className="mail-files">
                  <span>
                    <Paperclip aria-hidden="true" />
                    {message.files.length}{" "}
                    {message.files.length === 1
                      ? t("adjunto", "attachment")
                      : t("adjuntos", "attachments")}
                  </span>
                  {message.files.map((file, i) => (
                    <span className="mail-file" key={i}>
                      <File aria-hidden="true" />
                      <bdi>{file}</bdi>
                    </span>
                  ))}
                </div>
              )}
            </div>
            <div className="mail-foot">
              <span>
                <ShieldCheck aria-hidden="true" />
                {t(
                  "Vista protegida · Enlaces, imágenes y adjuntos bloqueados",
                  "Protected view · Links, images and attachments blocked",
                )}
              </span>
              {message.parts.length > 0 && message.plain && (
                <button
                  type="button"
                  aria-pressed={plain}
                  onClick={() => showPlain(!plain)}
                >
                  {plain
                    ? t("Ver con formato", "Show formatting")
                    : t("Ver texto plano", "Show plain text")}
                </button>
              )}
            </div>
          </>
        )}
      </section>
    </>
  );
}
