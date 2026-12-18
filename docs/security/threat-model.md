# STRIDE

| Riesgo / Risk | Control | Residual |
|---|---|---|
| S · Suplantación / Spoofing | Argon2id, cookie HttpOnly, SameSite strict, código de 10 min / 10 min setup token | Host local de confianza / Trusted host |
| T · Alteración / Tampering | SHA-256, ID opaco, resultado condicional / Conditional commit | Un procesador comprometido puede falsificar observaciones / Compromised worker may forge observations |
| R · Repudio / Repudiation | Eventos administrativos mínimos / Minimal admin events | Sin firma de auditoría / Unsigned audit |
| I · Divulgación / Disclosure | Permisos por objeto, sin acceso web directo al volumen / Per-object checks, private volume | Asunto, hashes, dominios y copias sensibles / Sensitive subjects, hashes, domains and backups |
| D · Agotamiento / DoS | 10 MiB, 50 partes / parts, depth 8, 20 MiB decoded, 12 MP, 30 s, 8 jobs | El parser MIME construye el árbol antes del recuento / MIME tree allocated before counting |
| E · Privilegios / Elevation | Sin root ni capacidades, worker sin red / Non-root, no capabilities, worker offline | Kernel compartido / Shared kernel |

Los ficheros llegan a Nginx y FastAPI antes de publicarse en el volumen temporal con nombre aleatorio. Los resultados validados pasan a SQLite. React presenta texto y ReportLab dibuja cadenas sin HTML activo. La eliminación lógica no alcanza copias, descargas o bloques antiguos de WAL. Los conectores locales usan HTTP privado y requieren aislamiento de red. No expongas el puerto al exterior.

Files reach Nginx and FastAPI before publication under random names in temporary storage. Validated results go to SQLite. React renders text and ReportLab draws strings without active HTML. Logical deletion cannot remove backups, downloads or old WAL blocks. Private HTTP connectors require network isolation. Keep the port local.

[OWASP File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [Pruebas / Tests](../../tests)
