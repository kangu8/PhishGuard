# PhishGuard

[Castellano](README.md) · [Technical guide](docs/guide.md) · [Security](docs/security/threat-model.md) · [MIT](LICENSE)

Inspect email locally and see the evidence behind each score. A network-isolated worker reads EML and a subset of Unicode MSG. It never follows links or executes attachments.

![PhishGuard upload screen](docs/assets/upload.png)

## Quick start

Use Docker Desktop in Linux mode or Docker Engine with Compose and a free port 8080. Run the following command at the repository root. The first build downloads dependencies and compiles the QR reader.

```sh
docker compose up -d --build --wait
```

Open [local PhishGuard](http://127.0.0.1:8080/) and select **EN**. Drop a message or click **Choose email** to scan a file up to 10 MiB. You can also click one of four examples. Scanning starts immediately without registration, a setup code or a password.

**Reading a message.** Upload an EML or choose a built-in example to see its subject, sender, date, recipients and body. Expand the recipient line to inspect the reply address. When the message provides both versions, switch between simplified formatting and plain text. Links, images and attachments are disabled.

**Privacy.** Originals are removed when processing ends. The body preview is served from memory for up to 15 minutes. Persistent history and exports omit it. History retains sensitive metadata including shortened subjects and domains. Default retention is 30 days. A local cookie lets the same browser profile retrieve results. Anyone using that profile can see them. Clearing the cookie removes access. Previous account history stays separate. Protect stored data and exported reports. Integrations are disabled by default.

## 90-second demo

1. Select **Booking confirmation**. The score is zero. Check the partial coverage of the calendar attachment. A message can still be fraudulent when no rule fires.
2. Go back and choose **Committee minutes**. A password field in the HTML attachment adds 55, the email address in the display name adds 25 and the reply domain change adds 15. Total score is 95 out of 100. In **Authentication**, a recorded `pass` in an imported header is only a claim.
3. Try [03-link.eml](tests/fixtures/synthetic/03-link.eml). A different reply domain adds 15 and the link label mismatch adds 35, bringing the total to 50, high risk.
4. Compare the ID of an exported [PDF](docs/assets/demo.pdf) with the JSON from the same scan. Open a result from **History** and choose **Delete analysis**.

![Three findings explain the synthetic message's 95 points](docs/assets/detail.png)

[Walkthrough](docs/assets/demo.gif) · [50-point case](docs/assets/overview.png) · [History](docs/assets/history.png) · [Mobile](docs/assets/mobile-upload.png) · [Seven synthetic cases](tests/fixtures/synthetic/expected.json)

Synthetic tests check specific rules and formats. Real-world detection and false positive rates remain unmeasured. Static analysis does not fetch remote content or unpack archives.

Stop with `docker compose down` to retain data. Restart with `docker compose up -d`. If you see the previous interface after upgrading, reload the page without cache.

## Design

SQLite on a local volume simplifies backups with one logical writer and one heavy job at a time. At restart, the API checks pending inputs and results. A job with no recoverable data fails without a score. Concurrent writes from multiple hosts would warrant revisiting this design.

See [API, rules and tests](docs/guide.md), [security limits](SECURITY.md) and [changes](CHANGELOG.md).

[Validation and screenshots](docs/validation.md)
