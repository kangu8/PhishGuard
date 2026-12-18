const { test, expect } = require("@playwright/test");
const { execFileSync } = require("node:child_process");
const crypto = require("node:crypto");
test("synthetic workflow", async ({ page }) => {
  const origin = "http://127.0.0.1:8080";
  const problems = [];
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(m.text().slice(0, 140));
  });

  page.on("pageerror", (e) => problems.push(e.message));
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin !== origin) {
      problems.push(new URL(route.request().url()).origin);
      return route.abort();
    }
    return route.continue();
  });
  const button = (name) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const shot = async (name) => {
    await expect
      .poll(
        () =>
          page.evaluate(() =>
            Array.from(document.querySelectorAll("*"))
              .filter((el) => el.getBoundingClientRect().right > innerWidth + 1)
              .map((el) => el.tagName + "." + el.className),
          ),
        { message: name },
      )
      .toEqual([]);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      name,
    ).toBeTruthy();
    await page.screenshot({
      path: "../docs/assets/" + name + ".png",
      fullPage: true,
      animations: "disabled",
    });
  };
  await page.goto(origin);
  await expect(page.locator("[name=code]")).toBeVisible();
  const code = process.env.PG_CONTAINER
    ? require("fs").readFileSync("/tmp/code", "utf8").trim()
    : execFileSync(
        "docker",
        [
          "compose",
          "-p",
          process.env.COMPOSE_PROJECT_NAME || "phishguardqa",
          "exec",
          "-T",
          "api",
          "python",
          "-m",
          "backend.setup",
        ],
        { encoding: "utf8" },
      ).trim();
  await page.locator("[name=code]").fill(code);
  await page.locator("[name=name]").fill("demo");
  await page.locator("[name=password]").fill(crypto.randomUUID());
  await button("Crear cuenta");
  for (const [name, n] of [
    ["01-control", 0],
    ["02-reply", 15],
    ["03-link", 50],
  ]) {
    await button("Nuevo análisis");
    await page.locator("input[type=file]").waitFor({ state: "attached" });
    if (n === 50) await shot("upload");
    await page
      .locator("input[type=file]")
      .setInputFiles("../tests/fixtures/synthetic/" + name + ".eml");
    await expect(page.locator(".score strong")).toHaveText(n + "/100", {
      timeout: 35000,
    });
  }
  await page.reload();
  await expect(page.locator("article")).toHaveCount(2);
  await shot("detail");
  await button("Autenticación");
  await expect(page.getByText(/sin verificar/)).toBeVisible();
  await button("Evidencias");
  for (const f of ["JSON", "PDF"]) {
    const download = page.waitForEvent("download");
    await page.getByText(f, { exact: true }).click();
    const file = await download;
    const bytes = require("fs").readFileSync(await file.path());
    if (f === "JSON") {
      expect(JSON.parse(bytes).score).toBe(50);
      if (process.env.PG_CONTAINER)
        require("fs").writeFileSync("/work/docs/assets/spanish.json", bytes);
    } else {
      expect(bytes.toString("ascii", 0, 4)).toBe("%PDF");
      if (process.env.PG_CONTAINER)
        require("fs").writeFileSync("/work/docs/assets/demo.pdf", bytes);
    }
  }
  await button("Resumen");
  await expect(page.locator(".row")).toHaveCount(3);
  await shot("overview");
  await button("Historial");
  await page.setViewportSize({ width: 1024, height: 768 });
  await expect(page.getByText("Buscar y filtrar")).toBeVisible();
  await shot("history");
  await button("Tema");
  await button("EN");
  await expect(page.getByText("Search and filter")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.locator(".row")).toHaveCount(3);
  await shot("mobile-history");
  await page.locator(".row").first().click();
  await expect(page.locator("article")).toHaveCount(2);
  await shot("mobile");
  await page.keyboard.press("Tab");
  await expect(page.locator(":focus")).toHaveCount(1);
  await page.setViewportSize({ width: 720, height: 450 });
  await shot("compact");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.evaluate(() => (document.documentElement.style.zoom = "200%"));
  await shot("zoom");
  for (const f of ["JSON", "PDF"]) {
    const download = page.waitForEvent("download");
    await page.getByText(f, { exact: true }).click();
    const file = await download;
    if (process.env.PG_CONTAINER)
      await file.saveAs("/work/docs/assets/english." + f.toLowerCase());
    else expect(await file.failure()).toBeNull();
  }
  await page.evaluate(() => (document.documentElement.style.zoom = "100%"));

  page.on("dialog", (d) => d.accept());
  await button("Delete");
  await expect(page.locator(".row")).toHaveCount(2);
  expect(problems).toEqual([]);
});
