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
| POST | /examples/{key} | form, qr, filename, calendar, account → 202 + Location |
| POST | /analyses | multipart file · EML, MSG, PDF, PNG, JPEG, WebP → 202 + Location |
| POST | /links | JSON `{"url":"https://lab.example/"}` → 202 + Location |
| GET | /analyses | q, start, end, status, level, format, review, campaign, page · 20 por página / per page |
| GET, DELETE | /analyses/{id} | Detalle con lang=es o en para las explicaciones, o borrado / Detail with lang=es or en for explanations, or deletion |
| GET | /analyses/{id}/report?format=pdf&lang=en | pdf, json · es, en · csv (IOC) |
| GET, POST | /analyses/{id}/enrich?provider=ollama | Vista previa y confirmación / Preview and confirmation |
| PUT | /analyses/{id}/review | JSON `{"label":"fraud"}` · legitimate, suspicious, fraud, "" |
| POST | /selection/export, /selection/delete | JSON `{"ids":["…"]}` · 1–20 |
| GET | /stats?start=0 | UTC Unix · solo el navegador actual / current browser only |

Al enviar el primer archivo o ejemplo, conserva la cookie HttpOnly y SameSite Strict para las siguientes peticiones. El servidor usa su resumen para limitar el historial, los informes y el borrado. Cada POST renueva la cookie durante 30 días. La retención de resultados se aplica por separado. Quien comparta perfil de navegador compartirá el acceso. La API local excluye las rutas de alta, usuarios, permisos compartidos y administración. No se asignan al primer visitante resultados de cuentas anteriores.

Keep the HttpOnly, SameSite Strict cookie from the first upload or example for subsequent requests. The server uses its digest to scope history, exports and deletion. Each POST renews the cookie for 30 days. Result retention is independent. A shared browser profile shares access. The local API excludes setup, users, sharing and administration endpoints. Visitors never inherit results from previous accounts.

Estados / States · `queued → running → completed / partial / failed`. Un fallo deja nivel y puntos a null. Borrar cancela eliminando la fila. Failure leaves level and score null. Deletion cancels by removing the row.

Desde la versión `0.2.1` del motor, la ausencia de cuerpo legible añade `no_body` a `coverage`. Cuando tampoco hay señales puntuables, el estado es `partial`, el nivel es `unassessed` y la puntuación es `null`. Puedes consultar el informe y filtrar con `level=unassessed`. Las señales observadas, por ejemplo en las cabeceras, conservan sus puntos. La búsqueda por asunto admite diferencias de mayúsculas y tildes.

Since engine version `0.2.1`, a missing or unreadable body adds `no_body` to `coverage`. If no scoring rule fires, the status is `partial`, the level is `unassessed` and the score is `null`. Reports remain available and you can filter by `level=unassessed`. Observed signals, such as a header mismatch, retain their points. Subject search ignores case and diacritics.

## Vista de lectura / Reading pane

El procesador sin red selecciona las partes MIME del cuerpo y transforma su contenido en fragmentos de texto con formato limitado. El navegador los muestra mediante componentes propios. No se inserta HTML del mensaje. Se omiten recursos, estilos y controles activos. La cabecera muestra lo declarado por el correo, incluso cuando discrepa de los datos de autenticación.

La respuesta de detalle del propietario admite un campo opcional `preview`. El proceso único de la API mantiene hasta 32 vistas en memoria y deja de servir cada una a los 15 minutos. El borrado, un reinicio o la expulsión por capacidad pueden retirarla antes. El navegador también retira el cuerpo al vencer el plazo indicado en `preview_ttl` y revisa ese plazo al volver a la pestaña. Una captura o una copia manual pueden sobrevivir al borrado. El historial conserva los resultados habituales. La vista se excluye de SQLite, los informes y las integraciones. Límite de 16 000 caracteres por versión y 400 fragmentos con formato. Si el mensaje es complejo, la vista puede acortarse u omitirse.

The offline worker selects MIME body parts and converts content into limited text fragments rendered by local components. Message HTML, resources, styles and active controls never enter the page. Displayed headers are claims made by the message.

Owner detail responses can include an optional `preview` field. The single API process holds up to 32 previews in memory. Each stops being served after 15 minutes or earlier on deletion, restart or eviction. The UI clears the body when `preview_ttl` expires and checks the deadline when returning to the tab. Screenshots or manual copies can outlive deletion. History retains regular results. SQLite, reports and integrations exclude the preview. Limits are 16,000 characters per version and 400 formatted fragments. Complex mail may have a shortened or unavailable view.

En los enlaces web interpretables, el fragmento de lectura incluye `target` con el nombre de host neutralizado. Pulsa la lupa o usa Intro para mostrarlo y Escape para cerrarlo con el foco en el botón. El inspector omite usuario, contraseña, puerto, ruta, parámetros y fragmento. No resuelve DNS ni sigue redirecciones. En un enlace de imagen sin texto, la regla `LABEL_TARGET` también compara el dominio del texto alternativo con el del destino. La vista ampliada mantiene los límites de longitud.

For supported web links, the reading fragment includes a defanged hostname in `target`. Select the magnifying glass or press Enter to inspect it. Press Escape while focused on the button to close it. The inspector omits credentials, ports, paths, queries and fragments. It performs no DNS lookup and follows no redirects. When a linked image has no link text, `LABEL_TARGET` also compares a domain in its alt text with the destination domain. Expanding the message keeps the same preview length limits.

## v5

La versión 0.5.0 mantiene los pesos de las 27 reglas anteriores y añade tres combinaciones. Un enlace con una URL completa como etiqueta suma 15 puntos adicionales cuando remitente, etiqueta y destino tienen tres dominios distintos. Un acceso externo oculto en HTML añade 25. Las marcas invisibles en el servidor suman 20. Se amplían las peticiones de credenciales y los cambios de beneficiario. Un aviso rutinario de caducidad de contraseña con un botón genérico de inicio de sesión, sin indicación de urgencia, conserva el aviso de acceso externo sin sumar automáticamente bloqueo.

Version 0.5.0 keeps all 27 previous weights and adds three signals. A full URL as a link label adds 15 points when the sender, label and target use three different domains. A hidden external sign-in adds 25. Invisible host characters add 20. The engine recognizes additional credential requests and beneficiary changes. A routine password expiry notice with a generic sign-in button and no urgency retains the external access finding without automatically adding lockout points.

La [lista de referencia](../processor/identity.py) incluye 15 marcas y organismos. Se comparan variantes visuales y alfabetos. Los dominios regionales, proveedores externos y comunicaciones de formación pueden producir falsos positivos. Una coincidencia de dominio no demuestra autenticidad. Las cabeceras SPF, DKIM y DMARC son declaraciones sin verificar. La interfaz señala discrepancias entre resultados de un mismo método. No influyen en la puntuación.

The [reference list](../processor/identity.py) includes 15 brands and public bodies. The engine compares visual variants and scripts. Regional domains, service providers and training material can produce false positives. A domain match does not establish authenticity. SPF, DKIM and DMARC headers contain unverified claims. The interface flags conflicting results for each method. These claims do not affect scoring.

### Capturas y páginas escaneadas / Screenshots and scanned pages

PNG, JPG y WebP admiten 5 MiB y 12 megapíxeles. En PDF se intenta leer texto de imágenes compatibles de al menos 40 000 píxeles en páginas con menos de 20 caracteres extraíbles. Tesseract recibe píxeles locales por entrada estándar. Se usan modelos de español e inglés con un máximo de cuatro lecturas, cinco segundos por imagen y un plazo conjunto de 15 segundos para OCR por trabajo. Se procesan hasta 16 000 caracteres por lectura. No se guarda la transcripción. Un documento escaneado puede contener texto ilegible, imágenes anidadas o varias capas que el motor no combine. La cobertura se indica como parcial.

PNG, JPEG and WebP files are limited to 5 MiB and 12 megapixels. PDF OCR targets supported images of at least 40,000 pixels on pages with fewer than 20 extractable characters. Tesseract receives local pixels over standard input. Spanish and English models process up to four images, with five seconds per image and a shared 15-second OCR deadline per job. Each read is limited to 16,000 characters. The transcript is not stored. Scans may have unreadable text, nested images or layers that the engine cannot combine. Coverage is partial.

### Historial / History

Las coincidencias exactas usan SHA-256. El filtro por destino agrupa correos con al menos 50 puntos y dos huellas distintas que comparten el primer destino detectado, con preferencia por el incluido en enlaces reescritos. Es una pista de posible campaña. No demuestra un origen común. La búsqueda admite dominios e IP con o sin neutralizar y fragmentos de hash desde ocho caracteres. Las valoraciones privadas se eliminan con el análisis. La selección opera sobre un máximo de 20 resultados del propietario y comprueba todos los permisos antes de borrar. La exportación conjunta devuelve JSON sin vistas temporales.

Exact matches use SHA-256. Shared destinations group emails scoring at least 50 with distinct hashes and the same first detected destination, preferring embedded targets from rewritten URLs. This is a lead for investigating a possible campaign, not proof of a shared origin. Search accepts plain and defanged domains or IPs and hash fragments of at least eight characters. Private labels disappear with their scan. Selection handles up to 20 results owned by the caller and checks the entire selection before deletion. Bulk JSON excludes temporary previews.

### Archivos, enlaces y exportación / Files, links and exports

- **ES** · El navegador envía hasta ocho archivos, uno por petición. Cada uno tiene un ID y un resultado propios. La cola admite ocho trabajos activos en total y devuelve 429 si se llena. El límite es de 10 MiB por EML o MSG y de 5 MiB por PDF independiente. El historial muestra el dominio neutralizado de una URL o una referencia corta al hash del PDF. El CSV agrupa indicadores por tipo, origen y valor, sin direcciones completas. El panel de estadísticas resume los últimos 7 o 30 días UTC del perfil, con independencia de los filtros del listado.
- **EN** · The browser submits up to eight files, one per request. Each has a separate ID and result. The queue accepts eight active jobs in total and returns 429 when full. EML and MSG files are limited to 10 MiB each and standalone PDFs to 5 MiB. History shows the defanged URL domain or a short PDF hash reference. CSV exports deduplicate indicators by type, source and value and omit full URLs. History statistics cover the profile’s last 7 or 30 UTC days independently of list filters.

El análisis de URL acepta HTTP y HTTPS, hasta 8192 caracteres. No visita la página ni comprueba su reputación. Para los PDF se inspeccionan hasta tres documentos por mensaje, de hasta 5 MiB cada uno. Por documento se leen hasta diez páginas, 30 000 caracteres y 100 anotaciones por página, y ocho imágenes rasterizadas compatibles con un presupuesto conjunto de 12 megapíxeles. La lectura usa los [límites de pypdf](https://pypdf.readthedocs.io/en/stable/user/security.html) en el proceso aislado. No se renderizan páginas ni se ejecutan acciones. La cobertura de URL y PDF es parcial. Un PDF ilegible sin señales deja el resultado sin evaluar.

URL checks accept HTTP and HTTPS up to 8,192 characters. They do not visit the page or check its reputation. Up to three PDFs per message are inspected, each at most 5 MiB. Each document is limited to ten pages, 30,000 characters and 100 annotations per page, and eight supported raster images totaling at most 12 megapixels. The isolated worker uses pypdf limits. It does not render pages or execute actions. URL and PDF coverage is partial. An unreadable PDF without scoring evidence leaves the result unassessed.

La vista temporal puede contener datos privados. En el asunto abreviado para historial e informes se ocultan secuencias de 4 a 10 dígitos, incluso con espacios o guiones, cuando van acompañadas de indicadores como «código», «OTP» o «PIN». Revisa el informe antes de compartirlo. Este filtro no anonimiza todos los datos personales.

The temporary preview may contain private data. In the shortened subject for history and reports, numbers of 4 to 10 digits, including spaces or hyphens, are masked when the subject includes markers such as “code”, “OTP” or “PIN”. Check reports before sharing. This filter cannot anonymize all personal data.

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
| SECRET_REPLY | 60 | Petición explícita de compartir una contraseña, credenciales, PIN o código / Explicit request to share a password, credentials, PIN or access code |
| PAYMENT_CHANGE | 50 | Instrucción de cambiar los datos bancarios de un pago / Instructions to change bank details for a payment |
| EXTERNAL_ACCOUNT | 30 | Enlace de acceso o verificación fuera del dominio del remitente / Sign-in or verification link outside the sender’s domain |
| ACCOUNT_THREAT | 25 | Acceso externo combinado con bloqueo, suspensión o caducidad / External sign-in paired with a lockout, suspension or expiry warning |
| SENDER_LOOKALIKE | 25 | Dominio de acceso externo a una edición del remitente / External sign-in domain one edit away from the sender’s domain |
| MIXED_SCRIPT | 25 | Al menos dos alfabetos entre latino, griego y cirílico en una misma etiqueta / A label mixes at least two of Latin, Greek and Cyrillic |
| EXTERNAL_FORM | 45 | Formulario con campos sensibles y destino externo al remitente / Sensitive form with a destination outside the sender’s domain |
| AUTO_REDIRECT | 25 | Redirección web mediante meta refresh en HTML / HTML meta refresh to a web destination |
| THIRD_DOMAIN | 15 | Tres dominios distintos / Three unrelated domains |
| HIDDEN_LOGIN | 25 | Acceso oculto en HTML / Hidden sign-in link |
| INVISIBLE_HOST | 20 | Caracteres invisibles en el servidor / Invisible characters in host |
| BRAND_SENDER | 25 | Marca en el nombre y dominio ajeno a la lista local / Brand display name with a domain outside the reference list |
| BRAND_DOMAIN | 35 | Dominio que reproduce una marca o una variante cercana / Domain with a brand name or similar spelling |
| GIFT_CODE | 60 | Comprar tarjetas regalo y compartir códigos / Buy gift cards and share codes |
| PRIVATE_TRANSFER | 55 | Transferencia urgente con indicaciones de secreto / Urgent transfer with secrecy instructions |
| INSECURE_ACCESS | 25 | Ruta de acceso reconocida sobre HTTP / Recognized sign-in path over HTTP |
| CARD_REPLY | 60 | Petición de datos de tarjeta por correo / Request for card details by email |

El motor 0.3.0 conserva los pesos de las trece reglas anteriores. Las reglas de texto buscan combinaciones en castellano e inglés y descartan negaciones frecuentes. La similitud con el remitente exige un enlace de acceso, el mismo sufijo y etiquetas de al menos seis caracteres ASCII. Admite una inserción, eliminación, sustitución o intercambio adyacente. Un servicio externo de inicio de sesión legítimo puede generar una señal. Los resultados antiguos conservan su versión original.

Engine 0.3.0 keeps the previous thirteen rule weights. Text rules match combinations in Spanish and English and exclude common negations. Sender similarity requires an account link, the same suffix and labels of at least six ASCII characters. It allows a single insertion, deletion, substitution or adjacent transposition. Legitimate external sign-in providers can trigger a finding. Historical results retain their original version.

La inspección de URL reconoce envoltorios HTTPS de [Microsoft Safe Links](https://learn.microsoft.com/en-us/defender-office-365/safe-links-about) y enlaces `/url` de Google con un destino explícito. Lee hasta dos niveles sin red y muestra el intermediario y el host incluido. Un parámetro ambiguo no sirve para reconstruir el destino. El motor limita el examen a 500 URL de hasta 8192 caracteres. No determina la última página de una cadena de redirecciones.

The URL inspector recognizes HTTPS wrappers from Microsoft Safe Links and Google `/url` links with an explicit destination. It reads up to two layers offline and displays the wrapper and embedded host. Ambiguous parameters are ignored. The engine examines up to 500 URLs of at most 8,192 characters each. It cannot determine the final page of a redirect chain.

Una suma por regla, máximo 100. Bajo 0–24, medio 25–49, alto 50–79, crítico 80–100. Heurística sin calibración probabilística. Configura `BRANDS` en worker con dominios separados por comas. La similitud de texto no cubre todos los homógrafos. Los MSG se marcan parciales. Se omiten RTF y adjuntos incrustados complejos. [RFC 8601](https://www.rfc-editor.org/rfc/rfc8601) explica los límites de confianza. No se verifican firmas ni DNS.

Count each rule once, capped at 100. Low 0–24, medium 25–49, high 50–79, critical 80–100. This heuristic has no probability calibration. Set worker `BRANDS` to comma-separated domains. String similarity misses some homoglyphs. MSG is partial. RTF and complex embedded objects are omitted. See RFC 8601 above for trust boundaries. Signatures and DNS are not verified.

El motor v5 revisa las alternativas MIME, HTML adjunto, mensajes adjuntos y códigos QR en imágenes compatibles. Reconoce también EML adjuntos como datos binarios y mensajes encapsulados en Base64. Cada mensaje adjunto se compara con su propio remitente. La autenticación corresponde al mensaje exterior. Un PDF identificado por firma, un archivo comprimido o una invitación de calendario pueden tener cobertura parcial. El motor no conoce las intenciones del remitente. Una plataforma legítima puede cambiar la dirección de respuesta.

Engine v5 checks MIME alternatives, attached HTML, attached messages and QR codes in supported images. It also recognizes attached EML files with binary content types and Base64-encoded nested messages. Each attached email is compared with its own sender. Authentication refers to the outer message. Signature-identified PDFs, archives or calendar invitations may have partial coverage. Sender intent is unknown. A legitimate platform may change the reply address.

## Integraciones / Integrations

Ollama y n8n se han probado con dobles. En una red privada aislada, el operador puede configurar en api `PG_ENABLE_OLLAMA=1` y `PG_OLLAMA_MODEL` con un modelo ya instalado en ollama o `PG_ENABLE_N8N=1` con una clave montada en /run/secrets/n8n de al menos 32 bytes. El receptor de /webhook/phishguard debe validar X-Signature sobre el cuerpo original con HMAC-SHA256, tiempo ±60 s e ID único persistente. El ejemplo ReplayGuard solo conserva IDs en memoria. No hay servicios externos habilitados.

Ollama and n8n were tested with doubles. On a private isolated network the operator can set the api variables above for a preinstalled model on ollama or mount a secret of at least 32 bytes for n8n. The webhook receiver must check HMAC-SHA256 over raw bytes, a ±60 s window and a persistent unique ID. ReplayGuard is an in-memory example. No external service is enabled.

La API solo admite los dos adaptadores locales indicados. No ofrece servicios externos de reputación. The API accepts only the two local adapters above. External reputation services are unavailable.

## Pruebas y copia / Tests and backup

```sh
uv sync --frozen
uv run python -m pytest -q
uv run ruff check backend processor tests scoring.py
uv run ruff format --check backend processor tests scoring.py
uv run bandit -r backend processor scoring.py -ll
npm --prefix frontend ci
npm --prefix frontend run test:unit
npm --prefix frontend run build
```

### Navegador / Browser

Usa una instancia de prueba con Chrome y el puerto 8080 libre. Los datos sintéticos permanecen en el volumen del proyecto después de detenerlo.

Use a test instance with Chrome and port 8080 available. The project volume retains synthetic results after shutdown.

```sh
docker compose -p phishguardqa up -d --build --wait
npm --prefix frontend test
docker compose -p phishguardqa down
```

### Copia local / Local backup

```sh
docker compose exec api python -m backend.backup /data/local.db /data/copy.db
docker compose exec api python -m backend.backup /data/copy.db /data/restored-test.db
```

La copia comprueba la integridad, elimina sesiones y códigos e interrumpe trabajos pendientes. Rechaza destinos existentes. Para restaurar, copia el archivo comprobado a un volumen nuevo como `local.db` antes de arrancar la API. Protege las copias fuera del volumen.

The backup checks integrity, drops sessions and setup codes, and interrupts pending jobs. Existing targets are refused. Restore a verified file as `local.db` on a fresh volume before API startup. Secure off-volume copies.
