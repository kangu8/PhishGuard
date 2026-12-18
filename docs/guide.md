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

[OpenAPI local](http://127.0.0.1:8080/api/v1/openapi.json) · `/api/v1` · Cookie `pg_local` · `X-PhishGuard: 1` en escrituras / on writes.

| Método / Method | Ruta / Path | Datos / Data |
|---|---|---|
| GET | /health/live, /health/ready | Vida y modo local / Liveness and local mode |
| POST | /examples/{key} | form, qr, filename, calendar → 202 + Location |
| POST | /analyses | multipart file → 202 + Location |
| GET | /analyses | q, start, end, status, level, format, page · 20 por página / per page |
| GET, DELETE | /analyses/{id} | Detalle con lang=es o en para las explicaciones, o borrado / Detail with lang=es or en for explanations, or deletion |
| GET | /analyses/{id}/report?format=pdf&lang=en | pdf, json · es, en |
| GET, POST | /analyses/{id}/enrich?provider=ollama | Vista previa y confirmación / Preview and confirmation |
| GET | /stats?start=0 | UTC Unix · solo el navegador actual / current browser only |

Al enviar el primer archivo o ejemplo, conserva la cookie HttpOnly y SameSite Strict para las siguientes peticiones. El servidor usa su resumen para limitar el historial, los informes y el borrado. Cada POST renueva la cookie durante 30 días. La retención de resultados se aplica por separado. Quien comparta perfil de navegador compartirá el acceso. La API local excluye las rutas de alta, usuarios, permisos compartidos y administración. No se asignan al primer visitante resultados de cuentas anteriores.

Keep the HttpOnly, SameSite Strict cookie from the first upload or example for subsequent requests. The server uses its digest to scope history, exports and deletion. Each POST renews the cookie for 30 days. Result retention is independent. A shared browser profile shares access. The local API excludes setup, users, sharing and administration endpoints. Visitors never inherit results from previous accounts.

Estados / States · `queued → running → completed / partial / failed`. Un fallo deja nivel y puntos a null. Borrar cancela eliminando la fila. Failure leaves level and score null. Deletion cancels by removing the row.

Con el motor `0.2.1`, la ausencia de cuerpo legible añade `no_body` a `coverage`. Cuando tampoco hay señales puntuables, el estado es `partial`, el nivel es `unassessed` y la puntuación es `null`. Puedes consultar el informe y filtrar con `level=unassessed`. Las señales observadas, por ejemplo en las cabeceras, conservan sus puntos. La búsqueda por asunto admite diferencias de mayúsculas y tildes.

With engine `0.2.1`, a missing or unreadable body adds `no_body` to `coverage`. If no scoring rule fires, the status is `partial`, the level is `unassessed` and the score is `null`. Reports remain available and you can filter by `level=unassessed`. Observed signals, such as a header mismatch, retain their points. Subject search ignores case and diacritics.

## Vista de lectura / Reading pane

El procesador sin red selecciona las partes MIME del cuerpo y transforma su contenido en fragmentos de texto con formato limitado. El navegador los muestra mediante componentes propios. No se inserta HTML del mensaje. Se omiten recursos, estilos y controles activos. La cabecera muestra lo declarado por el correo, incluso cuando discrepa de los datos de autenticación.

La respuesta de detalle del propietario admite un campo opcional `preview`. El proceso único de la API mantiene hasta 32 vistas en memoria y deja de servir cada una a los 15 minutos. El borrado, un reinicio o la expulsión por capacidad pueden retirarla antes. El navegador también retira el cuerpo al vencer el plazo indicado en `preview_ttl` y revisa ese plazo al volver a la pestaña. Una captura o una copia manual pueden sobrevivir al borrado. El historial conserva los resultados habituales. La vista se excluye de SQLite, los informes y las integraciones. Límite de 16 000 caracteres por versión y 400 fragmentos con formato. Si el mensaje es complejo, la vista puede acortarse u omitirse.

The offline worker selects MIME body parts and converts content into limited text fragments rendered by local components. Message HTML, resources, styles and active controls never enter the page. Displayed headers are claims made by the message.

Owner detail responses can include an optional `preview` field. The single API process holds up to 32 previews in memory. Each stops being served after 15 minutes or earlier on deletion, restart or eviction. The UI clears the body when `preview_ttl` expires and checks the deadline when returning to the tab. Screenshots or manual copies can outlive deletion. History retains regular results. SQLite, reports and integrations exclude the preview. Limits are 16,000 characters per version and 400 formatted fragments. Complex mail may have a shortened or unavailable view.

En los enlaces web interpretables, el fragmento de lectura incluye `target` con el nombre de host neutralizado. Pulsa la lupa o usa Intro para mostrarlo y Escape para cerrarlo con el foco en el botón. El inspector omite usuario, contraseña, puerto, ruta, parámetros y fragmento. No resuelve DNS ni sigue redirecciones. En un enlace de imagen sin texto, la regla `LABEL_TARGET` también compara el dominio del texto alternativo con el del destino. La vista ampliada mantiene los límites de longitud.

For supported web links, the reading fragment includes a defanged hostname in `target`. Select the magnifying glass or press Enter to inspect it. Press Escape while focused on the button to close it. The inspector omits credentials, ports, paths, queries and fragments. It performs no DNS lookup and follows no redirects. When a linked image has no link text, `LABEL_TARGET` also compares a domain in its alt text with the destination domain. Expanding the message keeps the same preview length limits.

## v2

| ID | Puntos / Points | Señal / Signal |
|---|---:|---|
| REPLY_DOMAIN | 15 | Dominio de respuesta distinto / Reply domain differs |
| LABEL_TARGET | 35 | Etiqueta y destino discordantes / Link label mismatch |
| TYPE_CONFLICT | 20 | Firma contradictoria para PNG / Conflicting PNG signature |
| LOOKALIKE | 20 | Similitud con marca configurada / Configured brand similarity |
| PRESSURE | 10 | Urgencia y solicitud sensible / Urgent sensitive request |
| QR_DOMAIN | 15 | QR y etiqueta CID discordantes / QR and CID label mismatch |
| PASSWORD_FIELD | 55 | Campo de contraseña en HTML, incluso deshabilitado / HTML password field, even when disabled |
| ACTIVE_ATTACHMENT | 30 | Extensión de riesgo / Potentially active extension |
| DOUBLE_EXTENSION | 25 | Extensión de documento o imagen antes de la de riesgo / Decoy extension before a risky suffix |
| DISPLAY_DOMAIN | 25 | Dirección en el nombre visible con otro dominio / Display name contains a different email domain |
| USERINFO_LINK | 30 | Datos de usuario en el enlace / User information in URL |
| IP_LINK | 15 | Destino de red expresado como IP / Literal IP destination |
| SENDER_SUBDOMAIN | 35 | Dominio del remitente incrustado en otro dominio / Sender domain embedded in another hostname |

Una suma por regla, máximo 100. Bajo 0–24, medio 25–49, alto 50–79, crítico 80–100. Heurística sin calibración probabilística. Configura `BRANDS` en worker con dominios separados por comas. La similitud de texto no cubre todos los homógrafos. Los MSG se marcan parciales. Se omiten RTF y adjuntos incrustados complejos. [RFC 8601](https://www.rfc-editor.org/rfc/rfc8601) explica los límites de confianza. No se verifican firmas ni DNS.

Count each rule once, capped at 100. Low 0–24, medium 25–49, high 50–79, critical 80–100. This heuristic has no probability calibration. Set worker `BRANDS` to comma-separated domains. String similarity misses some homoglyphs. MSG is partial. RTF and complex embedded objects are omitted. See RFC 8601 above for trust boundaries. Signatures and DNS are not verified.

La v2 revisa las dos alternativas MIME, HTML adjunto, cabeceras de mensajes adjuntos y códigos QR en imágenes compatibles. Cada mensaje reenviado como adjunto se compara con su propio remitente. El apartado de autenticación corresponde al mensaje exterior. Un PDF identificado por firma, un archivo comprimido o una invitación de calendario pueden tener cobertura parcial. El motor no conoce las intenciones del remitente. Una plataforma legítima puede cambiar la dirección de respuesta.

Version 2 checks both MIME alternatives, attached HTML, headers of attached emails and QR codes in supported images. Each attached email is compared with its own sender. Authentication refers to the outer message. Signature-identified PDFs, archives or calendar invitations may have partial coverage. Sender intent is unknown. A legitimate platform may change the reply address.

## Integraciones / Integrations

Ollama y n8n se han probado con dobles. En una red privada aislada, el operador puede configurar en api `PG_ENABLE_OLLAMA=1` y `PG_OLLAMA_MODEL` con un modelo ya instalado en ollama o `PG_ENABLE_N8N=1` con una clave montada en /run/secrets/n8n de al menos 32 bytes. El receptor de /webhook/phishguard debe validar X-Signature sobre el cuerpo original con HMAC-SHA256, tiempo ±60 s e ID único persistente. El ejemplo ReplayGuard solo conserva IDs en memoria. No hay servicios externos habilitados.

Ollama and n8n were tested with doubles. On a private isolated network the operator can set the api variables above for a preinstalled model on ollama or mount a secret of at least 32 bytes for n8n. The webhook receiver must check HMAC-SHA256 over raw bytes, a ±60 s window and a persistent unique ID. ReplayGuard is an in-memory example. No external service is enabled.

VirusTotal e IA externa solo tienen contrato simulado. AbuseIPDB, URLhaus, PhishTank, Safe Browsing, OTX, RDAP y DNS no están disponibles. Requieren revisar divulgación, cuotas y condiciones antes de implementar transporte. VirusTotal and external AI have mock contracts only. The other listed providers are unavailable pending privacy, quota and terms review.

## Pruebas y copia / Tests and backup

```sh
uv sync --frozen
uv run python -m pytest -q
uv run ruff check backend processor tests scoring.py
npm --prefix frontend ci
npm --prefix frontend run build
docker compose exec api python -m backend.backup /data/local.db /data/copy.db
docker compose exec api python -m backend.backup /data/copy.db /data/restored-test.db
```

Para Playwright usa un proyecto vacío phishguardqa con Chrome y ejecuta `npm --prefix frontend test`. Las capturas de las pruebas locales se guardan bajo `frontend/test-results`. La copia comprueba integridad, elimina sesiones y códigos e interrumpe trabajos pendientes. Rechaza destinos existentes. Para restaurar, copia el archivo comprobado a un volumen nuevo como local.db antes de arrancar la API. Protege las copias fuera del volumen.

For Playwright use an empty phishguardqa project with Chrome and run the test command above. Local screenshots go under `frontend/test-results`. Backup checks integrity, drops sessions and setup codes, and interrupts pending jobs. Existing targets are refused. Restore a verified file as local.db on a fresh volume before API startup. Secure off-volume copies.
