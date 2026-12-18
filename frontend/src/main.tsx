import { route, delayFor } from "./navigation";
import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  FileUp,
  History,
  Settings,
  Sun,
  Moon,
  LogOut,
  LockKeyhole,
  ArrowLeft,
  ChevronRight,
  ShieldAlert,
  Mail,
  Download,
  Trash2,
} from "lucide-react";
import { BarChart, Bar, ResponsiveContainer, XAxis } from "recharts";
import { motion } from "motion/react";
import "./style.css";

type User = { name: string; role: string };
type Job = {
  id: string;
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
type Stats = {
  series: { day: string; level: string; n: number }[];
  rules: { rule: string; n: number }[];
};
const base = "/api/v1/";
const en = localStorage.lang === "en";
const t = (es: string, eng: string) => (en ? eng : es);
document.documentElement.lang = t("es", "en");
const labels: Record<string, string> = {
  low: t("Bajo", "Low"),
  medium: t("Medio", "Medium"),
  high: t("Alto", "High"),
  critical: t("Crítico", "Critical"),
  queued: t("En cola", "Queued"),
  running: t("Analizando", "Analyzing"),
  completed: t("Completado", "Completed"),
  partial: t("Parcial", "Partial"),
  failed: t("Fallo", "Failed"),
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
  admin: t("Administrador", "Administrator"),
  reader: t("Lector", "Reader"),
  analyst: t("Analista", "Analyst"),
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
const nav = [
  t("Resumen", "Overview"),
  t("Nuevo análisis", "New analysis"),
  t("Historial", "History"),
  t("Ajustes", "Settings"),
  t("Resultado", "Result"),
];
const icons = [LayoutDashboard, FileUp, History, Settings];
function Logo() {
  return (
    <strong>
      <svg
        width="32"
        height="32"
        viewBox="0 0 32 32"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinejoin="round"
      >
        <path d="M3 8L16 3 29 8V17Q29 24 16 30Q3 24 3 17Z M4 9L16 17 28 9 M12 21L15 24 22 17" />
      </svg>
      PhishGuard
    </strong>
  );
}
function App() {
  const [dark, theme] = useState(localStorage.theme !== "light");
  const [me, user] = useState<User>(),
    [setup, first] = useState(false),
    [ready, loaded] = useState(false);
  const [err, error] = useState(""),
    [page, show] = useState(route(location.hash)),
    [job, setJob] = useState<Job>(),
    [tab, pick] = useState(0);
  const [rows, list] = useState<Job[]>([]),
    [more, next] = useState(false),
    [filters, filter] = useState<Record<string, string>>({}),
    [num, paginate] = useState(1),
    [stats, chart] = useState<Stats>(),
    [days, period] = useState(30);
  const [accounts, store] = useState<{ users: User[]; days: number }>(),
    [busy, wait] = useState(false);
  const detail = page.length > 2,
    index = detail ? 4 : Number(page),
    admin = me?.role === "admin",
    write = me?.role !== "reader";
  const go = (id: string) => {
    location.hash = id;
  };
  async function api(path: string, method = "GET", body?: FormData | object) {
    const r = await fetch(base + path, {
      method,
      headers: {
        "X-PhishGuard": "1",
        ...(body && !(body instanceof FormData)
          ? { "Content-Type": "application/json" }
          : {}),
      },
      body: body instanceof FormData ? body : JSON.stringify(body),
    });
    if (!r.ok) {
      if (r.status === 401) {
        user(undefined);
        setJob(undefined);
        list([]);
        chart(undefined);
        store(undefined);
      }
      throw Error(String(r.status));
    }
    return r.json();
  }
  function fail(e: Error) {
    error(
      e.message +
        " · " +
        t(
          "No se pudo completar la acción. Revisa los datos y permisos.",
          "Action failed. Check input and permissions.",
        ),
    );
  }
  useEffect(() => {
    window.onhashchange = () => {
      show(route(location.hash));
      pick(0);
      setJob(undefined);
      error("");
      window.scrollTo(0, 0);
    };
    api("health/ready")
      .then((r) => first(r.setup))
      .then(() => api("auth/session"))
      .then(user)
      .catch((e) => {
        if (e.message !== "401") fail(e);
      })
      .finally(() => loaded(true));
  }, []);
  const refresh = () => api("users").then(store).catch(fail);
  useEffect(() => {
    if (!me) return;
    let live = true,
      timer = 0;
    async function poll(delay: number) {
      const result = await api("analyses/" + page);
      if (!live) return;
      setJob(result);
      const nextDelay = delayFor(result.status, delay);
      if (nextDelay !== null)
        timer = window.setTimeout(() => poll(nextDelay).catch(fail), delay);
    }
    if (detail) poll(350).catch(fail);
    if (index === 3 && admin) refresh();
    if (index === 0 || index === 2) {
      const start = Math.floor(Date.now() / 1000) - days * 86400;
      const query = new URLSearchParams(
        index === 0
          ? { start: String(start) }
          : { ...filters, page: String(num) },
      );
      api("analyses?" + query)
        .then((r) => {
          if (live) {
            list(r.items);
            next(r.more);
          }
        })
        .catch(fail);
      if (!index)
        api("stats?start=" + start)
          .then((r) => live && chart(r))
          .catch(fail);
    }
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [me, page, filters, num, days]);
  async function send(file: File) {
    if (!file || busy) return;
    error("");
    wait(true);
    const form = new FormData();
    form.append("file", file);
    try {
      go((await api("analyses", "POST", form)).id);
    } catch (e) {
      fail(e as Error);
    } finally {
      wait(false);
    }
  }
  const form = (create = false) => (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        const node = e.currentTarget,
          body = Object.fromEntries(new FormData(node));
        try {
          error("");
          if (create) {
            await api("users", "POST", body);
            refresh();
            node.reset();
            return;
          }
          if (setup) {
            await api("auth/setup", "POST", body);
            first(false);
            delete body.code;
          }
          await api("auth/login", "POST", body);
          user(await api("auth/me"));
        } catch (e) {
          fail(e as Error);
        }
      }}
    >
      {setup && (
        <label>
          {t("Código de alta", "Setup code")}
          <input type="password" name="code" required />
        </label>
      )}
      <label>
        {t("Usuario", "Username")}
        <input
          name="name"
          autoComplete="username"
          required
          pattern={"[a-zA-Z0-9_\\-]{2,40}"}
        />
      </label>
      <label>
        {t(
          "Contraseña · mínimo 12 caracteres",
          "Password · 12 characters minimum",
        )}
        <input
          name="password"
          type="password"
          minLength={12}
          required
          autoComplete={create || setup ? "new-password" : "current-password"}
        />
      </label>
      {create && (
        <select name="role">
          {["analyst", "reader", "admin"].map((r) => (
            <option key={r} value={r}>
              {labels[r]}
            </option>
          ))}
        </select>
      )}
      <button className="primary">
        {create || setup
          ? t("Crear cuenta", "Create account")
          : t("Entrar", "Sign in")}
      </button>
    </form>
  );
  const controls = (
    <div className="flex gap-2">
      <button
        onClick={() => {
          localStorage.lang = t("en", "es");
          location.reload();
        }}
      >
        {t("EN", "ES")}
      </button>
      <button
        aria-label={t("Tema", "Theme")}
        onClick={() => {
          localStorage.theme = dark ? "light" : "dark";
          theme(!dark);
        }}
      >
        {dark ? <Sun /> : <Moon />}
      </button>
    </div>
  );
  const notice = err && <p role="alert">{err}</p>;
  const upload = (
    <button className="primary" onClick={() => go("1")}>
      <FileUp />
      {nav[1]}
    </button>
  );
  const date = (n: number) =>
    new Date(n * 1000).toLocaleString(document.documentElement.lang, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  const levels = ["low", "medium", "high", "critical"];
  const tabs = [
    t("Evidencias", "Evidence"),
    t("Autenticación", "Authentication"),
    t("Indicadores", "Indicators"),
    t("Adjuntos", "Attachments"),
    "QR",
    t("Opcionales", "Optional"),
  ];
  const [options, setOptions] = useState<Record<string, object | null>>({});
  const [outcome, setOutcome] = useState("");
  useEffect(() => {
    setOptions({});
    setOutcome("");
    if (tab !== 5 || !detail || !write || job?.score == null) return;
    let active = true;
    api("analyses/" + page + "/enrich")
      .then((x) => active && setOptions(x))
      .catch(fail);
    return () => {
      active = false;
    };
  }, [tab, page, job?.score, write, detail]);
  const optional = (
    <>
      <p>
        {t(
          "Sin envíos automáticos. Las integraciones requieren configuración del servidor y confirmación por análisis.",
          "No automatic transfers. Integrations require server configuration and per-analysis confirmation.",
        )}
      </p>
      {Object.entries(options).map(([provider, data]) => (
        <article key={provider}>
          <b>{provider}</b>
          {data ? (
            <>
              <code>{JSON.stringify(data)}</code>
              <button
                onClick={async () => {
                  if (
                    !confirm(
                      t(
                        "¿Enviar solo estos datos a ",
                        "Send only this data to ",
                      ) +
                        provider +
                        "?",
                    )
                  )
                    return;
                  try {
                    const response = await api(
                      "analyses/" + page + "/enrich?provider=" + provider,
                      "POST",
                      data,
                    );
                    setOutcome(
                      provider +
                        " · " +
                        (response.state === "checked"
                          ? response.ai_explanation
                            ? t("IA · ", "AI · ") + response.ai_explanation
                            : response.event_id
                          : t("Sin resultado", "No result")),
                    );
                  } catch (e) {
                    fail(e as Error);
                  }
                }}
              >
                {t("Confirmar envío", "Confirm transfer")}
              </button>
            </>
          ) : (
            <small>{t("Desactivado", "Disabled")}</small>
          )}
        </article>
      ))}
      <p role="status">{outcome}</p>
    </>
  );
  const empty = t("Sin datos", "No data");
  const total = stats?.series.reduce((a, b) => a + b.n, 0) || 0;
  return (
    <div className={dark ? "dark" : "light"}>
      {!me ? (
        <main className="login">
          <section>
            <div className="flex justify-between flex-wrap gap-4">
              <Logo />
              {controls}
            </div>
            {ready && (
              <>
                <h1>
                  {setup
                    ? t("Alta inicial", "Initial setup")
                    : t("Acceso local", "Local sign-in")}
                </h1>
                {setup && (
                  <p>
                    <code>docker compose exec api python -m backend.setup</code>
                  </p>
                )}
                {form()}
              </>
            )}
            {notice}
          </section>
        </main>
      ) : (
        <>
          <aside>
            <Logo />
            <nav>
              {icons.map((Icon, i) =>
                i === 1 && !write ? null : (
                  <button
                    key={i}
                    className={index === i ? "active" : ""}
                    onClick={() => go(String(i))}
                  >
                    <Icon />
                    {nav[i]}
                  </button>
                ),
              )}
            </nav>
            <footer>
              <p>
                <LockKeyhole />
                {t("Modo local", "Local mode")}
              </p>
              <b>{me.name}</b> · {labels[me.role]}
              <button
                onClick={() =>
                  api("auth/logout", "POST")
                    .then(() => location.reload())
                    .catch(fail)
                }
              >
                <LogOut />
                {t("Salir", "Sign out")}
              </button>
            </footer>
          </aside>
          <main>
            <header>
              <h1>{nav[index]}</h1>
              {controls}
            </header>
            {notice}
            {index === 1 && (
              <section>
                <label
                  className="drop"
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    send(e.dataTransfer.files[0]);
                  }}
                >
                  <FileUp size={44} />
                  <h2>{t("Arrastra un correo aquí", "Drop an email here")}</h2>
                  <p>EML / MSG · 10 MiB</p>
                  <span className="primary">
                    {t("Seleccionar archivo", "Choose file")}
                  </span>
                  <input
                    type="file"
                    accept=".eml,.msg"
                    className="sr-only"
                    onChange={(e) => send(e.target.files![0])}
                  />
                </label>
                <p aria-live="polite">
                  {busy
                    ? t("Subiendo…", "Uploading…")
                    : t(
                        "Análisis estático local. Se elimina el original después del análisis.",
                        "Local static analysis. The original is removed after analysis.",
                      )}
                </p>
              </section>
            )}
            {index === 0 && (
              <>
                <div className="bar">
                  <select
                    value={days}
                    onChange={(e) => period(+e.target.value)}
                  >
                    {[7, 30, 90].map((d) => (
                      <option key={d} value={d}>
                        {d} {t("días", "days")}
                      </option>
                    ))}
                  </select>
                  {write && upload}
                </div>
                {total > 0 && (
                  <div className="grid md:grid-cols-2 gap-4">
                    <section>
                      <h2>
                        {total} {t("análisis", "analyses")}
                      </h2>
                      {levels.map((l) => (
                        <div key={l} className="bar">
                          <b className={l}>{labels[l]}</b>
                          {stats?.series
                            .filter((s) => s.level === l)
                            .reduce((a, b) => a + b.n, 0)}
                        </div>
                      ))}
                    </section>
                    <section>
                      <h2>{t("Actividad", "Activity")}</h2>
                      <ResponsiveContainer width="100%" height={100}>
                        <BarChart
                          data={Array.from(
                            new Set(stats?.series.map((x) => x.day)),
                          ).map((day) => ({
                            day,
                            n: stats?.series
                              .filter((x) => x.day === day)
                              .reduce((a, b) => a + b.n, 0),
                          }))}
                        >
                          <XAxis dataKey="day" />
                          <Bar dataKey="n" fill="var(--cyan)" maxBarSize={40} />
                        </BarChart>
                      </ResponsiveContainer>
                      {stats?.rules.slice(0, 3).map((r) => (
                        <p key={r.rule}>
                          {r.n} · {labels[r.rule]}
                        </p>
                      ))}
                    </section>
                  </div>
                )}
              </>
            )}
            {(index === 0 || index === 2) && (
              <section>
                <h2>
                  {index === 0
                    ? t("Últimos análisis", "Recent analyses")
                    : t("Buscar y filtrar", "Search and filter")}
                </h2>
                {index === 2 && (
                  <div className="bar filters">
                    {["q", "level", "status", "format", "start", "end"].map(
                      (k, i) => {
                        const change = (v: string) => {
                          paginate(1);
                          filter({ ...filters, [k]: v });
                        };
                        const title = [
                          t("Asunto", "Subject"),
                          t("Riesgo", "Risk"),
                          t("Estado", "Status"),
                          t("Formato", "Format"),
                          t("Desde", "From"),
                          t("Hasta", "To"),
                        ][i];
                        return (
                          <label key={k}>
                            {title}
                            {i > 0 && i < 4 ? (
                              <select
                                value={filters[k] || ""}
                                onChange={(e) => change(e.target.value)}
                              >
                                <option value="">—</option>
                                {[
                                  levels,
                                  [...Object.keys(labels).slice(4, 9)],
                                  ["eml", "msg"],
                                ][i - 1].map((s) => (
                                  <option key={s} value={s}>
                                    {labels[s] || s}
                                  </option>
                                ))}
                              </select>
                            ) : (
                              <input
                                type={i ? "date" : "search"}
                                value={
                                  i
                                    ? filters[k]
                                      ? new Date(+filters[k] * 1000)
                                          .toISOString()
                                          .slice(0, 10)
                                      : ""
                                    : filters.q || ""
                                }
                                onChange={(e) =>
                                  change(
                                    i && e.target.value
                                      ? String(
                                          Date.parse(e.target.value) / 1000 +
                                            (i === 5 ? 86399 : 0),
                                        )
                                      : e.target.value,
                                  )
                                }
                              />
                            )}
                          </label>
                        );
                      },
                    )}
                  </div>
                )}
                {!rows.length && (
                  <p>
                    {empty} ·{" "}
                    {write
                      ? t(
                          "Prueba un archivo de tests/fixtures/synthetic. Sin consultas externas.",
                          "Try a file from tests/fixtures/synthetic. No external queries.",
                        )
                      : t(
                          "Aquí aparecerán los análisis compartidos.",
                          "Shared analyses will appear here.",
                        )}
                  </p>
                )}
                {rows.slice(0, index ? 20 : 5).map((r) => (
                  <button key={r.id} className="row" onClick={() => go(r.id)}>
                    <Mail />
                    <span>
                      {r.subject || r.id.slice(0, 10)}
                      <small>
                        {date(r.created)} · {r.format.toUpperCase()} ·{" "}
                        {labels[r.status]}
                      </small>
                    </span>
                    <b className={r.level}>
                      {labels[r.level]} {r.score}
                    </b>
                    <ChevronRight />
                  </button>
                ))}
                {index === 2 && (
                  <div className="bar">
                    <button
                      disabled={num === 1}
                      onClick={() => paginate(num - 1)}
                    >
                      ←
                    </button>
                    {num}
                    <button disabled={!more} onClick={() => paginate(num + 1)}>
                      →
                    </button>
                  </div>
                )}
              </section>
            )}
            {index === 3 && (
              <>
                <section>
                  <h2>{t("Privacidad", "Privacy")}</h2>
                  {optional}
                </section>
                {admin && accounts && (
                  <section>
                    <h2>{t("Usuarios", "Users")}</h2>
                    {accounts.users.map((u) => (
                      <p key={u.name}>
                        {u.name} ·{" "}
                        {u.name === me.name ? (
                          labels[u.role]
                        ) : (
                          <select
                            aria-label={u.name}
                            value={u.role}
                            onChange={(e) => {
                              if (
                                confirm(
                                  t(
                                    "¿Cambiar rol y revocar sesiones y permisos compartidos?",
                                    "Change role and revoke sessions and shares?",
                                  ),
                                )
                              )
                                api(
                                  "users/" + u.name + "?role=" + e.target.value,
                                  "PUT",
                                )
                                  .then(refresh)
                                  .catch(fail);
                            }}
                          >
                            {["reader", "analyst", "admin"].map((r) => (
                              <option key={r} value={r}>
                                {labels[r]}
                              </option>
                            ))}
                          </select>
                        )}
                      </p>
                    ))}
                    {form(true)}
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        api(
                          "retention?days=" +
                            new FormData(e.currentTarget).get("days"),
                          "PUT",
                        )
                          .then(refresh)
                          .catch(fail);
                      }}
                    >
                      <label>
                        {t("Retención en días", "Retention in days")}
                        <input
                          name="days"
                          type="number"
                          min="1"
                          max="365"
                          defaultValue={accounts.days}
                        />
                      </label>
                      <button>{t("Guardar", "Save")}</button>
                    </form>
                  </section>
                )}
              </>
            )}
            {detail && (
              <>
                <div className="bar">
                  <button onClick={() => go("2")}>
                    <ArrowLeft />
                    {nav[2]}
                  </button>
                  {job?.score != null && (
                    <div className="flex gap-2">
                      {["json", "pdf"].map((f) => (
                        <a
                          key={f}
                          href={
                            base +
                            "analyses/" +
                            page +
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
                  )}
                </div>
                <code>ID · {page}</code>
                {job && (
                  <>
                    <p aria-live="polite">
                      {labels[job.status]} · {date(job.created)}{" "}
                      {labels[job.error]}
                    </p>
                    {job.score !== null && (
                      <>
                        <section className="hero">
                          <div className={"score " + job.level}>
                            <ShieldAlert />
                            {labels[job.level]}
                            <strong>
                              {job.score}
                              <small>/100</small>
                            </strong>
                          </div>
                          <div>
                            <h2>{job.subject || "—"}</h2>
                            <p>
                              {t("Cobertura local", "Local coverage")} ·{" "}
                              {labels[job.status]}{" "}
                              {job.coverage.map((x) => labels[x]).join(", ")} ·{" "}
                              {job.ruleset}
                            </p>
                            {job.score
                              ? t(
                                  "Verifica el remitente por otro canal antes de responder.",
                                  "Verify the sender independently before replying.",
                                )
                              : t(
                                  "Sin señales puntuables. No garantiza seguridad.",
                                  "No scoring signals. Safety is not guaranteed.",
                                )}
                          </div>
                        </section>
                        <div className="tabs">
                          {tabs.map((s, i) => (
                            <button
                              key={s}
                              onClick={() => pick(i)}
                              className={i === tab ? "active" : ""}
                            >
                              {s}
                            </button>
                          ))}
                        </div>
                        <section>
                          {tab === 0 && (
                            <>
                              {!job.findings.length && empty}
                              {job.findings
                                .sort((a, b) => b.points - a.points)
                                .map((f) => (
                                  <motion.article
                                    initial={false}
                                    animate={{ opacity: 1 }}
                                    key={f.rule_id}
                                  >
                                    <div className="bar">
                                      <h2>{labels[f.rule_id]}</h2>
                                      <b>+{f.points}</b>
                                    </div>
                                    <small>
                                      {f.rule_id} · {f.source}
                                    </small>
                                    {f.evidence.map((v, i) => (
                                      <code key={i}>{v}</code>
                                    ))}
                                  </motion.article>
                                ))}
                            </>
                          )}
                          {tab === 1 && (
                            <p>
                              SPF / DKIM / DMARC ·{" "}
                              {t(
                                "Declarado, sin verificar",
                                "Declared, unverified",
                              )}{" "}
                              · {job.authentication.join(", ") || empty}
                            </p>
                          )}
                          {tab === 2 &&
                            (job.indicators.length
                              ? job.indicators.map((x, i) => (
                                  <button
                                    key={i}
                                    onClick={() =>
                                      navigator.clipboard
                                        .writeText(x.value)
                                        .catch(fail)
                                    }
                                  >
                                    {x.source} · {x.value} {x.scripts} ·{" "}
                                    {t("Copiar", "Copy")}
                                  </button>
                                ))
                              : empty)}
                          {tab === 3 &&
                            (job.attachments.length
                              ? job.attachments.map((x, i) => (
                                  <code key={i}>
                                    {x.declared} → {x.observed} · {x.size} B ·{" "}
                                    {x.sha256}
                                  </code>
                                ))
                              : empty)}
                          {tab === 4 && (job.qr.join(" · ") || empty)}
                          {tab === 5 && optional}
                        </section>
                        <code>SHA-256 · {job.sha256}</code>
                      </>
                    )}
                    {admin && (
                      <form
                        className="bar"
                        onSubmit={(e) => {
                          e.preventDefault();
                          const data = new FormData(e.currentTarget);
                          api(
                            "analyses/" +
                              page +
                              "/share?name=" +
                              encodeURIComponent(String(data.get("name"))) +
                              "&grant=" +
                              data.get("grant"),
                            "PUT",
                          )
                            .then(() => alert("OK"))
                            .catch(fail);
                        }}
                      >
                        <input
                          required
                          name="name"
                          placeholder={labels.reader}
                        />
                        <select name="grant">
                          <option value="true">
                            {t("Compartir", "Share")}
                          </option>
                          <option value="false">
                            {t("Revocar", "Revoke")}
                          </option>
                        </select>
                        <button>{t("Aplicar", "Apply")}</button>
                      </form>
                    )}
                    {write && (
                      <button
                        onClick={() =>
                          confirm(
                            t("¿Eliminar análisis?", "Delete analysis?"),
                          ) &&
                          api("analyses/" + page, "DELETE")
                            .then(() => go("2"))
                            .catch(fail)
                        }
                      >
                        <Trash2 />
                        {t("Eliminar", "Delete")}
                      </button>
                    )}
                  </>
                )}
              </>
            )}
          </main>
        </>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
