import { useRef, useState } from "react";
import { Trash2 } from "lucide-react";
import { api, problem, go } from "./client";
import { t } from "./mail";

export function DeleteAnalysis({ id }: { id: string }) {
  const box = useRef<HTMLDialogElement>(null);
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  async function remove() {
    wait(true);
    fail("");
    try {
      await api("analyses/" + id, "DELETE");
      box.current?.close();
      go("2");
    } catch (e) {
      fail(problem(e));
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <button
        className="remove"
        onClick={() => {
          fail("");
          box.current?.showModal();
        }}
      >
        <Trash2 />
        {t("Eliminar análisis", "Delete analysis")}
      </button>
      <dialog
        ref={box}
        aria-labelledby="delete-title"
        aria-describedby="delete-note"
        onCancel={(event) => {
          if (busy) event.preventDefault();
        }}
      >
        <h2 id="delete-title">
          {t("¿Eliminar este análisis?", "Delete this analysis?")}
        </h2>
        <p id="delete-note">
          {t(
            "Se borrarán el resultado y su vista temporal. Los informes que ya hayas descargado se conservarán.",
            "The result and temporary preview will be deleted. Reports you already downloaded will remain.",
          )}
        </p>
        {error && <p role="alert">{error}</p>}
        <div>
          <button
            className="export"
            disabled={busy}
            onClick={() => box.current?.close()}
          >
            {t("Cancelar", "Cancel")}
          </button>
          <button
            className="primary confirm-delete"
            disabled={busy}
            onClick={remove}
          >
            {busy ? t("Eliminando…", "Deleting…") : t("Eliminar", "Delete")}
          </button>
        </div>
      </dialog>
    </>
  );
}
