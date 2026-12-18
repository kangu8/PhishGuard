# Contribuir a PhishGuard / Contributing to PhishGuard

[Castellano](#castellano) · [English](#english) · [Seguridad / Security](SECURITY.md)

## Castellano

Reproduce el problema con uno de los [correos sintéticos](tests/fixtures/synthetic/expected.json). Indica el nombre del archivo, la versión, el resultado esperado y el observado. Para comunicar una vulnerabilidad sigue [SECURITY.md](SECURITY.md). Evita incluir correos reales, datos personales, cookies, claves, capturas privadas o registros sin revisar.

1. Crea una rama corta a partir de `main`. Escribe identificadores y commits en inglés. Mantén en castellano e inglés los textos públicos.
2. Añade una prueba que reproduzca el problema. En las pruebas de correo utiliza dominios reservados y datos ficticios. El análisis local debe funcionar sin red ni credenciales.
3. Para modificar la puntuación, documenta la evidencia y la versión de reglas. Incluye un caso positivo y un control negativo. Comprueba los informes, la API y el historial.
4. Si cambias la interfaz, comprueba los dos temas, el teclado, una pantalla de 390 px y zoom al 200 %. Usa solo datos sintéticos en las capturas.
5. Ejecuta las comprobaciones de abajo y describe los límites pendientes en la solicitud de cambios.

## English

Reproduce the problem with a [synthetic email](tests/fixtures/synthetic/expected.json). Include the filename, version, expected result and observed behavior. Follow [SECURITY.md](SECURITY.md) for private vulnerability reports. Keep real mail, personal details, cookies, keys, private screenshots and unreviewed logs out of the repository.

1. Branch from `main`. Use English identifiers and commit messages. Keep public copy in both Spanish and English.
2. Add a regression test. Use reserved domains and fictional data. Local analysis must work without network access or credentials.
3. For scoring changes, document evidence and the ruleset version. Cover a matching example and a negative control. Verify exports, API responses and history.
4. For UI changes, check both themes, keyboard use, a 390 px viewport and 200% zoom. Use only synthetic data in screenshots.
5. Run the checks below and describe remaining limitations in the pull request.

## Comprobaciones / Checks

Python 3.12 · uv · Node.js 24 · Docker Compose

```sh
uv sync --frozen
uv run --frozen ruff check backend processor tests scoring.py
uv run --frozen ruff format --check backend processor tests scoring.py
uv run --frozen python -m pytest -q
uv run --frozen bandit -r backend processor scoring.py -ll
npm --prefix frontend ci
npm --prefix frontend run test:unit
npm --prefix frontend run build
```

Para las pruebas de navegador libera el puerto 8080 y usa una instancia de prueba. En local se usa Chrome. Las pruebas generan resultados sintéticos en ese proyecto. Los volúmenes sobreviven a `down`.

For browser tests, free port 8080 and use a test instance. Local tests use Chrome. The suite creates synthetic results in that project. Volumes survive `down`.

```sh
docker compose -p phishguardqa up -d --build --wait
npm --prefix frontend test
docker compose -p phishguardqa down
```

[Guía técnica / Technical guide](docs/guide.md) · [Validación / Validation](docs/validation.md) · [CI](.github/workflows/ci.yml)
