# PhishGuard

[![Main branch checks](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml)

[Castellano](README.md) · [Downloads](https://github.com/kangu8/PhishGuard/releases) · [Technical guide](docs/guide.md) · [Security](docs/security/threat-model.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

Examine a suspicious email without following its links or executing attachments. PhishGuard shows the message in a protected reading pane, explains the evidence behind each score and exports PDF or JSON reports.

Analysis runs on your computer without accounts or API keys. A network-isolated worker reads EML and a subset of Unicode MSG.

![PhishGuard upload screen](docs/assets/upload-en.png)

## Quick start

Use Docker Desktop in Linux mode or Docker Engine with Compose and a free port 8080. Run the following command at the repository root. The first build downloads dependencies and compiles the QR reader.

```sh
docker compose up -d --build --wait
```

Open [local PhishGuard](http://127.0.0.1:8080/) and select **EN**. Drop a message or click **Choose email** to scan a file up to 10 MiB. You can also click one of four examples. Scanning starts immediately without registration, a setup code or a password.

**Reading a message.** Upload an EML or choose a built-in example to see its subject, sender, date, recipients and body. Expand the recipient line to inspect the reply address. When the message provides both versions, switch between simplified formatting and plain text. Links, images and attachments are disabled.

Select a link marked with a magnifying glass to inspect its destination without visiting it. For long emails, select **Expand message**. If the body is unreadable and no rule finds evidence, the result is **Unassessed**. Try saving a complete copy of the original and scanning it again.

In this [rewritten link example](docs/assets/wrapped-1440.png), the magnifying glass reveals the intermediary and the embedded domain. A sign-in request on a different domain from the sender adds 30 points and an account suspension warning adds 25. The 55-point total indicates high risk. To apply new rules to an email in your history, upload the original file again.

## What stays on your computer

| Data | Local handling |
| --- | --- |
| Original and attachments | Removed when processing finishes. |
| Body preview | In memory for up to 15 minutes. Excluded from the database and reports. |
| Result, shortened subject, domains and hashes | SQLite on a local volume. Default retention is 30 days. You can delete results earlier from the detail view. |

Anyone using the same browser profile can see its results. Clearing the cookie removes access. Previous account history stays separate. Protect stored data and exported reports. Keep the service on `127.0.0.1`. Integrations are disabled by default.

## 90-second demo

1. Select **Booking confirmation**. The score is zero. Check the partial coverage of the calendar attachment. A message can still be fraudulent when no rule fires.
2. Go back and choose **Committee minutes**. A password field in the HTML attachment adds 55, the email address in the display name adds 25 and the reply domain change adds 15. Total score is 95 out of 100. In **Authentication**, a recorded `pass` in an imported header is only a claim.
3. Try [03-link.eml](tests/fixtures/synthetic/03-link.eml). Select the magnifying glass next to `laboratorio[.]example` to reveal `destino[.]example`. This mismatch adds 35 points and the reply domain change adds 15, bringing the total to 50, high risk.
4. Compare the ID of an exported [PDF](docs/assets/demo-en.pdf) with the JSON from the same scan. Open a result from **History** and choose **Delete analysis**.

![Three findings explain the synthetic message's 95 points](docs/assets/detail-en.png)

[Walkthrough](docs/assets/demo.gif) · [50-point case](docs/assets/overview.png) · [History](docs/assets/history.png) · [Mobile](docs/assets/mobile.png) · [Seven synthetic cases](tests/fixtures/synthetic/expected.json)

Synthetic tests check specific rules and formats. Real-world detection and false positive rates remain unmeasured. Static analysis does not fetch remote content or unpack archives.

Stop with `docker compose down` to retain data. Restart with `docker compose up -d`. If you see the previous interface after upgrading, reload the page without cache.

## Design

SQLite on a local volume simplifies backups with one logical writer and one heavy job at a time. At restart, the API checks pending inputs and results. A job with no recoverable data fails without a score. Concurrent writes from multiple hosts would warrant revisiting this design.

See [API, rules and tests](docs/guide.md), [security limits](SECURITY.md) and [changes](CHANGELOG.md).

[Validation and screenshots](docs/validation.md) · [Continuous integration](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml)
