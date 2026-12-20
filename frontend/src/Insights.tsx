import { compareDomains } from "./domains";
import { useState, useEffect } from "react";
import { BarChart3, ArrowRight } from "lucide-react";
import { api, problem } from "./client";
import { labels, t, type Job } from "./mail";

type Stats = {
  series: { day: string; level: string | null; n: number }[];
  rules: { rule: string; n: number }[];
};
export function Statistics({ refresh }: { refresh: number }) {
  const [open, show] = useState(false),
    [days, period] = useState(7);
  const [data, set] = useState<Stats>(),
    [error, fail] = useState("");
  useEffect(() => {
    if (!open) return;
    const pending = new AbortController();
    const start = Math.floor(Date.now() / 86400000) - days + 1;
    fail("");
    set(undefined);
    api<Stats>("stats?start=" + start * 86400, "GET", undefined, pending.signal)
      .then((s) => {
        if (!pending.signal.aborted) set(s);
      })
      .catch((e) => {
        if (!pending.signal.aborted) fail(problem(e));
      });
    return () => pending.abort();
  }, [open, days, refresh]);
  const series = data?.series || [];
  const total = series.reduce((n, x) => n + x.n, 0);
  const levels = ["critical", "high", "medium", "low", "unassessed", "pending"];
  const count = (level: string) =>
    series
      .filter((x) => (x.level || "pending") === level)
      .reduce((n, x) => n + x.n, 0);
  const timeline = Array.from({ length: days }, (_, i) => {
    const day = new Date(Date.now() - (days - i - 1) * 86400000)
      .toISOString()
      .slice(0, 10);
    return {
      day,
      n: series.filter((x) => x.day === day).reduce((n, x) => n + x.n, 0),
    };
  });
  const peak = Math.max(1, ...timeline.map((x) => x.n));
  return (
    <details
      className="statistics"
      onToggle={(e) => show(e.currentTarget.open)}
    >
      <summary>
        <BarChart3 />
        {t("Estadísticas del historial", "History statistics")}
      </summary>
      <div className="stats-actions">
        <span>
          {t(
            "Todo el historial del período · UTC",
            "All scans in period · UTC",
          )}
        </span>
        <select
          aria-label={t("Período", "Period")}
          value={days}
          onChange={(e) => period(Number(e.target.value))}
        >
          {[7, 30].map((n) => (
            <option key={n} value={n}>
              {n} {t("días", "days")}
            </option>
          ))}
        </select>
      </div>
      {error ? (
        <p role="alert">{error}</p>
      ) : !data ? (
        <p>…</p>
      ) : total === 0 ? (
        <p>{t("Sin análisis en este período.", "No scans for this period.")}</p>
      ) : (
        <div className="stats-grid">
          <div>
            <h3>
              {t("Análisis por día", "Daily scans")} · {total}
            </h3>
            <div className="daily">
              {timeline.map(({ day, n }) => (
                <span
                  key={day}
                  aria-label={day + " · " + n}
                  role="img"
                  title={day + " · " + n}
                  style={{
                    height: Math.max(3, (100 * n) / peak) + "%",
                    opacity: n ? 1 : 0.22,
                  }}
                />
              ))}
            </div>
            <div className="days">
              <small>{timeline[0].day}</small>
              <small>{timeline[days - 1].day}</small>
            </div>
          </div>
          <div>
            <h3>{t("Nivel de riesgo", "Risk levels")}</h3>
            {levels
              .filter((k) => count(k) > 0)
              .map((k) => (
                <div className="stat" key={k}>
                  <span>{labels[k] || t("Sin resultado", "No result")}</span>
                  <b>{count(k)}</b>
                </div>
              ))}
          </div>
          <div>
            <h3>{t("Señales frecuentes", "Top findings")}</h3>
            {data.rules.length === 0
              ? "—"
              : data.rules.slice(0, 3).map(({ rule, n }) => (
                  <div className="stat" key={rule}>
                    <span>{labels[rule] || rule}</span>
                    <b>{n}</b>
                  </div>
                ))}
          </div>
        </div>
      )}
    </details>
  );
}

export function Comparison({ value }: { value: string }) {
  const parts = value.split(" → ");
  if (parts.length !== 2 || !parts.every((x) => x.includes("[.]")))
    return <code>{labels[value] || value}</code>;
  const [a, b] = parts;
  const changes = compareDomains(a, b);
  return (
    <code className="difference" dir="ltr">
      {parts.map((_, i) => (
        <span key={i}>
          {i === 1 && <ArrowRight aria-hidden="true" />}
          <bdi>
            {changes[i].map((p, j) =>
              p.changed ? <mark key={j}>{p.text}</mark> : p.text,
            )}
          </bdi>
        </span>
      ))}
    </code>
  );
}

export function riskNote(job: Job) {
  const has = (...keys: string[]) =>
    job.findings.some((f) => keys.includes(f.rule_id));
  if (has("CARD_REPLY"))
    return t(
      "Posible robo de datos de tarjeta. No envíes los datos por correo.",
      "Possible card data theft. Keep card details out of email.",
    );
  if (has("GIFT_CODE"))
    return t(
      "Podrían intentar cobrar tarjetas regalo a tu costa. No compres ni compartas códigos.",
      "Someone may be trying to redeem gift cards at your expense. Do not buy or share codes.",
    );
  if (has("PRIVATE_TRANSFER", "PAYMENT_CHANGE"))
    return t(
      "Posible desvío de un pago. Pausa la operación y confirma el destinatario con un teléfono conocido.",
      "Possible payment diversion. Pause the transfer and verify the recipient using a known number.",
    );
  if (has("SECRET_REPLY", "PASSWORD_FIELD", "EXTERNAL_FORM"))
    return t(
      "Podrían intentar obtener tus credenciales o datos de pago. No introduzcas datos ni compartas códigos.",
      "Possible theft of credentials or payment details. Do not enter information or share codes.",
    );
  if (has("BRAND_SENDER", "BRAND_DOMAIN", "MIXED_SCRIPT", "SENDER_LOOKALIKE"))
    return t(
      "Posible suplantación. Comprueba el dominio desde la aplicación oficial.",
      "Possible impersonation. Check the domain through the official app.",
    );
  if (has("ACCOUNT_THREAT"))
    return t(
      "Podrían usar el aviso de bloqueo para obtener acceso a tu cuenta. Entra por tu aplicación habitual.",
      "The lockout warning could be used to gain access to your account. Check your usual app.",
    );
  if (has("ACTIVE_ATTACHMENT"))
    return t(
      "El adjunto podría ejecutar un programa. Déjalo cerrado y confirma el envío.",
      "The attachment could run a program. Keep it closed and verify the sender.",
    );
  if (has("LABEL_TARGET", "THIRD_DOMAIN", "INVISIBLE_HOST", "HIDDEN_LOGIN"))
    return t(
      "El destino podría ser engañoso. Busca el servicio por tu cuenta y evita el enlace.",
      "The destination may be misleading. Find the service independently and avoid the link.",
    );
  if (job.format === "image")
    return job.score == null
      ? t(
          "Prueba con una captura más nítida. No se pudo evaluar el contenido.",
          "Try a clearer screenshot. The content could not be assessed.",
        )
      : t(
          "Comprueba los datos fuera de la captura. El reconocimiento de texto puede cometer errores.",
          "Check the details independently. Text recognition can make mistakes.",
        );
  if (job.format === "url")
    return t(
      "Solo se examinó la dirección. El contenido de la página sigue sin verificar.",
      "Only the address was examined. Page content remains unverified.",
    );
  if (job.format === "pdf")
    return t(
      "Se examinaron los elementos legibles del PDF. Comprueba su procedencia antes de abrirlo.",
      "Only readable PDF elements were examined. Verify its origin before opening it.",
    );
  return "";
}
