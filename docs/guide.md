# Operación / Operations

```mermaid
flowchart LR
  Browser -->|127.0.0.1| Nginx
  Nginx -->|/api/v1| FastAPI
  FastAPI --> SQLite
  FastAPI -->|raw| Exchange
  Exchange --> Worker
  Worker -->|JSON| Exchange
  Exchange --> FastAPI
```

**ES** · Una API escribe transacciones cortas en SQLite con WAL. El procesador aislado solo ve el volumen temporal. Frente a una cola en memoria, una fila persistente conserva identidad, propietario y plazo. El resultado JSON reúne evidencias, indicadores y cobertura en la misma revisión. Se acepta un único intento pesado para evitar repetir una tarea malformada. Si el procesador cae, puede recuperar una entrada publicada dentro del plazo. Un resultado tardío no recrea una fila eliminada. Vuelve a subir el archivo si falla.

**EN** · One API writes short SQLite WAL transactions. The isolated worker sees only temporary storage. Compared with an in-memory queue, a durable row preserves identity, ownership and deadline. JSON keeps evidence, indicators and coverage in the same revision. A single heavy attempt limits retries of malformed input. A restarted processor can pick up published input within the deadline. A late result cannot recreate a deleted record. Upload again on failure.

## API

[OpenAPI local](http://127.0.0.1:8080/api/v1/openapi.json) · `/api/v1` · Cookie `pg` · `X-PhishGuard: 1` en escrituras / on writes.

| Método / Method | Ruta / Path | Datos / Data |
|---|---|---|
| GET | /health/live, /health/ready | Vida y alta pendiente / Liveness and setup state |
| POST | /auth/setup | name, password, code |
| POST | /auth/login, /auth/logout | name + password / sesión actual · current session |
| GET | /auth/me, /users | Identidad / Identity, admin directory |
| POST, PUT | /users, /users/{name}?role=reader | name, password, role · cambio revoca sesiones y permisos / change revokes sessions and grants |
| POST | /analyses | multipart file → 202 + Location |
| GET | /analyses | q, start, end, status, level, format, page · 20 por página / per page |
| GET, DELETE | /analyses/{id} | Detalle o borrado / Detail or deletion |
| GET | /analyses/{id}/report?format=pdf&lang=en | pdf, json · es, en |
| PUT | /analyses/{id}/share?name=demo&grant=true | Solo admin / Admin only |
| GET, POST | /analyses/{id}/enrich?provider=ollama | Vista previa y confirmación / Preview and confirmation |
| GET, PUT | /stats?start=0, /retention?days=30 | UTC Unix · 1–365 días / days |

El administrador ve todo, el analista sus trabajos y el lector solo lo compartido. El lector no puede subir, enriquecer ni borrar. Los estados son `queued → running → completed / partial / failed`. Un fallo deja nivel y puntos a null. Borrar cancela eliminando la fila.

Admins see team data, analysts their own jobs and readers explicit shares. Readers cannot upload, enrich or delete. States follow `queued → running → completed / partial / failed`. Failure leaves level and score null. Deletion cancels by removing the row.

## v1

| ID | Puntos / Points | Señal / Signal |
|---|---:|---|
| REPLY_DOMAIN | 15 | Dominio de respuesta distinto / Reply domain differs |
| LABEL_TARGET | 35 | Etiqueta y destino discordantes / Link label mismatch |
| TYPE_CONFLICT | 20 | Firma contradictoria para PNG / Conflicting PNG signature |
| LOOKALIKE | 20 | Similitud con marca configurada / Configured brand similarity |
| PRESSURE | 10 | Urgencia y solicitud sensible / Urgent sensitive request |
| QR_DOMAIN | 15 | QR y etiqueta CID discordantes / QR and CID label mismatch |

Una suma por regla, máximo 100. Bajo 0–24, medio 25–49, alto 50–79, crítico 80–100. Heurística sin calibración probabilística. Configura `BRANDS` en worker con dominios separados por comas. La similitud de texto no cubre todos los homógrafos. Los MSG se marcan parciales. Se omiten RTF y adjuntos incrustados complejos. [RFC 8601](https://www.rfc-editor.org/rfc/rfc8601) explica los límites de confianza. No se verifican firmas ni DNS.

Count each rule once, capped at 100. Low 0–24, medium 25–49, high 50–79, critical 80–100. This heuristic has no probability calibration. Set worker `BRANDS` to comma-separated domains. String similarity misses some homoglyphs. MSG is partial. RTF and complex embedded objects are omitted. See RFC 8601 above for trust boundaries. Signatures and DNS are not verified.

## Integraciones / Integrations

Ollama y n8n se han probado con dobles. En una red privada aislada, el operador puede configurar en api `PG_ENABLE_OLLAMA=1` y `PG_OLLAMA_MODEL` con un modelo ya instalado en ollama o `PG_ENABLE_N8N=1` con una clave montada en /run/secrets/n8n de al menos 32 bytes. El receptor de /webhook/phishguard debe validar X-Signature sobre el cuerpo original con HMAC-SHA256, tiempo ±60 s e ID único persistente. El ejemplo ReplayGuard solo conserva IDs en memoria. No hay servicios externos habilitados.

Ollama and n8n were tested with doubles. On a private isolated network the operator can set the api variables above for a preinstalled model on ollama or mount a secret of at least 32 bytes for n8n. The webhook receiver must check HMAC-SHA256 over raw bytes, a ±60 s window and a persistent unique ID. ReplayGuard is an in-memory example. No external service is enabled.

VirusTotal e IA externa solo tienen contrato simulado. AbuseIPDB, URLhaus, PhishTank, Safe Browsing, OTX, RDAP y DNS no están disponibles. Requieren revisar divulgación, cuotas y condiciones antes de implementar transporte. VirusTotal and external AI have mock contracts only. The other listed providers are unavailable pending privacy, quota and terms review.

## Pruebas y copia / Tests and backup

```sh
uv sync --frozen
uv run python -m pytest -q
uv run ruff check backend processor tests
npm --prefix frontend ci
npm --prefix frontend run build
docker compose exec api python -m backend.backup /data/local.db /data/copy.db
docker compose exec api python -m backend.backup /data/copy.db /data/restored-test.db
```

Para Playwright usa un proyecto vacío phishguardqa con Chrome y ejecuta `npm --prefix frontend test`. La copia comprueba integridad, elimina sesiones y códigos e interrumpe trabajos pendientes. Rechaza destinos existentes. Para restaurar, copia el archivo comprobado a un volumen nuevo como local.db antes de arrancar la API. Protege las copias fuera del volumen.

For Playwright use an empty phishguardqa project with Chrome and run the test command above. Backup checks integrity, drops sessions and setup codes, and interrupts pending jobs. Existing targets are refused. Restore a verified file as local.db on a fresh volume before API startup. Secure off-volume copies.
