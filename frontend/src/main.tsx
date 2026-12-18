import { version } from "../package.json";
import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  CalendarDays,
  FileCode2,
  FileUp,
  FileArchive,
  History,
  Languages,
  LockKeyhole,
  Moon,
  QrCode,
  Sun,
  Upload,
  X,
} from "lucide-react";
import { route, delayFor } from "./navigation";
import { api, go, messages, problem } from "./client";
import { en, t, labels, preference, type Job } from "./mail";
import { MailArt } from "./MailArt";
import { DeleteAnalysis } from "./DeleteAnalysis";
import { Details, HistoryList } from "./Results";
import "./style.css";

const examples = [
  [
    "form",
    FileCode2,
    t("Acta del comité de revisión", "Committee minutes"),
    t("HTML adjunto", "HTML attachment"),
  ],
  [
    "qr",
    QrCode,
    t("Plano de la exposición", "Exhibition map"),
    t("Código QR", "QR code"),
  ],
  [
    "filename",
    FileArchive,
    t("Documentación del trimestre", "Quarterly documents"),
    t("Doble extensión", "Double extension"),
  ],
  [
    "calendar",
    CalendarDays,
    t("Confirmación de reserva", "Booking confirmation"),
    t("Invitación de calendario", "Calendar invitation"),
  ],
] as const;

function Brand() {
  return (
    <a className="brand" href="#0" aria-label="PhishGuard">
      <svg
        viewBox="0 0 42 36"
        width="38"
        height="32"
        fill="none"
        stroke="currentColor"
        strokeWidth="3.1"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M2 6h36v25H2zM3 7l17 13L38 7M3 30l12-12M37 30l-11-12" />
        <circle
          fill="var(--red)"
          stroke="var(--paper)"
          strokeWidth="2"
          cx="33"
          cy="8"
          r="8"
        />
      </svg>
      PhishGuard
    </a>
  );
}
function App() {
  const [page, show] = useState(route(location.hash)),
    [job, setJob] = useState<Job>(),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  const [dark, theme] = useState(preference("theme") === "dark");
  const [drag, hover] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  const detail = page.length === 48;
  const history = page === "2";
  const [filters, filter] = useState<Record<string, string>>({});
  const [num, paginate] = useState(1);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    function preventNavigation(e: DragEvent) {
      if (e.dataTransfer?.types.includes("Files")) e.preventDefault();
    }
    function change() {
      show(route(location.hash));
      setJob(undefined);
      fail("");
      hover(false);
      document.getElementById("content")?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
    window.addEventListener("dragover", preventNavigation);
    window.addEventListener("drop", preventNavigation);
    window.addEventListener("hashchange", change);
    return () => {
      window.removeEventListener("dragover", preventNavigation);
      window.removeEventListener("drop", preventNavigation);
      window.removeEventListener("hashchange", change);
    };
  }, []);
  useEffect(() => {
    if (!job?.preview || job.preview_ttl == null) return;
    const expires = Date.now() + job.preview_ttl * 1000;
    function clear() {
      setJob((current) =>
        current?.id === job?.id && current
          ? { ...current, preview: null }
          : current,
      );
    }
    function check() {
      if (Date.now() >= expires) clear();
    }
    const timeout = window.setTimeout(clear, job.preview_ttl * 1000);
    document.addEventListener("visibilitychange", check);
    window.addEventListener("pageshow", check);
    return () => {
      clearTimeout(timeout);
      document.removeEventListener("visibilitychange", check);
      window.removeEventListener("pageshow", check);
    };
  }, [job]);
  useEffect(() => {
    if (!detail) return;
    const stop = new AbortController();
    let timer = 0;
    async function poll(delay: number) {
      try {
        const r = await api<Job>(
          "analyses/" + page + "?lang=" + t("es", "en"),
          "GET",
          undefined,
          stop.signal,
        );
        if (stop.signal.aborted) return;
        setJob(r);
        const next = delayFor(r.status, delay);
        if (next !== null) timer = window.setTimeout(() => poll(next), delay);
      } catch (e) {
        if (!stop.signal.aborted) {
          fail(problem(e));
          if (e instanceof Error && e.message === messages[404]) {
            window.history.replaceState(null, "", location.pathname);
            show("0");
          }
        }
      }
    }
    poll(350);
    return () => {
      stop.abort();
      clearTimeout(timer);
    };
  }, [page, detail, attempt]);
  async function scan(input: File | string) {
    if (busy || !input) return;
    wait(true);
    fail("");
    try {
      if (!navigator.cookieEnabled)
        throw Error(
          t(
            "Activa las cookies locales para poder consultar el resultado en este navegador.",
            "Enable local cookies to view the result in this browser.",
          ),
        );
      let path = "analyses",
        body;
      if (typeof input === "string") {
        path = "examples/" + input;
      } else {
        if (!/\.(eml|msg)$/i.test(input.name)) throw Error(messages[415]);
        if (!input.size) throw Error(messages[422]);
        if (input.size > 10485760) throw Error(messages[413]);
        body = new FormData();
        body.append("file", input);
      }
      const result = await api<{ id: string }>(path, "POST", body);
      paginate(1);
      go(result.id);
    } catch (e) {
      fail(problem(e));
    } finally {
      wait(false);
    }
  }
  return (
    <div className={dark ? "app night" : "app"}>
      <button
        className="skip"
        onClick={() => document.getElementById("content")?.focus()}
      >
        {t("Saltar al contenido", "Skip to content")}
      </button>
      <header>
        <div className="wrap mast">
          <Brand />
          <nav>
            <a href="#0" aria-current={!history ? "page" : undefined}>
              {t("Analizar", "Analyze")}
            </a>
            <a href="#2" aria-current={history ? "page" : undefined}>
              <History />
              {t("Historial", "History")}
            </a>
          </nav>
          <div className="tools">
            <button
              onClick={() => {
                const lang = en ? "es" : "en";
                const saved = preference("lang", lang);
                const url = new URL(location.href);
                if (saved) url.searchParams.delete("lang");
                else url.searchParams.set("lang", lang);
                if (url.href === location.href) location.reload();
                else location.replace(url.href);
              }}
            >
              <Languages />
              {t("EN", "ES")}
            </button>
            <button
              aria-label={t("Tema", "Theme")}
              aria-pressed={dark}
              onClick={() => {
                preference("theme", dark ? "light" : "dark");
                theme(!dark);
              }}
            >
              {dark ? <Sun /> : <Moon />}
            </button>
          </div>
        </div>
      </header>
      <main className="wrap" tabIndex={-1} id="content">
        {error && (
          <div className="notice" role="alert">
            {error}
            {detail ? (
              <button
                onClick={() => {
                  fail("");
                  retry(attempt + 1);
                }}
              >
                {t("Reintentar", "Retry")}
              </button>
            ) : (
              <button
                aria-label={t("Cerrar", "Close")}
                onClick={() => fail("")}
              >
                <X />
              </button>
            )}
          </div>
        )}
        {history ? (
          <HistoryList
            filters={filters}
            filter={filter}
            page={num}
            paginate={paginate}
          />
        ) : detail ? (
          job?.status === "completed" || job?.status === "partial" ? (
            <Details job={job} key={job.id} />
          ) : (
            <section className="pending" aria-live="polite">
              {!error && (
                <>
                  <h1>
                    {job?.status === "failed"
                      ? t("No se pudo leer el correo", "Unable to read email")
                      : labels[job?.status || "queued"] + "…"}
                  </h1>
                  {job?.status === "failed" ? (
                    <>
                      <p>
                        {labels[job.error] ||
                          t("Análisis interrumpido", "Analysis interrupted")}
                      </p>
                      <p className="fine">
                        {t(
                          "Guarda el correo original como archivo EML o MSG y vuelve a intentarlo.",
                          "Save the original email as EML or MSG and try again.",
                        )}
                      </p>
                      <DeleteAnalysis id={job.id} />
                    </>
                  ) : (
                    <progress
                      aria-label={t("Analizando correo", "Scanning message")}
                    />
                  )}
                </>
              )}
              <a href="#0">{t("Volver al análisis", "Back to upload")}</a>
            </section>
          )
        ) : (
          <>
            <section
              className={"drop" + (drag ? " over" : "")}
              onDragOver={(e) => {
                e.preventDefault();
                hover(true);
              }}
              onDragLeave={(e) => {
                if (!e.currentTarget.contains(e.relatedTarget as Node))
                  hover(false);
              }}
              onDrop={(e) => {
                e.preventDefault();
                hover(false);
                if (e.dataTransfer.files.length > 1) {
                  fail(
                    t(
                      "Suelta un solo correo cada vez.",
                      "Drop one message at a time.",
                    ),
                  );
                  return;
                }
                scan(e.dataTransfer.files[0]);
              }}
            >
              <div className="intro">
                <h1>
                  {t("¿Es ", "Is it ")}
                  <em>{t("phishing?", "phishing?")}</em>
                </h1>
                <p>
                  {t(
                    "Arrastra un correo aquí para revisar el remitente, los enlaces y los adjuntos.",
                    "Drop an email here to check the sender, links and attachments.",
                  )}
                </p>
                <input
                  hidden
                  ref={file}
                  type="file"
                  accept=".eml,.msg"
                  onChange={(e) => {
                    const f = e.currentTarget.files?.[0];
                    e.currentTarget.value = "";
                    if (f) scan(f);
                  }}
                />
                <button
                  className="primary pick"
                  disabled={busy}
                  onClick={() => file.current?.click()}
                >
                  {drag ? <Upload /> : <FileUp />}
                  <span aria-live="polite">
                    {busy
                      ? t("Enviando…", "Uploading…")
                      : drag
                        ? t("Suelta el correo", "Drop email")
                        : t("Elegir correo", "Choose email")}
                  </span>
                </button>
                <small className="formats">
                  .eml &nbsp; / &nbsp; .msg &nbsp; · &nbsp; 10 MiB{" "}
                  {t("máx.", "max.")}
                </small>
              </div>
              <MailArt />
            </section>
            <div className="privacy">
              <LockKeyhole />
              {t(
                "Se analiza en tu equipo. El archivo original se elimina al terminar.",
                "Processed on this computer. The original file is deleted when the scan finishes.",
              )}
            </div>
            <section className="examples">
              <div className="heading">
                <h2>{t("Prueba con un ejemplo", "Try an example")}</h2>
                <span>{t("Correos sintéticos", "Synthetic emails")}</span>
              </div>
              {examples.map(([key, Icon, title, kind]) => (
                <button
                  key={key}
                  className="sample"
                  onClick={() => scan(key)}
                  disabled={busy}
                >
                  <Icon />
                  <b>{title}</b>
                  <span>{kind}</span>
                  <strong>
                    {t("Analizar", "Analyze")}
                    <ArrowUpRight />
                  </strong>
                </button>
              ))}
            </section>
          </>
        )}
      </main>
      <footer className="wrap">
        <span>
          PhishGuard <span className="mono">/ {version}</span>
        </span>
        {!history && (
          <a href="#2">
            {t("Ver historial", "View history")} <ArrowRight />
          </a>
        )}
      </footer>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
