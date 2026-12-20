# STRIDE

| Riesgo / Risk | Control | Residual |
|---|---|---|
| S · Suplantación / Spoofing | Cookie aleatoria HttpOnly, SameSite Strict / Random HttpOnly cookie | Acceso compartido en el mismo perfil / Shared browser profile grants access |
| T · Alteración / Tampering | SHA-256, ID opaco, resultado condicional / Conditional commit | Un procesador comprometido puede falsificar observaciones / Compromised worker may forge observations |
| R · Repudio / Repudiation | Identificador por análisis / Per-analysis ID | Sin identidad personal verificada / No verified personal identity |
| I · Divulgación / Disclosure | Permisos por objeto, sin acceso web directo al volumen / Per-object checks, private volume | Asunto, hashes, dominios y copias sensibles / Sensitive subjects, hashes, domains and backups |
| D · Agotamiento / DoS | 10 MiB, 50 partes / parts, depth 8, 20 MiB decoded, 12 MP, 30 s, 8 jobs | El parser MIME construye el árbol antes del recuento / MIME tree allocated before counting |
| E · Privilegios / Elevation | Sin root ni capacidades, worker sin red / Non-root, no capabilities, worker offline | Kernel compartido / Shared kernel |

Los ficheros llegan a Nginx y FastAPI antes de publicarse en el volumen temporal con nombre aleatorio. Los resultados validados pasan a SQLite. React presenta texto y ReportLab dibuja cadenas sin HTML activo. La eliminación lógica no alcanza copias, descargas o bloques antiguos de WAL. Los conectores locales usan HTTP privado y requieren aislamiento de red. No expongas el puerto al exterior.

Files reach Nginx and FastAPI before publication under random names in temporary storage. Validated results go to SQLite. React renders text and ReportLab draws strings without active HTML. Logical deletion cannot remove backups, downloads or old WAL blocks. Private HTTP connectors require network isolation. Keep the port local.

La vista de lectura puede mostrar datos personales. Solo el propietario recibe sus fragmentos de texto durante un máximo de 15 minutos desde el proceso de la API. La vista se retira al caducar. El navegador y las capturas del usuario quedan fuera del control de borrado del servidor. No compartas el perfil del navegador. La lectura no incluye imágenes, enlaces activos ni HTML del remitente.

The preview may show personal data. Only the owner can retrieve its text fragments for up to 15 minutes from API memory. The UI removes expired previews. Browser copies and screenshots are outside the server's control. Keep the browser profile private. The reading pane excludes images, active links and sender HTML.

La lupa muestra el host declarado por un enlace web como texto inerte. El nombre puede incluir subdominios identificativos. No revela el destino final de una redirección. Un resultado sin evaluar indica que faltan datos para calcular el riesgo.

The magnifying glass displays the web link's declared host as inert text. It may contain identifying subdomains. The inspector cannot determine the end of a redirect chain. An unassessed result indicates insufficient data to estimate risk.

El analizador de PDF lee texto, enlaces declarados y códigos QR en imágenes compatibles. El OCR local solo recibe píxeles de imágenes seleccionadas. No se ejecutan acciones del documento. Puede pasar por alto instrucciones en imágenes o páginas fuera del límite. Las URL se envían en el cuerpo de la petición local. El CSV omite rutas y parámetros, neutraliza los dominios y protege las celdas que podrían interpretarse como fórmulas. Revisa los subdominios y hashes antes de compartirlo.

The PDF analyzer reads text, declared links and QR codes in supported images. Local OCR receives only pixels from selected images. Document actions are never executed. It may miss instructions in images or pages beyond the limit. URLs travel in the local request body. CSV exports omit paths and query strings, defang domains and escape potential spreadsheet formulas. Review subdomains and hashes before sharing.

[OWASP File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [Pruebas / Tests](../../tests)
