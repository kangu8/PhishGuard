import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  Download,
  FileText,
  Mail,
  Plus,
  Search,
  AlertTriangle,
  FilterX,
} from "lucide-react";
import { HistoryRows, Review, reviewLabels } from "./Review";
import { api, problem } from "./client";
import { type Job, labels, base, t } from "./mail";
import { DeleteAnalysis } from "./DeleteAnalysis";
import { ReadingPane } from "./ReadingPane";
import { Comparison, riskNote, Statistics } from "./Insights";

const date = (v: number) =>
  new Date(v * 1000).toLocaleString(document.documentElement.lang, {
    dateStyle: "medium",
    timeStyle: "short",
  });
const empty = t("Sin datos", "No data");
const levelNames = ["low", "medium", "high", "critical", "unassessed"];
const states = ["queued", "running", "completed", "partial", "failed"];
type Filters = Record<string, string>;
export function HistoryList({
  filters,
  filter,
  page,
  paginate,
}: {
  filters: Filters;
  filter: (x: Filters) => void;
  page: number;
  paginate: (n: number) => void;
}) {
  const invalidRange = !!(
    filters.start &&
    filters.end &&
    filters.start > filters.end
  );
  const [refresh, retry] = useState(0);
  const [rows, list] = useState<Job[]>(),
    [more, next] = useState(false),
    [error, fail] = useState("");
  useEffect(() => {
    if (
      error ||
      invalidRange ||
      !rows?.some((row) => row.status === "queued" || row.status === "running")
    )
      return;
    const timer = window.setTimeout(() => retry((value) => value + 1), 2500);
    return () => window.clearTimeout(timer);
  }, [rows, error, invalidRange]);
  useEffect(() => {
    const request = new AbortController();
    if (invalidRange) return;
    const params = new URLSearchParams({ ...filters, page: String(page) });
    for (const name of ["start", "end"])
      if (filters[name])
        params.set(
          name,
          String(
            new Date(
              filters[name] + (name === "start" ? "T00:00:00" : "T23:59:59"),
            ).getTime() / 1000,
          ),
        );
    const timer = setTimeout(
      () =>
        api<{ items: Job[]; more: boolean }>(
          "analyses?" + params,
          "GET",
          undefined,
          request.signal,
        )
          .then((data) => {
            if (request.signal.aborted) return;
            if (!data.items.length && page > 1) {
              paginate(page - 1);
              return;
            }
            list(data.items);
            next(data.more);
            fail("");
          })
          .catch((e) => {
            if (!request.signal.aborted) fail(problem(e));
          }),
      150,
    );
    return () => {
      clearTimeout(timer);
      request.abort();
    };
  }, [filters, page, refresh, invalidRange, paginate]);
  function update(key: string, value: string) {
    const query = { ...filters };
    if (value) query[key] = value;
    else delete query[key];
    filter(query);
    paginate(1);
  }
  return (
    <section className="archive">
      <div className="heading">
        <h1>{t("Historial", "History")}</h1>
        <a href="#0" className="primary">
          <Plus />
          {t("Nuevo análisis", "New analysis")}
        </a>
      </div>
      <p>
        {t(
          "Solo en este navegador. Si borras las cookies perderás el acceso al historial.",
          "Only in this browser. Clearing cookies removes access to this history.",
        )}
      </p>
      <Statistics refresh={refresh} />
      <div className="filters">
        <label className="search">
          <Search />
          <input
            aria-label={t(
              "Asunto, dominio, IP o hash",
              "Subject, domain, IP or hash",
            )}
            placeholder={t(
              "Asunto, dominio, IP o hash…",
              "Subject, domain, IP or hash…",
            )}
            value={filters.q || ""}
            type="search"
            onChange={(e) => update("q", e.target.value)}
          />
        </label>
        {(
          [
            ["level", t("Riesgo", "Risk"), levelNames],
            ["status", t("Estado", "Status"), states],
            [
              "format",
              t("Formato", "Format"),
              ["eml", "msg", "pdf", "image", "url"],
            ],
            ["review", t("Mi valoración", "My assessment"), reviewLabels],
          ] as const
        ).map(([key, title, values]) => (
          <select
            key={key}
            aria-label={title}
            value={filters[key] || ""}
            onChange={(e) => update(key, e.target.value)}
          >
            <option value="">{title}</option>
            {values.map((v) => (
              <option key={v} value={v}>
                {v === "image"
                  ? t("Imagen", "Image")
                  : labels[v] || v.toUpperCase()}
              </option>
            ))}
          </select>
        ))}
        <details
          onBlur={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) {
              e.currentTarget.open = false;
            }
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              e.currentTarget.open = false;
              e.currentTarget.querySelector("summary")?.focus();
            }
          }}
        >
          <summary>{t("Fechas", "Dates")}</summary>
          <div>
            {["start", "end"].map((k, i) => (
              <label key={k}>
                {i ? t("Hasta", "Until") : t("Desde", "From")}
                <input
                  type="date"
                  value={filters[k] || ""}
                  onChange={(e) => update(k, e.target.value)}
                />
              </label>
            ))}
          </div>
        </details>
      </div>
      {Object.keys(filters).length > 0 && (
        <div className="filter-status">
          <span>
            {[
              filters.campaign &&
                t("Posible campaña · ", "Possible campaign · ") +
                  filters.campaign,
              filters.start && t("Desde ", "From ") + filters.start,
              filters.end && t("Hasta ", "Until ") + filters.end,
            ]
              .filter(Boolean)
              .join(" · ")}
          </span>
          <button
            onClick={() => {
              filter({});
              paginate(1);
            }}
          >
            <FilterX />
            {t("Quitar filtros", "Clear filters")}
          </button>
        </div>
      )}
      {invalidRange ? (
        <p role="alert">
          {t(
            "La fecha inicial debe ser anterior o igual a la final.",
            "The start date must be on or before the end date.",
          )}
        </p>
      ) : error ? (
        <div className="notice" role="alert">
          {error}
          <button onClick={() => retry(refresh + 1)}>
            {t("Reintentar", "Retry")}
          </button>
        </div>
      ) : !rows ? (
        <progress />
      ) : !rows.length ? (
        <div className="placeholder">
          <Mail />
          <h2>
            {Object.keys(filters).length
              ? t("Sin coincidencias", "No matches")
              : t("Todavía no hay análisis", "No analyses yet")}
          </h2>
          {!Object.keys(filters).length && (
            <a href="#0">
              {t("Elegir archivos", "Choose files")} <ArrowRight />
            </a>
          )}
        </div>
      ) : (
        <HistoryRows
          key={JSON.stringify([filters, page])}
          rows={rows}
          update={update}
          refresh={() => retry((n) => n + 1)}
        />
      )}
      {!invalidRange && !error && (more || page > 1) && (
        <div className="pager">
          <button
            aria-label={t("Anterior", "Previous")}
            disabled={page === 1}
            onClick={() => paginate(page - 1)}
          >
            <ChevronLeft />
          </button>
          {page}
          <button
            aria-label={t("Siguiente", "Next")}
            disabled={!more}
            onClick={() => paginate(page + 1)}
          >
            <ChevronRight />
          </button>
        </div>
      )}
    </section>
  );
}

function CopyValue({ value }: { value: string }) {
  const [copied, mark] = useState(false);
  const [blocked, warn] = useState(false);
  return (
    <>
      {" "}
      <button
        className="copy"
        aria-label={copied ? t("Copiado", "Copied") : t("Copiar", "Copy")}
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(value);
            warn(false);
            mark(true);
            setTimeout(() => mark(false), 1800);
          } catch {
            mark(false);
            warn(true);
          }
        }}
      >
        {copied ? <Check /> : <Copy />}
      </button>
      {blocked && (
        <span className="copy-note" role="status">
          {t(
            "Selecciona el texto y cópialo manualmente.",
            "Select the text and copy it manually.",
          )}
        </span>
      )}
    </>
  );
}
function Optional({ job }: { job: Job }) {
  const [options, set] = useState<Record<string, object | null>>({}),
    [outcome, result] = useState("");
  const path = "analyses/" + job.id + "/enrich";
  useEffect(() => {
    api<Record<string, object | null>>(path)
      .then(set)
      .catch((e) => result(problem(e)));
  }, [path]);
  const enabled = Object.entries(options).filter(([, data]) => data);
  if (!enabled.length && !outcome) return null;
  return (
    <section>
      <h3>{t("Consultas opcionales", "Optional checks")}</h3>
      {enabled.map(([provider, data]) => (
        <div key={provider}>
          <b>{provider}</b>
          <code>{JSON.stringify(data)}</code>
          <button
            onClick={async () => {
              if (
                !confirm(
                  t("¿Enviar este resumen a ", "Send this summary to ") +
                    provider +
                    "?",
                )
              )
                return;
              try {
                const r = await api<{
                  state: string;
                  ai_explanation?: string;
                  event_id?: string;
                }>(
                  path + "?provider=" + provider,
                  "POST",
                  JSON.stringify(data),
                );
                result(
                  provider +
                    " · " +
                    (r.state === "checked"
                      ? r.ai_explanation
                        ? t("IA · ", "AI · ") + r.ai_explanation
                        : r.event_id
                      : t("Sin resultado", "No result")),
                );
              } catch (e) {
                result(problem(e));
              }
            }}
          >
            {t("Enviar resumen", "Send summary")}
            <ArrowUpRight />
          </button>
        </div>
      ))}
      <p role="status">{outcome}</p>
    </section>
  );
}
export function Details({ job }: { job: Job }) {
  const [tab, pick] = useState(0);
  const [jump, setJump] = useState<Job["findings"][number]>();
  const [missing, setMissing] = useState("");
  const domains = Array.from(
    new Map(job.indicators.map((i) => [i.source + "-" + i.value, i])).values(),
  );
  const sender = domains.find((i) => i.source === "From")?.value;
  const high = Number(job.score) >= 50;
  const mail = ["eml", "msg"].includes(job.format);
  const tabs = [
    t("Señales", "Findings"),
    t("Dominios e IP", "Domains & IPs"),
    t("Adjuntos y QR", "Files & QR"),
    t("Autenticación", "Authentication"),
  ].slice(0, mail ? 4 : ["image", "pdf"].includes(job.format) ? 3 : 2);
  const instructions =
    riskNote(job) ||
    (job.score == null
      ? t(
          "No hay suficiente contenido para estimar el riesgo. Comprueba el mensaje por otro canal.",
          "There is too little content to assess risk. Check the message through another channel.",
        )
      : high
        ? t(
            "No abras los enlaces ni los adjuntos. Confirma el mensaje con el remitente por otro canal.",
            "Avoid links and attachments. Verify the message with the sender through another channel.",
          )
        : job.score
          ? t(
              "Comprueba los datos del remitente antes de responder.",
              "Check the sender’s details before replying.",
            )
          : t(
              "No se encontraron señales puntuables. El correo aún podría ser fraudulento.",
              "No scoring signals found. The message could still be fraudulent.",
            ));
  return (
    <>
      <div className="actions">
        <a href="#0">
          <ArrowLeft />
          {mail
            ? t("Analizar otro correo", "Scan another email")
            : t("Nuevo análisis", "New scan")}
        </a>
        <div>
          {["json", "pdf", "csv"].map((f) => (
            <a
              key={f}
              className="export"
              title={
                f === "csv"
                  ? t(
                      "Indicadores de compromiso (IOC)",
                      "Indicators of compromise (IOC)",
                    )
                  : undefined
              }
              href={
                base +
                "analyses/" +
                job.id +
                "/report?format=" +
                f +
                "&lang=" +
                t("es", "en")
              }
            >
              <Download />
              {f.toUpperCase()}
            </a>
          ))}
        </div>
      </div>
      <section className={job.preview ? "verdict with-mail" : "verdict"}>
        <div className={"score " + job.level} role="status">
          {job.score == null ? (
            <b>{labels.unassessed}</b>
          ) : (
            <>
              <strong>
                {job.score}
                <small>/100</small>
              </strong>
              <b>
                {t("Riesgo " + labels[job.level], labels[job.level] + " risk")}
              </b>
            </>
          )}
        </div>
        <div className="summary">
          {!job.preview && (
            <>
              <small>
                {job.format === "image"
                  ? t("Imagen", "Image")
                  : job.format.toUpperCase()}{" "}
                &nbsp; / &nbsp; {date(job.created)}
              </small>
              <h1>{job.subject || t("Sin asunto", "No subject")}</h1>
            </>
          )}
          <p>{instructions}</p>
          {Number(job.copies) > 1 && (
            <small className="copies">
              {t("Ya figura en tu historial", "Already in your history")} ·{" "}
              {job.copies}{" "}
              {t("análisis idénticos por SHA-256", "matching scans by SHA-256")}
            </small>
          )}
          {job.status === "partial" && (
            <div className="partial-note">
              <AlertTriangle aria-hidden="true" />
              <span>
                <b>{t("Cobertura parcial", "Partial coverage")}</b> ·{" "}
                {job.coverage.map((x) => labels[x] || x).join(" · ")}
              </span>
            </div>
          )}
          {mail && job.preview === null && (
            <p className="preview-expired">
              {t(
                "La vista temporal no está disponible. Vuelve a cargar el correo para leerlo.",
                "The temporary preview is unavailable. Upload the email again to read it.",
              )}
            </p>
          )}
        </div>
        {job.preview && (
          <ReadingPane
            jump={jump}
            onMissing={setMissing}
            message={job.preview}
            format={job.format}
            findings={job.findings}
          />
        )}
      </section>
      <div className="report">
        <section className="evidence">
          <div className="tabs">
            {tabs.map((name, i) => (
              <button key={i} aria-pressed={tab === i} onClick={() => pick(i)}>
                {name}
              </button>
            ))}
          </div>
          {tab === 0 && (
            <>
              {job.score == null && mail && job.coverage.includes("no_body") ? (
                <p>
                  {t(
                    "Guarda el original en formato EML con el cuerpo del mensaje y vuelve a analizarlo. PhishGuard no descifra correos.",
                    "Save the original email as EML with its message body and scan it again. PhishGuard cannot decrypt emails.",
                  )}
                </p>
              ) : (
                mail &&
                job.findings.length === 0 && (
                  <p>
                    {t(
                      "Si te piden dinero o datos personales, comprueba la solicitud por otro canal.",
                      "If the sender asks for money or personal information, verify the request through another channel.",
                    )}
                  </p>
                )
              )}
              {[...job.findings]
                .sort((a, b) => b.points - a.points)
                .map((f) => (
                  <article key={f.rule_id}>
                    <div className="rule">
                      <h2>{labels[f.rule_id] || f.rule_id}</h2>
                      <strong>+{f.points}</strong>
                    </div>
                    <small>
                      {labels[f.source] || f.source} &nbsp; / &nbsp; {f.rule_id}
                    </small>
                    {job.explanations?.[f.rule_id] && (
                      <p className="reason">{job.explanations[f.rule_id]}</p>
                    )}
                    {job.preview &&
                      [
                        "HTML",
                        "text/plain",
                        "Subject",
                        "Reply-To",
                        "From",
                        "Embedded URL",
                      ].includes(f.source) &&
                      f.rule_id !== "HIDDEN_LOGIN" && (
                        <button
                          className="jump"
                          onClick={() => {
                            setMissing("");
                            setJump({ ...f });
                          }}
                        >
                          {t("Ver en el correo", "Show in email")}{" "}
                          <ArrowUpRight />
                        </button>
                      )}
                    {missing === f.rule_id && (
                      <p role="status">
                        {t(
                          "El fragmento no está en la vista protegida.",
                          "This fragment is unavailable in the protected view.",
                        )}
                      </p>
                    )}
                    {Array.from(new Set(f.evidence)).map((e) => (
                      <Comparison key={e} value={e} />
                    ))}
                  </article>
                ))}
              {!mail && !job.findings.length && (
                <p>
                  {job.score == null
                    ? t(
                        "Sin contenido suficiente para puntuar.",
                        "Insufficient content to score.",
                      )
                    : t(
                        "No se han detectado señales. La seguridad sigue sin estar confirmada.",
                        "No findings. Safety remains unconfirmed.",
                      )}
                </p>
              )}
              {job.score != null && (
                <p className="fine">
                  {t(
                    "Cada regla suma una sola vez. La escala llega a 100 y no representa una probabilidad.",
                    "Each rule counts once. The score is capped at 100 and does not represent a probability.",
                  )}
                </p>
              )}
            </>
          )}
          {tab === 1 &&
            (domains.length ? (
              domains.map((i) => (
                <div className="indicator" key={i.source + "-" + i.value}>
                  <span>
                    <small>
                      {labels[i.source] || i.source} {i.scripts}
                    </small>
                    <code>{i.value}</code>
                  </span>
                  <CopyValue value={i.value} />
                </div>
              ))
            ) : (
              <p>{empty}</p>
            ))}
          {tab === 2 && (
            <>
              {job.attachments.map((a, i) => (
                <article key={i}>
                  <b>
                    <FileText /> {a.declared} · {a.size} B
                  </b>
                  <p>
                    {t("Tipo observado", "Observed type")} ·{" "}
                    {a.observed === "unknown"
                      ? t("Sin identificar", "Unidentified")
                      : a.observed}
                  </p>
                  <small>SHA-256</small>
                  <code>{a.sha256}</code>
                </article>
              ))}
              {job.qr.map((q, i) => (
                <code key={i}>QR · {labels[q] || q}</code>
              ))}
              {!job.qr.length && !job.attachments.length && <p>{empty}</p>}
            </>
          )}
          {tab === 3 && (
            <>
              <h2>{t("Declarado, sin verificar", "Declared, unverified")}</h2>
              <p>
                {t(
                  "Estos datos proceden de las cabeceras del correo. Un «pass» escrito en ellas no prueba quién lo envió.",
                  "These results come from the email headers. A recorded pass does not prove who sent it.",
                )}
              </p>
              <p className="fine">
                {t(
                  "SPF compara el servidor de envío con el dominio del sobre. DKIM comprueba la firma. DMARC exige que SPF o DKIM estén alineados con el remitente visible. Aquí solo se leen los resultados declarados.",
                  "SPF checks the sending server against the envelope domain. DKIM checks a signature. DMARC requires SPF or DKIM alignment with the visible sender. Only reported results are shown here.",
                )}
              </p>
              {["spf", "dkim", "dmarc"].map((k) => (
                <div className="indicator" key={k}>
                  <b>
                    {k.toUpperCase()}
                    {new Set(
                      job.authentication.filter((a) => a.startsWith(k + "=")),
                    ).size > 1 && (
                      <small className="danger-text">
                        {t("Resultados contradictorios", "Conflicting claims")}
                      </small>
                    )}
                  </b>
                  <code>
                    {job.authentication
                      .filter((a) => a.startsWith(k + "="))
                      .map((a) => a.split("=")[1])
                      .join(", ") || empty}
                  </code>
                </div>
              ))}
            </>
          )}
        </section>
        <aside>
          <h3>
            {mail
              ? t("Ficha del correo", "Message details")
              : t("Datos del análisis", "Scan details")}
          </h3>
          <dl>
            {[
              mail
                ? [t("Dominio del remitente", "Sender domain"), sender || empty]
                : [
                    t("Formato", "Format"),
                    job.format === "image"
                      ? t("Imagen", "Image")
                      : job.format.toUpperCase(),
                  ],
              [
                t("Cobertura local", "Local coverage"),
                job.status === "partial"
                  ? labels.partial
                  : t("Completa", "Complete"),
              ],
              [
                t("Tamaño", "Size"),
                job.size.toLocaleString(document.documentElement.lang) + " B",
              ],
              [t("Reglas", "Rules"), job.ruleset],
              [t("Motor", "Engine"), job.engine || empty],
            ].map(([key, value]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <details>
            <summary>{t("Datos técnicos", "Technical details")}</summary>
            <small>ID</small>
            <code>{job.id}</code>
            <small>
              SHA-256 <CopyValue value={job.sha256} />
            </small>
            <code>{job.sha256}</code>
          </details>
          <Review key={job.id} job={job} />
          <Optional job={job} />
          <DeleteAnalysis id={job.id} />
        </aside>
      </div>
    </>
  );
}
