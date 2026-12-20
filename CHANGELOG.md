# Cambios / Changes

## 0.5.0 · En desarrollo / Unreleased

### Castellano

- El procesador lee capturas y códigos QR en PNG, JPG y WebP. También intenta leer páginas escaneadas de PDF compatibles. El OCR se ejecuta sin conexión en castellano e inglés.
- El motor v5 reúne 30 reglas, amplía la detección de peticiones de credenciales y cambios de beneficiario y distingue accesos ocultos, caracteres invisibles y discrepancias entre tres dominios.
- El lector salta a la evidencia y destaca caracteres distintos. El informe PDF resume el riesgo, la acción recomendada y los límites.
- El historial permite valorar resultados, localizar duplicados y destinos compartidos y exportar o borrar una selección. La migración 002 conserva las puntuaciones anteriores.
- Windows dispone de un lanzador. La integración continua genera el ZIP desde el commit comprobado y verifica su SHA-256.

### English

- The offline worker reads screenshots and QR codes in PNG, JPG and WebP files. Spanish and English OCR also runs on supported scanned PDF pages.
- The v5 engine has 30 rules. Improved credential and payment requests detection includes changes of beneficiary. New signals cover hidden sign-ins, invisible characters and discrepancies across three domains.
- The reader locates evidence and marks differing characters. PDF reports summarize risks, recommended action and limitations.
- History supports private reviews, duplicates, shared destinations and bulk export or deletion. Migration 002 preserves previous scores.
- Windows gets a launcher. CI builds a ZIP from the checked commit and verifies its SHA-256 digest.

## v0.4.0 · 2026-12-19

### Castellano

- Puedes analizar una URL sin abrirla y seleccionar hasta ocho archivos EML, MSG o PDF por lote. El análisis de PDF es parcial y cubre texto, enlaces y códigos QR en imágenes compatibles. No incluye OCR.
- Seis reglas nuevas elevan el total a 27. Buscan indicios de suplantación de marca, solicitudes de datos de tarjeta o códigos de regalo, transferencias urgentes y confidenciales y accesos por HTTP.
- El lector destaca fragmentos sospechosos y permite comparar dominios. Prueba la lupa con el nuevo ejemplo «Cuenta suspendida».
- El historial muestra estadísticas de 7 o 30 días. Cada resultado permite exportar los indicadores en CSV sin rutas ni parámetros de URL.
- Se retiran las integraciones experimentales sin conexión disponible. Ollama y n8n siguen siendo opcionales y están desactivados por defecto.

**Actualización desde v0.3.0.** Haz una copia del volumen y conserva el nombre del proyecto de Compose. Los resultados guardados mantienen su puntuación. Para aplicar las reglas nuevas, vuelve a cargar el original.

### English

- Check a URL without visiting it or select up to eight EML, MSG or PDF files per batch. PDF coverage is partial and includes text, links and QR codes in supported images. OCR is not included.
- Six new rules bring the total to 27. They flag possible brand impersonation, requests for card details or gift card codes, urgent confidential transfers and sign-ins over HTTP.
- The reader highlights suspicious passages and lets you compare domains. Try the magnifying glass in the new “Account suspended” example.
- History now shows statistics for 7 or 30 days. Each result offers a CSV export of indicators with URL paths and query strings removed.
- Removed experimental integrations that had no working connection. Ollama and n8n remain optional and disabled by default.

**Upgrading from v0.3.0.** Back up your volume and keep the same Compose project name. Saved scans retain their scores. Upload the original file again to apply the new rules.

## v0.3.0 · 2026-12-19

### Castellano

- Ocho reglas nuevas elevan el total a 21. Detectan peticiones de credenciales, cambios de cuenta bancaria, accesos externos, amenazas de bloqueo, dominios parecidos, mezcla de alfabetos, formularios sensibles y redirecciones HTML.
- El lector muestra el intermediario y el destino incluido en enlaces compatibles de Microsoft Safe Links y Google. El procesador extrae ambos del mensaje sin conectarse a esos servicios.
- El motor analiza archivos EML adjuntos con su propio remitente, reconoce HTML mal etiquetado y tiene en cuenta las frases partidas entre líneas en castellano e inglés.
- El historial y los informes ocultan códigos numéricos reconocibles en el asunto. Los análisis anteriores conservan la versión y los puntos originales.

**Actualización desde v0.2.0.** Conserva el nombre del proyecto de Compose y haz una copia del volumen antes de reconstruir los contenedores. Para aplicar las reglas v3 a un análisis anterior, vuelve a cargar el archivo original.

### English

- Eight new rules bring the total to 21. They flag requests for credentials, changes to bank details, external sign-in links, lockout warnings, lookalike domains, mixed alphabets, sensitive forms and HTML redirects.
- The reader shows the intermediary and the embedded destination for supported Microsoft Safe Links and Google URLs. The worker extracts both from the message without contacting those services.
- The engine checks attached EML files against their own sender, recognizes mislabeled HTML and considers line breaks in Spanish and English text.
- History and reports mask recognizable numeric codes in the subject. Previous scans retain their original version and score.

**Upgrading from v0.2.0.** Keep the same Compose project name and back up your volume before rebuilding the containers. Upload the original file again to apply the v3 rules to an earlier scan.

## v0.2.0 · 2026-12-18

### Castellano

- Acceso directo al análisis local con cuatro ejemplos integrados. El historial se separa por perfil de navegador y permite buscar sin tildes.
- Vista protegida de archivos y ejemplos durante un máximo de 15 minutos. Permite desplegar cabeceras, ampliar el mensaje, alternar entre formato y texto plano e inspeccionar el destino de enlaces sin visitarlos.
- Trece reglas v2 con explicaciones en la interfaz, el PDF y el JSON. El motor 0.2.1 compara dominios en el texto alternativo de imágenes enlazadas y analiza cada mensaje adjunto con su propio remitente.
- Aviso de cobertura parcial junto al riesgo. Si falta un cuerpo legible y ninguna regla aporta evidencia, se muestra «Sin evaluar». Se pueden reintentar consultas interrumpidas y eliminar análisis fallidos.

**Actualización desde v0.1.0.** Conserva una copia del volumen antes de actualizar. Las cuentas anteriores dejan de usarse en la interfaz local. Sus resultados permanecen separados del nuevo historial.

### English

- Direct local scanning with four built-in examples. Each browser profile has its own history with accent-insensitive search.
- Protected previews for uploads and examples last up to 15 minutes. Expand headers and long messages, switch between formatting and plain text, and inspect link destinations without visiting them.
- Thirteen v2 rules with explanations in the interface, PDF and JSON. Engine 0.2.1 checks domains in linked image alt text and evaluates attached messages using each message’s own sender.
- Coverage warnings alongside risk. If the body is unreadable and no scoring rule fires, the result is “Unassessed”. Users can retry interrupted requests and delete failed scans.

**Upgrading from v0.1.0.** Back up the data volume before upgrading. The local interface retires the previous accounts. Their results stay separate from the new browser history.

## v0.1.0

- Análisis local de correo, seis reglas v1 y evidencias exportables.
- Sesiones, permisos por análisis, retención y panel bilingüe.
- Local mail analysis, six v1 rules and exportable evidence.
- Sessions, per-analysis permissions, retention and bilingual dashboard.
