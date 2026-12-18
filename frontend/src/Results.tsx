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
  Trash2,
} from "lucide-react";
import { api, go, problem } from "./client";
import { type Job, labels, base, t } from "./mail";
import { ReadingPane } from "./ReadingPane";

const date = (v: number) =>
  new Date(v * 1000).toLocaleString(document.documentElement.lang, {
    dateStyle: "medium",
    timeStyle: "short",
  });
const empty = t("Sin datos", "No data");
const levelNames = ["low", "medium", "high", "critical"];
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
  const [rows, list] = useState<Job[]>(),
    [more, next] = useState(false),
    [error, fail] = useState("");
  useEffect(() => {
    const request = new AbortController();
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
  }, [filters, page]);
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
      <div className="filters">
        <label className="search">
          <Search />
          <input
            aria-label={t("Asunto", "Subject")}
            placeholder={t("Buscar asunto…", "Search subject…")}
            value={filters.q || ""}
            type="search"
            onChange={(e) => update("q", e.target.value)}
          />
        </label>
        {(
          [
            ["level", t("Riesgo", "Risk"), levelNames],
            ["status", t("Estado", "Status"), states],
            ["format", t("Formato", "Format"), ["eml", "msg"]],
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
                {labels[v] || v.toUpperCase()}
              </option>
            ))}
          </select>
        ))}
        <details>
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
      {error ? (
        <p role="alert">{error}</p>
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
          {Object.keys(filters).length ? (
            <button
              onClick={() => {
                filter({});
                paginate(1);
              }}
            >
              {t("Quitar filtros", "Clear filters")}
            </button>
          ) : (
            <a href="#0">
              {t("Elegir correo", "Choose email")} <ArrowRight />
            </a>
          )}
        </div>
      ) : (
        rows.map((r) => (
          <a key={r.id} href={"#" + r.id} className="row">
            <Mail />
            <span>
              <b>{r.subject || r.id.slice(0, 10)}</b>
              <small>
                {date(r.created)} · {r.format.toUpperCase()} ·{" "}
                {labels[r.status]}
              </small>
            </span>
            <strong className={r.level || ""}>
              {r.level && labels[r.level]} {r.score}
            </strong>
            <ChevronRight />
          </a>
        ))
      )}
      {(more || page > 1) && (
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
  return (
    <button
      className="copy"
      aria-label={copied ? t("Copiado", "Copied") : t("Copiar", "Copy")}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value);
          mark(true);
          setTimeout(() => mark(false), 1800);
        } catch {
          mark(false);
        }
      }}
    >
      {copied ? <Check /> : <Copy />}
    </button>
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
                        ? "IA · " + r.ai_explanation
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
export function Details({
  job,
  fail,
}: {
  job: Job;
  fail: (s: string) => void;
}) {
  const [tab, pick] = useState(0);
  const domains = Array.from(
    new Map(job.indicators.map((i) => [i.source + "-" + i.value, i])).values(),
  );
  const sender = domains.find((i) => i.source === "From")?.value;
  const high = Number(job.score) >= 50;
  const tabs = [
    t("Señales", "Findings"),
    t("Dominios e IP", "Domains & IPs"),
    t("Adjuntos y QR", "Files & QR"),
    t("Autenticación", "Authentication"),
  ];
  const instructions = high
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
        );
  return (
    <>
      <div className="actions">
        <a href="#0">
          <ArrowLeft />
          {t("Analizar otro correo", "Scan another email")}
        </a>
        <div>
          {["json", "pdf"].map((f) => (
            <a
              key={f}
              className="export"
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
        <div className={"score " + job.level}>
          <strong>
            {job.score}
            <small>/100</small>
          </strong>
          <b>{t("Riesgo " + labels[job.level], labels[job.level] + " risk")}</b>
        </div>
        <div className="summary">
          {!job.preview && (
            <>
              <small>
                {job.format.toUpperCase()} &nbsp; / &nbsp; {date(job.created)}
              </small>
              <h1>{job.subject || t("Sin asunto", "No subject")}</h1>
            </>
          )}
          <p>{instructions}</p>
          {job.preview === null && (
            <p className="preview-expired">
              {t(
                "La vista temporal no está disponible. Vuelve a cargar el correo para leerlo.",
                "The temporary preview is unavailable. Upload the email again to read it.",
              )}
            </p>
          )}
        </div>
        {job.preview && (
          <ReadingPane message={job.preview} format={job.format} />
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
              {job.findings.length === 0 && (
                <p>
                  {t(
                    "Si te piden dinero o datos personales, comprueba la solicitud por otro canal.",
                    "If the sender asks for money or personal information, verify the request through another channel.",
                  )}
                </p>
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
                    {Array.from(new Set(f.evidence)).map((e) => (
                      <code key={e}>{e}</code>
                    ))}
                  </article>
                ))}
              <p className="fine">
                {t(
                  "Cada regla suma una sola vez. La escala llega a 100 y no representa una probabilidad.",
                  "Each rule counts once. The score is capped at 100 and does not represent a probability.",
                )}
              </p>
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
              {["spf", "dkim", "dmarc"].map((k) => (
                <div className="indicator" key={k}>
                  <b>{k.toUpperCase()}</b>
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
          <h3>{t("Ficha del correo", "Message details")}</h3>
          <dl>
            {[
              [t("Dominio del remitente", "Sender domain"), sender || empty],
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
            ].map(([key, value]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          {job.coverage.length > 0 && (
            <p className="limit">
              {job.coverage.map((x) => labels[x] || x).join(" · ")}
            </p>
          )}
          <details>
            <summary>{t("Datos técnicos", "Technical details")}</summary>
            <small>ID</small>
            <code>{job.id}</code>
            <small>
              SHA-256 <CopyValue value={job.sha256} />
            </small>
            <code>{job.sha256}</code>
          </details>
          <Optional job={job} />
          <button
            className="remove"
            onClick={async () => {
              if (
                confirm(
                  t(
                    "¿Eliminar este análisis del historial?",
                    "Delete this analysis from history?",
                  ),
                )
              )
                try {
                  await api("analyses/" + job.id, "DELETE");
                  go("2");
                } catch (e) {
                  fail(problem(e));
                }
            }}
          >
            <Trash2 />
            {t("Eliminar análisis", "Delete analysis")}
          </button>
        </aside>
      </div>
    </>
  );
}
