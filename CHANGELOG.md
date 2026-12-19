# Cambios / Changes

## 0.3.0 · Sin publicar / Unreleased

- Motor v3 con ocho reglas nuevas para peticiones de códigos, cambios de cuenta bancaria, accesos externos, dominios parecidos, mezcla de alfabetos, formularios y redirecciones HTML. Comprobaciones de contexto en castellano e inglés.
- Lectura de mensajes EML encapsulados o adjuntos, detección de HTML con tipo incorrecto y vista de intermediario y destino incluido en enlaces reescritos. Se ocultan códigos numéricos identificables en el asunto persistente.
- Engine v3 adds eight rules covering requests for secrets, changed bank details, external sign-in, lookalike domains, mixed alphabets, forms and HTML redirects. Context checks support Spanish and English.
- Reads encapsulated or attached EML, detects mislabeled HTML and displays both the wrapper and the embedded host in supported rewritten links. Recognizable numeric codes are masked in stored subjects.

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
