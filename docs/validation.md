# Validación / Validation

| Prueba / Check | Evidencia / Evidence |
| --- | --- |
| Python 3.12 | `uv run python -m pytest -q` · 15 pruebas / tests |
| Lint | `uv run ruff check backend processor tests` |
| Navegación / Navigation | `node --test frontend/unit.mjs` · Node 24 |
| TypeScript + Vite | `npm --prefix frontend run build` |
| Playwright | [Prueba del recorrido / Workflow test](../frontend/demo.spec.cjs) |
| 1440 × 900 | [Carga / Upload](assets/upload.png) · [Detalle / Detail](assets/detail.png) · [Resumen / Overview](assets/overview.png) |
| 1024 × 768 | [Historial / History](assets/history.png) |
| 390 × 844 | [Historial / History](assets/mobile-history.png) · [Resultado / Result](assets/mobile.png) |
| 200% CSS | [Zoom](assets/zoom.png) · [PDF](assets/demo.pdf) |
| 720 × 450 | [Vista compacta / Compact view](assets/compact.png) |

**ES** · Las imágenes muestran datos sintéticos. Playwright bloquea solicitudes fuera del origen, comprueba los resultados, cambia idioma y tema, descarga ambos informes y elimina un análisis. El ancho compacto aproxima el espacio disponible al ampliar una ventana de escritorio. No reproduce todas las combinaciones de zoom y lector de pantalla. Se corrigieron los filtros tras detectar desbordamiento en Chromium. Una prueba local con antivirus que inyectaba un script externo falló correctamente. Repetir con Chromium aislado permite comprobar el tráfico de la aplicación sin modificar las protecciones del anfitrión.

**EN** · Screenshots contain synthetic data. Playwright blocks cross-origin requests, checks scores, switches language and theme, downloads both reports and deletes an analysis. The compact width approximates a zoomed desktop viewport. It does not cover every zoom or screen reader combination. Filters were corrected after Chromium detected overflow. A host antivirus injected an external script and correctly failed the offline test. Isolated Chromium lets us check application traffic without changing host protections.

## Seguridad / Security

[CI](../.github/workflows/ci.yml) · Gitleaks revisa el historial, Semgrep aplica p/python y Trivy revisa archivos e imágenes. Bandit señala B404 y B603 por el subproceso. El intérprete y el módulo son fijos, el nombre se valida y no se usa shell. Se revisan alertas altas y críticas sin omitir paquetes sin parche. Actualiza los bloqueos con uv y npm y reconstruye desde imágenes recientes antes de una versión.

Gitleaks checks history, Semgrep runs p/python, and Trivy checks files and images. Bandit flags B404 and B603 for the worker subprocess. The interpreter and module are fixed, filenames are validated and there is no shell. High and critical findings include unfixed packages. Refresh uv and npm locks and rebuild from recent images before a release.
