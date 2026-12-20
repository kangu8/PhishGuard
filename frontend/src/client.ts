import { base, t } from "./mail";
export const messages: Record<number, string> = {
  404: t(
    "Ese análisis no está disponible en este navegador. Puedes volver a cargar el correo.",
    "That analysis is unavailable in this browser. You can upload it again.",
  ),
  413: t(
    "El límite es de 10 MiB por correo y 5 MiB por PDF o imagen.",
    "The limit is 10 MiB per email and 5 MiB per PDF or image.",
  ),
  415: t(
    "Elige un archivo .eml, .msg, .pdf, PNG, JPG o WebP.",
    "Select an .eml, .msg, .pdf, PNG, JPG or WebP file.",
  ),
  422: t(
    "El archivo está vacío o no se puede leer.",
    "The file is empty or unreadable.",
  ),
  429: t(
    "Hay varios análisis en curso. Inténtalo en un momento.",
    "Several analyses are running. Please retry shortly.",
  ),
};
const offline = t(
  "No se pudo acceder al servicio local. Comprueba que Docker está en marcha.",
  "Local service unavailable. Check that Docker is running.",
);
export async function api<T>(
  path: string,
  method = "GET",
  body?: FormData | string,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(base + path, {
    method,
    headers: {
      "X-PhishGuard": "1",
      ...(typeof body === "string"
        ? { "Content-Type": "application/json" }
        : {}),
    },
    body,
    signal,
  });
  if (!response.ok) throw Error(messages[response.status] || offline);
  return response.json();
}
export function problem(e: unknown) {
  return e instanceof Error && !(e instanceof TypeError) ? e.message : offline;
}
export function go(value: string) {
  location.hash = value;
}
