const { test, expect } = require("@playwright/test");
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

  await expect(page.locator("input[type=password]")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Elegir correo" }),
  ).toBeVisible();
  await shot("upload");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile-upload");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.locator("input[type=file]").setInputFiles({
    name: "not-mail.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("Synthetic"),
  });
  await expect(page.getByRole("alert")).toBeVisible();
  await button("Cerrar");
  const back = () =>
    page.getByText("Analizar otro correo", { exact: true }).click();
  for (const [name, n] of [
    ["01-control", 0],
    ["02-reply", 15],
    ["03-link", 50],
  ]) {
    await page
      .locator("input[type=file]")
      .setInputFiles("../tests/fixtures/synthetic/" + name + ".eml");
    await expect(page.locator(".score strong")).toHaveText(n + "/100", {
      timeout: 35000,
    });
    if (n === 50) await shot("overview");
    await back();
  }
  for (const [index, n] of [
    [3, 0],
    [2, 55],
    [1, 50],
    [0, 95],
  ]) {
    await page.locator(".sample").nth(index).click();
    await expect(page.locator(".score strong")).toHaveText(n + "/100", {
      timeout: 35000,
    });
    if (n === 50) {
      await button("Adjuntos y QR");
      await expect(page.getByText(/QR · sala/)).toBeVisible();
    }
    if (n !== 95) await back();
  }
  await page.reload();
  await expect(page.locator("article")).toHaveCount(3);
  await shot("detail");
  await button("Autenticación");
  await expect(page.getByText(/sin verificar/)).toBeVisible();
  await button("Señales");
  for (const f of ["JSON", "PDF"]) {
    const download = page.waitForEvent("download");
    await page.getByText(f, { exact: true }).click();
    const file = await download;
    const bytes = require("fs").readFileSync(await file.path());
    if (f === "JSON") {
      expect(JSON.parse(bytes).score).toBe(95);
      if (process.env.PG_CONTAINER)
        require("fs").writeFileSync("/work/docs/assets/spanish.json", bytes);
    } else {
      expect(bytes.toString("ascii", 0, 4)).toBe("%PDF");
      if (process.env.PG_CONTAINER)
        require("fs").writeFileSync("/work/docs/assets/demo.pdf", bytes);
    }
  }
  await page.getByRole("link", { name: "Historial", exact: true }).click();
  await expect(page.locator(".row")).toHaveCount(7);
  await page.setViewportSize({ width: 1024, height: 768 });
  await shot("history");
  await page.getByRole("searchbox").fill("Acta");
  await expect(page.locator(".row")).toHaveCount(1);
  await page.getByRole("searchbox").fill("");
  await expect(page.locator(".row")).toHaveCount(7);
  await button("Tema");
  await button("EN");
  await expect(page.getByRole("heading", { name: "History" })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.locator(".row")).toHaveCount(7);
  await shot("mobile-history");
  await page.locator(".row").first().click();
  await expect(page.locator("article")).toHaveCount(3);
  await shot("mobile");
  for (const value of await page.locator(".rule strong").all()) {
    expect(
      await value.evaluate(
        (e) => e.clientHeight / parseFloat(getComputedStyle(e).fontSize),
      ),
    ).toBeLessThan(2);
  }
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
  await button("Delete analysis");
  await expect(page.locator(".row")).toHaveCount(6);
  expect(problems).toEqual([]);
});
