# Cambios / Changes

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
