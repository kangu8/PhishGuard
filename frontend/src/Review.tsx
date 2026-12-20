import { useState } from "react";
import {
  CheckSquare,
  Download,
  Trash2,
  Image as ImageIcon,
  Mail,
  FileText,
  Link2,
  ChevronRight,
} from "lucide-react";
import { api, problem } from "./client";
import { type Job, labels, t } from "./mail";

export const reviewLabels = ["legitimate", "suspicious", "fraud"];

export function Review({ job }: { job: Job }) {
  const [value, setValue] = useState(job.review || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return (
    <div className="review">
      <label>
        {t("Mi valoración", "My assessment")}
        <select
          value={value}
          disabled={busy}
          onChange={async (event) => {
            const label = event.target.value;
            setBusy(true);
            setError("");
            try {
              await api(
                "analyses/" + job.id + "/review",
                "PUT",
                JSON.stringify({ label }),
              );
              setValue(label);
            } catch (e) {
              setError(problem(e));
            } finally {
              setBusy(false);
            }
          }}
        >
          <option value="">{t("Sin revisar", "Unreviewed")}</option>
          {reviewLabels.map((key) => (
            <option key={key} value={key}>
              {labels[key]}
            </option>
          ))}
        </select>
      </label>
      <small role="status">
        {error ||
          (busy
            ? t("Guardando…", "Saving…")
            : t(
                "Privada. No modifica la puntuación.",
                "Private. Does not change the score.",
              ))}
      </small>
    </div>
  );
}

export function HistoryRows({
  rows,
  update,
  refresh,
}: {
  rows: Job[];
  update: (key: string, value: string) => void;
  refresh: () => void;
}) {
  const [active, toggle] = useState(false);
  const [checked, choose] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const selected = rows.filter((r) => checked.includes(r.id));
  const ids = selected.map((r) => r.id);
  const ready = selected.every((r) =>
    ["completed", "partial"].includes(r.status),
  );
  async function submit(action: "export" | "delete") {
    if (!ids.length || busy) return;
    if (
      action === "delete" &&
      !confirm(
        t(
          "¿Eliminar definitivamente estos análisis?",
          "Permanently delete these scans?",
        ) +
          " (" +
          ids.length +
          ")",
      )
    )
      return;
    setBusy(true);
    fail("");
    try {
      const data = await api(
        "selection/" + action,
        "POST",
        JSON.stringify({ ids }),
      );
      if (action === "export") {
        const url = URL.createObjectURL(
          new Blob([JSON.stringify(data, null, 2)], {
            type: "application/json",
          }),
        );
        const a = document.createElement("a");
        a.href = url;
        a.download = "PhishGuard.json";
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
      } else {
        choose([]);
        toggle(false);
        refresh();
      }
    } catch (e) {
      fail(problem(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="select-tools">
        <button
          disabled={busy}
          onClick={() => {
            toggle(!active);
            choose([]);
            fail("");
          }}
        >
          <CheckSquare />
          {active ? t("Cancelar", "Cancel") : t("Seleccionar", "Select")}
        </button>
        {active && (
          <>
            <button
              disabled={busy}
              onClick={() =>
                choose(ids.length === rows.length ? [] : rows.map((r) => r.id))
              }
            >
              {ids.length === rows.length
                ? t("Ninguno", "None")
                : t("Toda la página", "All on page")}
            </button>
            <b>
              {ids.length} / {rows.length}
            </b>
            <button
              disabled={busy || !ids.length || !ready}
              onClick={() => submit("export")}
            >
              <Download />
              JSON
            </button>
            <button
              className="danger-text"
              disabled={busy || !ids.length}
              onClick={() => submit("delete")}
            >
              <Trash2 />
              {t("Eliminar", "Delete")}
            </button>
            {!ready && (
              <small>
                {t(
                  "Solo se pueden exportar resultados completos o parciales.",
                  "Only completed or partial results can be exported.",
                )}
              </small>
            )}
          </>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      {rows.map((r) => (
        <div key={r.id} className="history-item">
          {active && (
            <input
              type="checkbox"
              disabled={busy}
              aria-label={
                t("Seleccionar ", "Select ") + (r.subject || r.format)
              }
              checked={ids.includes(r.id)}
              onChange={(e) =>
                choose(
                  e.target.checked
                    ? [...ids, r.id]
                    : ids.filter((k) => k !== r.id),
                )
              }
            />
          )}
          <div>
            <a href={"#" + r.id} className="row">
              {r.format === "url" ? (
                <Link2 />
              ) : r.format === "pdf" ? (
                <FileText />
              ) : r.format === "image" ? (
                <ImageIcon />
              ) : (
                <Mail />
              )}
              <span>
                <b>
                  {r.subject ||
                    (r.status === "failed"
                      ? t("Análisis fallido", "Failed scan")
                      : !r.level
                        ? labels[r.status]
                        : t("Sin asunto", "No subject"))}
                </b>
                <small>
                  {new Date(r.created * 1000).toLocaleString(
                    document.documentElement.lang,
                    { dateStyle: "medium", timeStyle: "short" },
                  )}{" "}
                  ·{" "}
                  {r.format === "image"
                    ? t("Imagen", "Image")
                    : r.format.toUpperCase()}{" "}
                  · {labels[r.status]}
                  {r.review && " · " + labels[r.review]}
                  {Number(r.copies) > 1 &&
                    " · " + r.copies + t(" copias", " copies")}
                </small>
              </span>
              <strong className={r.level || ""}>
                {r.level && labels[r.level]} {r.score}
              </strong>
              <ChevronRight />
            </a>
            {r.campaign && (
              <button
                className="related"
                onClick={() => update("campaign", r.campaign!)}
              >
                {t("Destino compartido", "Shared destination")} · {r.campaign} (
                {r.related})
              </button>
            )}
          </div>
        </div>
      ))}
    </>
  );
}
