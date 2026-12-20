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
  Link2,
  Search,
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
import { BatchResults, sendFile, type BatchEntry } from "./Batch";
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
  [
    "account",
    Link2,
    t("Cuenta suspendida", "Account suspended"),
    t("Enlace reescrito", "Rewritten link"),
  ],
] as const;

function Brand() {
  return (
    <a className="brand" href="#0" aria-label="PhishGuard">
      <svg
        viewBox="0 0 44 38"
        width="38"
        height="32"
        fill="none"
        stroke="currentColor"
        strokeWidth="3.1"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M3 6h33v24H3zM4 7l15 12L35 7M4 29l11-12" />
        <circle
          cx="31"
          cy="24"
          r="10"
          stroke="var(--paper)"
          strokeWidth="6"
          fill="var(--red)"
        />
        <path d="m25.5 24 3.5 3.5 7-8" stroke="white" strokeLinecap="round" />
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
  const [linkMode, setLinkMode] = useState(false);
  const [batch, setBatch] = useState<BatchEntry[]>([]);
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
      setLinkMode(false);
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
  async function selectFiles(files: File[]) {
    if (busy || !files.length) return;
    setLinkMode(false);
    if (files.length === 1) {
      setBatch([]);
      return scan(files[0]);
    }
    if (files.length > 8) {
      fail(
        t(
          "Selecciona hasta 8 archivos por lote.",
          "Choose up to 8 files at a time.",
        ),
      );
      return;
    }
    fail("");
    wait(true);
    setBatch(files.map((f) => ({ name: f.name })));
    try {
      for (const [index, f] of files.entries()) {
        let update: Partial<BatchEntry>;
        try {
          update = await sendFile(f);
        } catch (e) {
          update = { error: problem(e) };
        }
        setBatch((rows) =>
          rows.map((entry, i) =>
            i === index ? { ...entry, ...update } : entry,
          ),
        );
      }
      paginate(1);
    } finally {
      wait(false);
    }
  }
  async function scan(input: File | string, url = false) {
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
      const result =
        typeof input !== "string"
          ? await sendFile(input)
          : await api<{ id: string }>(
              url ? "links" : "examples/" + input,
              "POST",
              url ? JSON.stringify({ url: input }) : undefined,
            );
      paginate(1);
      go(result.id);
    } catch (e) {
      fail(
        url && problem(e) === messages[422]
          ? t(
              "Introduce una dirección HTTP o HTTPS completa.",
              "Enter a complete HTTP or HTTPS address.",
            )
          : problem(e),
      );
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
                      ? t(
                          "No se pudo completar el análisis",
                          "Unable to complete scan",
                        )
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
                          "Comprueba el formato del archivo o la dirección e inténtalo de nuevo.",
                          "Check the file format or address and try again.",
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
                selectFiles(Array.from(e.dataTransfer.files));
              }}
            >
              <div className="intro">
                <h1>
                  {t("¿Es ", "Is it ")}
                  <em>{t("phishing?", "phishing?")}</em>
                </h1>
                <p>
                  {linkMode
                    ? t(
                        "Pega un enlace para examinar su dominio sin visitar la página.",
                        "Paste a link to inspect its domain without opening the page.",
                      )
                    : t(
                        "Arrastra hasta 8 correos, PDF o capturas de pantalla.",
                        "Drop up to 8 emails, PDFs or screenshots.",
                      )}
                </p>
                <input
                  hidden
                  ref={file}
                  type="file"
                  multiple
                  accept=".eml,.msg,.pdf,.png,.jpg,.jpeg,.webp"
                  onChange={(e) => {
                    const files = Array.from(e.currentTarget.files || []);
                    e.currentTarget.value = "";
                    selectFiles(files);
                  }}
                />
                {linkMode ? (
                  <form
                    className="inspect-url"
                    onSubmit={(event) => {
                      event.preventDefault();
                      const form = event.currentTarget;
                      const value = String(
                        new FormData(form).get("address") || "",
                      ).trim();
                      if (!/^https?:\/\//i.test(value)) {
                        fail(
                          t(
                            "Incluye http:// o https://",
                            "Include http:// or https://",
                          ),
                        );
                        return;
                      }
                      form.reset();
                      scan(value, true);
                    }}
                  >
                    <input
                      name="address"
                      type="text"
                      inputMode="url"
                      required
                      autoComplete="off"
                      autoCorrect="off"
                      spellCheck={false}
                      maxLength={8192}
                      placeholder="https://…"
                      aria-label="URL"
                    />
                    <button className="primary" disabled={busy}>
                      <Search />
                      {t("Analizar", "Analyze")}
                    </button>
                  </form>
                ) : (
                  <div className="pick-row">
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
                            ? t("Suelta los archivos", "Drop files")
                            : t("Elegir archivos", "Choose files")}
                      </span>
                    </button>
                    <button
                      className="url-toggle"
                      onClick={() => {
                        fail("");
                        setLinkMode(true);
                      }}
                      disabled={busy}
                    >
                      <Link2 />
                      {t("Analizar URL", "Check URL")}
                    </button>
                  </div>
                )}
                {linkMode ? (
                  <button
                    className="url-toggle return-file"
                    onClick={() => {
                      fail("");
                      setLinkMode(false);
                    }}
                  >
                    <FileUp />
                    {t("Elegir archivos", "Choose files")}
                  </button>
                ) : (
                  <small className="formats">
                    <span>EML / MSG · 10 MiB</span>{" "}
                    <span>PDF / PNG / JPG / WebP · 5 MiB</span>
                  </small>
                )}
              </div>
              <MailArt />
            </section>
            <div className="privacy">
              <LockKeyhole />
              {t(
                "Análisis local. Los originales se eliminan al terminar.",
                "Local analysis. Originals are deleted when the scan finishes.",
              )}
            </div>
            {batch.length > 0 && (
              <BatchResults
                busy={busy}
                entries={batch}
                close={() => setBatch([])}
              />
            )}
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
