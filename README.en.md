# PhishGuard

[![Main branch checks](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml)

[Castellano](README.md) · [Download](https://github.com/kangu8/PhishGuard/releases/latest) · [Technical guide](docs/guide.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

PhishGuard analyzes **email, screenshots, PDFs and links** on your computer. Read an EML message, compare a button's label with its destination and see which findings raised the risk score. The worker runs offline. The reader blocks links, images and attachments.

![PhishGuard upload screen with a file picker and five sample emails](docs/assets/upload-en.png)

## Getting started

[Step-by-step guide](docs/start.md) · [Animated walkthrough](docs/assets/demo.gif) · [Test results](docs/validation.md)

Download and extract [PhishGuard-0.5.0.zip](https://github.com/kangu8/PhishGuard/releases/download/v0.5.0/PhishGuard-0.5.0.zip). You need Docker with Compose, Linux containers and port 8080 available.

- **Windows** · With Docker Desktop installed, open `PhishGuard.cmd`. The browser opens when the application is ready.
- **Linux, macOS or Windows terminal** · Run the command below in the folder containing `compose.yaml`.

```sh
docker compose up -d --build --wait
```

The first build downloads dependencies and compiles the QR reader. Once it finishes, open [PhishGuard](http://127.0.0.1:8080/) and select **EN**. Select **Choose files** for a batch of up to eight files. The limit is 10 MiB per EML or MSG file and 5 MiB per PDF or PNG, JPG or WebP image. You can also try any of the five examples without creating an account.

If you only have a link, select **Check URL**. The worker inspects the address without visiting it. PDF coverage is partial and includes links and QR codes in supported images. **History** shows statistics for 7 or 30 days.

When upgrading from 0.4.0, back up your volume and keep the same Compose project name. Saved scans retain their scores. Upload the original file again to apply the new rules.

## Reading a result

To inspect a screenshot of a text message, select **Choose files**. The worker checks QR codes and extracts Spanish and English text with local OCR. Recognition may be incomplete. Reports exclude the image and transcript.

[Screenshot analysis](docs/assets/image-result.png) · [Mobile selection](docs/assets/selection-mobile.png)

Use **Show in email** to locate evidence in the protected view. Search history by domain, IP or SHA-256 hash, group messages by shared destination, identify duplicates and export or delete a selection. Your private assessment does not change the score.

The [Account suspended example](docs/assets/wrapped-1440.png) warns about an account suspension and asks the recipient to verify the account. Select the magnifying glass next to the button to inspect two domains. The first belongs to the service that rewrote the link. PhishGuard extracts the second from the URL without visiting the page.

A sign-in request on a different domain adds **30 points**. The suspension warning adds **25**. The total of **55 out of 100** means high risk. External sign-in services can also be legitimate. Check the warning in the app you normally use.

Each of the [30 rules](docs/guide.md) counts once. An unreadable message with no scoring evidence is **Unassessed**. A score of zero does not guarantee that an email is legitimate.

## Privacy and history

| Data | Where it goes |
| --- | --- |
| Original and attachments | Removed when the scan finishes. |
| Body preview | In memory for up to 15 minutes. Excluded from the database and reports. |
| Result, shortened subject, domains and hashes | SQLite on a local volume for 30 days by default. You can delete each result from its detail view. |

Anyone with access to the same browser profile can see the history. Clearing the cookie removes access. Keep the service on `127.0.0.1` and review PDF, JSON and CSV files before sharing them. Optional integrations are off by default.

## Four cases to try

| Message | Points | What to check |
| --- | ---: | --- |
| Booking confirmation | 0 | The attached calendar limits coverage. |
| [03-link.eml](tests/fixtures/synthetic/03-link.eml) | 50 | The link label and destination differ (+35). Replies go to a different domain (+15). |
| Account suspended | 55 | An external sign-in link (+30) appears with a suspension warning (+25). |
| Committee minutes | 95 | The HTML attachment contains a password field (+55). The sender’s display name shows a different address (+25) and replies go to another domain (+15). |

![The three findings behind the 95-point committee minutes example](docs/assets/detail-en.png)

In **Authentication**, a `pass` records a claim in the imported header. PhishGuard cannot confirm who added it. From the detail view you can download [a report like this one](docs/assets/demo-en.pdf) or export the result as JSON. CSV exports include defanged domains and IP addresses plus attachment hashes.

[Link inspector](docs/assets/wrapped-1440.png) · [History](docs/assets/mobile-history.png) · [Mobile](docs/assets/mobile.png) · [Tests and screenshots](docs/validation.md)

## Limits and maintenance

The engine inspects local content and supports a subset of Unicode MSG. It does not follow redirects or unpack archives. The tests use synthetic messages. Accuracy on real email remains unmeasured.

Stop the service with `docker compose down` to retain the data. Restart it with `docker compose up -d`.

[API, architecture and backups](docs/guide.md) · [Threat model](docs/security/threat-model.md) · [Changelog](CHANGELOG.md)
