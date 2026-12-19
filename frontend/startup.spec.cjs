const { test, expect } = require("@playwright/test");
const { pathToFileURL } = require("node:url");
const path = require("node:path");

const origin = "http://127.0.0.1:8080/";
test("the upload screen works with preference storage blocked", async ({
  page,
}) => {
  await page.addInitScript(() =>
    Object.defineProperty(window, "localStorage", {
      get() {
        throw new DOMException("Access denied", "SecurityError");
      },
    }),
  );
  await page.goto(origin);
  await expect(
    page.getByRole("button", { name: "Elegir archivos" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "EN", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Choose files" }),
  ).toBeVisible();
});
for (const filename of ["index.html", "dist/index.html"]) {
  const file = pathToFileURL(path.join(__dirname, filename)).href;
  test(`opening ${filename} from disk reaches the local app`, async ({
    page,
  }) => {
    await page.goto(file, { waitUntil: "commit" });
    await expect(page).toHaveURL(origin);
    await expect(
      page.getByRole("button", { name: "Elegir archivos" }),
    ).toBeVisible();
  });

  test(`${filename} provides a fallback without JavaScript`, async ({
    browser,
  }) => {
    const page = await browser.newPage({ javaScriptEnabled: false });
    await page.goto(file);
    await expect(page.getByRole("link")).toHaveAttribute("href", origin);
    await expect(page.getByText("docker compose up -d --build")).toBeVisible();
    await page.close();
  });
}
