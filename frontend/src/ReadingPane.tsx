import {
  useId,
  createContext,
  useContext,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  ChevronDown,
  ChevronUp,
  Eye,
  EyeOff,
  File,
  ImageOff,
  Paperclip,
  Search,
  ShieldCheck,
} from "lucide-react";
import { t, labels, type Job, type MailPreview } from "./mail";
const Findings = createContext<Job["findings"]>([]);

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

function InspectTarget({
  target,
  embedded,
  children,
}: {
  target: string;
  embedded?: string;
  children: ReactNode;
}) {
  const [shown, show] = useState(false);
  const id = useId();
  const host = embedded || target;
  const matching = useContext(Findings).filter(
    (f) =>
      ![
        "Attached email",
        "HTML attachment",
        "From",
        "Reply-To",
        "PDF text",
        "PDF link",
        "PDF QR",
        "QR",
      ].includes(f.source) &&
      f.evidence.some((e) => {
        const domain =
          e.split(" → ").at(-1)?.split(" / ")[0].replace("[…]@", "") || "";
        return domain === host || host.endsWith("[.]" + domain);
      }),
  );
  const warning = matching
    .map((f) => labels[f.rule_id])
    .filter(Boolean)
    .join(" · ");
  return (
    <>
      <button
        type="button"
        className={"mail-link" + (warning ? " flagged" : "")}
        aria-expanded={shown}
        data-rules={matching.map((f) => f.rule_id).join(" ")}
        aria-controls={id}
        title={t(
          "Ver destino sin abrir el enlace",
          "Inspect destination without opening the link",
        )}
        onClick={() => show(!shown)}
        onKeyDown={(event) => {
          if (event.key === "Escape") show(false);
        }}
      >
        {children}
        <Search aria-hidden="true" />
        <span className="sr-only">
          {t(" · Ver destino", " · Inspect destination")}
          {warning ? " · " + warning : ""}
        </span>
      </button>
      <span role="status" id={id} dir="ltr">
        {shown && (
          <span className="mail-target">
            <ShieldCheck aria-hidden="true" />
            {embedded
              ? t("Intermediario", "Wrapper")
              : t("Destino", "Destination")}
            <bdi>{target}</bdi>
            {warning && <span className="link-reason">{warning}</span>}
            {embedded && (
              <span className="mail-embedded">
                {t("Destino incluido", "Embedded destination")}{" "}
                <bdi>{embedded}</bdi>
                <small>
                  {t(
                    "Extraído del enlace sin seguir redirecciones.",
                    "Read from the link without following redirects.",
                  )}
                </small>
              </span>
            )}
          </span>
        )}
      </span>
    </>
  );
}

function MessageBody({
  message,
  plain,
}: {
  message: MailPreview;
  plain: boolean;
}) {
  const findings = useContext(Findings);
  const source = plain || !message.parts.length ? "text/plain" : "HTML";
  const contextual = findings.some(
    (f) =>
      f.source === source &&
      [
        "SECRET_REPLY",
        "CARD_REPLY",
        "PAYMENT_CHANGE",
        "PRIVATE_TRANSFER",
        "GIFT_CODE",
      ].includes(f.rule_id),
  );
  function emphasis(text: string) {
    if (!contextual) return text;
    return text
      .split(
        /\b(contraseñas?|passwords?|credenciales|credentials|beneficiario|beneficiary|payee|destinatario|passcode|iban|bank account|pin|cvv|otp|c[oó]digos?|codes?|datos de tarjeta|card details|iban|bank details|cuenta bancaria|transferencia|wire funds|gift cards?|tarjetas? (?:de )?regalo|confidencial|confidential)\b/iu,
      )
      .map((part, i) =>
        i % 2 ? (
          <mark
            className="flagged"
            tabIndex={-1}
            data-rules={
              /tarjetas? (?:de )?regalo|gift cards?/iu.test(part)
                ? "GIFT_CODE"
                : /iban|cuenta bancaria|bank|beneficiario|beneficiary|payee|destinatario/iu.test(
                      part,
                    )
                  ? "PAYMENT_CHANGE"
                  : /cvv|tarjeta|card/iu.test(part)
                    ? "CARD_REPLY"
                    : /transfer|wire|confiden/iu.test(part)
                      ? "PRIVATE_TRANSFER"
                      : "SECRET_REPLY PRESSURE"
            }
            key={i}
          >
            {part}
          </mark>
        ) : (
          part
        ),
      );
  }
  if (plain || !message.parts.length) {
    return (
      <p className="mail-plain">
        {message.plain
          ? emphasis(message.plain)
          : t(
              "Este correo no tiene texto visible.",
              "There is no visible text in this message.",
            )}
      </p>
    );
  }
  return (
    <>
      {message.parts.map(({ kind, text, target, embedded }, i) => {
        switch (kind) {
          case "break":
            return <span className="mail-break" key={i} />;
          case "image": {
            const image = (
              <span className="mail-image" key={i}>
                <ImageOff aria-hidden="true" />
                {t("Imagen bloqueada", "Image blocked")}
                {text && " · " + text}
              </span>
            );
            return target ? (
              <InspectTarget key={i} target={target} embedded={embedded}>
                {image}
              </InspectTarget>
            ) : (
              image
            );
          }
          case "link":
            return target ? (
              <InspectTarget key={i} target={target} embedded={embedded}>
                {text}
              </InspectTarget>
            ) : (
              <span
                className="mail-link"
                title={t("Enlace desactivado", "Link disabled")}
                key={i}
              >
                {text}
              </span>
            );
          case "bold":
            return <strong key={i}>{emphasis(text)}</strong>;
          case "italic":
            return <em key={i}>{emphasis(text)}</em>;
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
            return <span key={i}>{emphasis(text)}</span>;
        }
      })}
    </>
  );
}

function ScrollableBody({
  message,
  plain,
}: {
  message: MailPreview;
  plain: boolean;
}) {
  const body = useRef<HTMLDivElement>(null);
  const [long, setLong] = useState(false);
  const [full, setFull] = useState(false);
  useLayoutEffect(() => {
    const node = body.current;
    if (!node || full) return;
    const measure = () => setLong(node.scrollHeight > node.clientHeight + 1);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    observer.observe(node.firstElementChild!);
    return () => observer.disconnect();
  }, [full]);
  return (
    <>
      <div
        className={full ? "mail-body full" : "mail-body"}
        dir="auto"
        tabIndex={long && !full ? 0 : -1}
        role="region"
        ref={body}
        id="message-body"
        aria-label={t("Contenido del mensaje", "Message body")}
      >
        <div>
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
      </div>
      {long && (
        <button
          className="mail-expand"
          type="button"
          aria-controls="message-body"
          aria-expanded={full}
          onClick={() => {
            if (full) {
              body.current?.focus({ preventScroll: true });
              body.current?.scrollIntoView({ block: "start" });
            }
            setFull(!full);
          }}
        >
          {full ? <ChevronUp /> : <ChevronDown />}
          {full
            ? t("Contraer mensaje", "Collapse message")
            : t("Ampliar mensaje", "Expand message")}
        </button>
      )}
    </>
  );
}

export function ReadingPane({
  message,
  format,
  findings,
  jump,
  onMissing,
}: {
  jump?: Job["findings"][number];
  onMissing: (key: string) => void;
  message: MailPreview;
  format: string;
  findings: Job["findings"];
}) {
  const fromRisk = findings.some(
    (f) => f.source === "From" || f.source === "Reply-To",
  );
  const subjectRisk = findings.some((f) => f.source === "Subject");
  const [open, toggle] = useState(true);
  const [plain, showPlain] = useState(false);
  const [expanded, expand] = useState(false);
  useLayoutEffect(() => {
    if (!jump) return;
    toggle(true);
    expand(jump.source === "Reply-To" || jump.source === "From");
    showPlain(jump.source === "text/plain" && !!message.plain);
    const frame = requestAnimationFrame(() => {
      const selector =
        jump.source === "Subject"
          ? ".mail-subject h1"
          : jump.source === "Reply-To"
            ? "#mail-fields"
            : jump.source === "From"
              ? ".mail-from"
              : '[data-rules~="' + CSS.escape(jump.rule_id) + '"]';
      const el = document.querySelector<HTMLElement>("#reading " + selector);
      if (!el) {
        onMissing(jump.rule_id);
        return;
      }
      if (
        el.classList.contains("mail-link") &&
        el.getAttribute("aria-expanded") === "false"
      )
        el.click();
      if (el.tabIndex < 0) el.tabIndex = -1;
      el.focus({ preventScroll: true });
      el.scrollIntoView({ block: "center" });
    });
    return () => cancelAnimationFrame(frame);
  }, [jump, onMissing, message.plain]);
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
          <h1 dir="auto" className={subjectRisk ? "flagged" : undefined}>
            {message.subject || t("Sin asunto", "No subject")}
          </h1>
          <span>{format.toUpperCase()}</span>
        </div>
        {open && (
          <>
            <div className={"mail-from" + (fromRisk ? " flagged-from" : "")}>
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
              <Findings.Provider value={findings}>
                <ScrollableBody
                  key={String(plain)}
                  message={message}
                  plain={plain}
                />
              </Findings.Provider>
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
