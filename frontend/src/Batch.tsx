import { useEffect, useState } from "react";
import { ArrowUpRight, X } from "lucide-react";
import { api, messages, problem } from "./client";
import { t, labels, type Job } from "./mail";
import { delayFor } from "./navigation";

export type BatchEntry = { name: string; id?: string; error?: string };

export async function sendFile(file: File) {
  if (!navigator.cookieEnabled)
    throw Error(t("Activa las cookies locales.", "Enable local cookies."));
  if (!/\.(eml|msg|pdf|png|jpe?g|webp)$/i.test(file.name))
    throw Error(messages[415]);
  if (!file.size) throw Error(messages[422]);
  if (
    file.size >
    (/\.(pdf|png|jpe?g|webp)$/i.test(file.name) ? 5242880 : 10485760)
  )
    throw Error(messages[413]);
  const body = new FormData();
  body.append("file", file);
  return api<{ id: string }>("analyses", "POST", body);
}

function Entry({ entry }: { entry: BatchEntry }) {
  const [status, set] = useState(labels.queued),
    [error, fail] = useState("");
  const key = entry.id;
  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    let timer = 0;
    async function poll(delay: number) {
      try {
        const data = await api<Job>(
          "analyses/" + key,
          "GET",
          undefined,
          controller.signal,
        );
        if (controller.signal.aborted) return;
        const next = delayFor(data.status, delay);
        set(
          data.level
            ? (data.score == null ? "" : data.score + "/100 · ") +
                labels[data.level]
            : labels[data.status],
        );
        if (next !== null) timer = window.setTimeout(() => poll(next), delay);
      } catch (e) {
        if (!controller.signal.aborted) fail(problem(e));
      }
    }
    poll(800);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [key]);
  return (
    <li>
      <bdi>{entry.name}</bdi>
      {entry.error || error ? (
        <span className="batch-error">{entry.error || error}</span>
      ) : key ? (
        <a href={"#" + key}>
          {status}
          <ArrowUpRight />
        </a>
      ) : (
        <span>{t("Pendiente", "Pending")}</span>
      )}
    </li>
  );
}
export function BatchResults({
  entries,
  close,
  busy,
}: {
  entries: BatchEntry[];
  close: () => void;
  busy: boolean;
}) {
  return (
    <section className="batch">
      <div className="heading">
        <h2>
          {t("Lote de archivos", "File batch")} · {entries.length}
        </h2>
        <button disabled={busy} onClick={close}>
          {t("Ocultar", "Dismiss")}
          <X />
        </button>
      </div>
      <ul aria-live="polite">
        {entries.map((entry, i) => (
          <Entry entry={entry} key={entry.id || i} />
        ))}
      </ul>
    </section>
  );
}
