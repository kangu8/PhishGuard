# Cambios / Changes

## 0.4.0 · En desarrollo / Unreleased

- Seis reglas nuevas para detectar indicios de suplantación, peticiones de dinero y datos de tarjeta o accesos sin cifrar. El lector resalta las señales y compara dominios.
- Análisis local de URL y PDF, lotes de hasta ocho archivos, exportación CSV y estadísticas de 7 o 30 días. Nuevo ejemplo «Cuenta suspendida». Se retiran los adaptadores sin transporte.
- Six new rules flag signs of impersonation, financial requests, requests for card details and unencrypted sign-ins. The reader highlights findings and compares domains.
- Offline URL and PDF checks, batches of up to eight files, CSV export and 7 or 30 day statistics. New “Account suspended” example. Removed adapters without a transport implementation.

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
