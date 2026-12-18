# PhishGuard

[Castellano](README.md) · [Technical guide](docs/guide.md) · [Security](docs/security/threat-model.md) · [MIT](LICENSE)

Inspect email locally and see the evidence behind each score. A network-isolated worker reads EML and a subset of Unicode MSG. It never follows links or executes attachments.

![Two findings explain the synthetic message's 50 points](docs/assets/detail.png)

## Quick start

From the repository root, use Docker Desktop in Linux mode or Docker Engine with Compose and a free port 8080. Wait for startup before requesting the code. The first build downloads dependencies and compiles the QR reader.

```sh
docker compose up -d --build
docker compose exec api python -m backend.setup
```

Open [local PhishGuard](http://127.0.0.1:8080) and choose EN. Enter your private single-use code and choose a username and a password of at least 12 characters. The code expires in ten minutes. Repeat the second command to replace it before setup. Manage accounts in **Settings** afterwards.

Originals are removed after processing. History contains sensitive metadata including shortened subjects and domains. Default retention is 30 days. Protect stored data and exported reports. Integrations are disabled by default.

## 90-second demo

1. In **New analysis**, select [01-control.eml](tests/fixtures/synthetic/01-control.eml). Zero means that no scoring rule fired. Coverage is separate.
2. Load [02-reply.eml](tests/fixtures/synthetic/02-reply.eml). The changed reply domain adds 15 points.
3. In [03-link.eml](tests/fixtures/synthetic/03-link.eml), the visible label shows `laboratorio[.]example` while the link points to `destino[.]example`. That adds 35 points, bringing the total to 50, high risk. Open **Authentication** and explain why anyone could write an SPF result in an imported header.
4. Download the PDF and match its ID against the JSON. Return to history, delete a sample and check the overview.

[Walkthrough](docs/assets/demo.gif) · [Upload](docs/assets/upload.png) · [Overview](docs/assets/overview.png) · [History](docs/assets/history.png) · [Mobile](docs/assets/mobile.png)

Stop with `docker compose down` to retain data. Restart with `docker compose up -d`. Stop any other instance occupying the port first.

## Design

SQLite on a local volume simplifies backups with one logical writer and one heavy job at a time. At restart, the API checks pending inputs and results. A job with no recoverable data fails without a score. Concurrent writes from multiple hosts would warrant revisiting this design.

See [API, rules and tests](docs/guide.md), [security limits](SECURITY.md) and [changes](CHANGELOG.md).

[Validation and screenshots](docs/validation.md)
