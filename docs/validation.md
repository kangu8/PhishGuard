# Validación / Validation

| Prueba / Check | Evidencia / Evidence |
| --- | --- |
| Python 3.12 | `uv run python -m pytest -q` · 141 pruebas / tests |
| Lint | `uv run ruff check backend processor tests scoring.py` |
| Navegación / Navigation | `node --test frontend/unit.mjs` · Node 24 |
| TypeScript + Vite | `npm --prefix frontend run build` |
| Playwright | [Recorrido / Workflow](../frontend/demo.spec.cjs) · [Inicio / Startup](../frontend/startup.spec.cjs) |
| v4 · Enlace reescrito / Rewritten link | [Escritorio / Desktop](assets/wrapped-1440.png) · [Móvil / Mobile](assets/wrapped-390.png) |
| v4 · URL, PDF, lotes y estadísticas / URL, PDF, batch and statistics | [URL](assets/url-result.png) · [PDF](assets/pdf-mobile.png) · [Lote / Batch](assets/batch-mobile.png) · [Estadísticas / Statistics](assets/statistics.png) |
| 1440 × 900 | [Carga / Upload](assets/upload.png) · [Detalle / Detail](assets/detail.png) · [English](assets/detail-en.png) · [Cobertura parcial / Partial coverage](assets/partial.png) · [Enlace / Link](assets/overview.png) · [Imagen bloqueada / Blocked image](assets/qr-reader.png) |
| 1024 × 768 | [Historial / History](assets/history.png) |
| 390 × 844 | [Inicio / Upload](assets/mobile-upload.png) · [Historial / History](assets/mobile-history.png) · [Resultado / Result](assets/mobile.png) · [Estadísticas / Statistics](assets/stats-mobile.png) |
| 320 × 700 | [Mensaje largo / Long message](assets/long-message.png) · [Sin evaluar / Unassessed](assets/unassessed.png) |
| 200% CSS | [Zoom](assets/zoom.png) · [PDF ES](assets/demo.pdf) · [PDF EN](assets/demo-en.pdf) |
| 720 × 450 | [Vista compacta / Compact view](assets/compact.png) |

**ES** · Las imágenes muestran datos sintéticos. Playwright bloquea solicitudes fuera del origen, comprueba los resultados, cambia idioma y tema, descarga ambos informes y elimina un análisis. El ancho compacto aproxima el espacio disponible al ampliar una ventana de escritorio. No reproduce todas las combinaciones de zoom y lector de pantalla. Se corrigieron los filtros tras detectar desbordamiento en Chromium. Una prueba local con antivirus que inyectaba un script externo falló correctamente. Repetir con Chromium aislado permite comprobar el tráfico de la aplicación sin modificar las protecciones del anfitrión.

**EN** · Screenshots contain synthetic data. Playwright blocks cross-origin requests, checks scores, switches language and theme, downloads both reports and deletes an analysis. The compact width approximates a zoomed desktop viewport. It does not cover every zoom or screen reader combination. Filters were corrected after Chromium detected overflow. A host antivirus injected an external script and correctly failed the offline test. Isolated Chromium lets us check application traffic without changing host protections.

## Casos sintéticos / Synthetic cases

Las capturas, los PDF y el [recorrido animado](assets/demo.gif) corresponden a la versión 0.4.0. Una prueba de compatibilidad comprueba que al consultar un análisis v2 o exportarlo a JSON se conserva el resultado original.

The screenshots, PDFs and [animated walkthrough](assets/demo.gif) show version 0.4.0. A compatibility test checks that reading a saved v2 analysis or exporting it to JSON preserves the original result.

### Comparación sintética / Synthetic comparison

Desde la raíz, ejecuta `uv run python -m pytest -q tests/test_analysis_v4.py`. Para imprimir los recuentos en PowerShell usa `$env:PYTHONPATH="." ; uv run python tests/benchmark.py`. En Linux y macOS usa `PYTHONPATH=. uv run python tests/benchmark.py`.

Run the above commands from the project root. The [evaluation script](../tests/benchmark.py) uses a fixed threshold of 50 points. Positive means a high or critical result. Each set contains equal numbers of positive and negative scenarios.

| Conjunto / Set | Versión | Aciertos de riesgo / TP | Controles correctos / TN | Falsas alarmas / FP | Omisiones / FN |
| --- | --- | ---: | ---: | ---: | ---: |
| Desarrollo / Development | v3 | 7 | 15 | 0 | 8 |
| Desarrollo / Development | v4 | 15 | 15 | 0 | 0 |
| Validación / Validation | v3 | 1 | 9 | 1 | 9 |
| Validación / Validation | v4 | 7 | 9 | 1 | 3 |

El umbral de riesgo alto es 50. Los 30 casos de desarrollo ayudaron a ajustar las reglas. Otros 20 se redactaron después y se ejecutaron contra los dos motores. En ellos v4 omitió tres casos, entre ellos un cambio de pago indirecto y un enlace cuya etiqueta discrepaba del destino pero solo sumó 35 puntos. Ambos motores marcaron un acceso externo legítimo al caducar la contraseña. La comparación es interna y sintética. No estima el rendimiento en buzones reales.

The 30 development cases informed the rules. Another 20 were written afterwards and evaluated with both engines. In the latter group v4 missed three cases, including an indirect payment change and a link mismatch worth only 35 points. Both versions flagged a legitimate external sign-in after password expiry. This internal synthetic comparison does not estimate real-world performance.

La [batería de contexto EML](../tests/test_mail_context.py) genera mensajes en memoria y utiliza el mismo analizador que la carga de archivos. Comprueba HTML de tablas, MIME anidado, codificaciones, enlaces reescritos, solicitudes sensibles, cambios de pago, avisos legítimos, privacidad y límites. Las conexiones y consultas DNS se bloquean durante las pruebas. Las expectativas fijan la combinación de reglas y la puntuación.

The [EML context suite](../tests/test_mail_context.py) generates messages in memory and runs them through the upload analyzer. Cases include HTML tables, nested MIME, transfer encodings, rewritten links, sensitive requests, changed payment instructions, legitimate notices, privacy and limits. Tests block connections and DNS queries and check the exact rules and scores.

[Resultados esperados / Expected results](../tests/fixtures/synthetic/expected.json) · [Pruebas adicionales / Additional tests](../tests/test_signals.py)

| EML | Puntos / Points | Evidencia / Evidence |
| --- | ---: | --- |
| 01-control | 0 | Control |
| 02-reply | 15 | Reply-To |
| 03-link | 50 | Reply-To + etiqueta / label |
| 04-form | 95 | Nombre, respuesta y campo HTML deshabilitado / Display name, reply domain and disabled HTML field |
| 05-filename | 55 | Texto inerte con doble extensión / Inert text with a double extension |
| 06-calendar | 0 | Control de calendario con cobertura parcial / Calendar control with partial coverage |
| 07-qr | 50 | QR, etiqueta y dominio / QR, label and domain |
| 08-account | 55 | Acceso externo y suspensión / External sign-in and suspension |

Las [pruebas del lector](../tests/test_preview.py) cubren dominios internacionales, direcciones IPv6, imágenes con enlaces y redacción de parámetros. Los [casos de cobertura](../tests/test_direct.py) incluyen mensajes vacíos, cifrados y de texto oculto. Los resultados sintéticos no miden la precisión sobre correo real.

[Reader tests](../tests/test_preview.py) cover internationalized domains, IPv6 addresses, linked images and query redaction. [Coverage tests](../tests/test_direct.py) include empty, encrypted and hidden-text messages. Synthetic results do not measure accuracy on real mail.

## Seguridad / Security

[CI](../.github/workflows/ci.yml) · Gitleaks revisa el historial, Semgrep aplica p/python y Trivy revisa archivos e imágenes. Bandit señala B404 y B603 por el subproceso. El intérprete y el módulo son fijos, el nombre se valida y no se usa shell. Se revisan alertas altas y críticas sin omitir paquetes sin parche. Actualiza los bloqueos con uv y npm y reconstruye desde imágenes recientes antes de una versión.

Gitleaks checks history, Semgrep runs p/python, and Trivy checks files and images. Bandit flags B404 and B603 for the worker subprocess. The interpreter and module are fixed, filenames are validated and there is no shell. High and critical findings include unfixed packages. Refresh uv and npm locks and rebuild from recent images before a release.
