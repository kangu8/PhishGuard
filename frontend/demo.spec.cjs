const { test, expect } = require("@playwright/test");
test("scan an imported multipart EML with a wrapped destination", async ({
  page,
}, testInfo) => {
  const origin = "http://127.0.0.1:8080";
  const problems = [];
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") problems.push(message.text().slice(0, 100));
  });
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin === origin)
      return route.continue();
    problems.push("unexpected request");
    return route.abort();
  });
  const html =
    '<p>Ejercicio de laboratorio.</p><a href="https://test.safelinks.protection.outlook.com/?url=https%3A%2F%2Fotro.example%2Fprivate&amp;data=private">Verificar cuenta</a>';
  const message = [
    "From: Laboratorio <test@taller.example>",
    "To: Equipo <reader@lab.example>",
    "Date: Wed, 18 Feb 2026 10:00:00 +0100",
    "Subject: [SINTÉTICO] Cuenta suspendida",
    "Authentication-Results: mx.lab.example; spf=pass; dkim=pass; dmarc=pass",
    "MIME-Version: 1.0",
    'Content-Type: multipart/alternative; boundary="qa-v3"',
    "",
    "--qa-v3",
    "Content-Type: text/plain; charset=utf-8",
    "",
    "Control",
    "--qa-v3",
    "Content-Type: text/html; charset=utf-8",
    "Content-Transfer-Encoding: base64",
    "",
    Buffer.from(html)
      .toString("base64")
      .match(/.{1,76}/g)
      .join("\r\n"),
    "--qa-v3--",
    "",
  ].join("\r\n");
  await page.goto(origin);
  await page.locator("input[type=file]").setInputFiles({
    name: "laboratorio.eml",
    mimeType: "message/rfc822",
    buffer: Buffer.from(message),
  });
  await expect(page.locator(".score strong")).toHaveText("55/100", {
    timeout: 35000,
  });
  await expect(page.locator("article")).toHaveCount(2);
  await expect(page.locator("article").first()).toContainText(
    "Acceso a la cuenta en otro dominio",
  );
  await page.getByRole("button", { name: /Ver destino/ }).click();
  const destination = page.locator(".mail-target");
  await expect(destination).toContainText("outlook[.]com");
  await expect(destination).toContainText("otro[.]example");
  await expect(page.locator(".reading")).not.toContainText("private");
  await expect(
    page.locator(".reading a, .reading img, .reading form"),
  ).toHaveCount(0);
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 844 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    expect(
      await destination.evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
    ).toBe(true);
    const name = "wrapped-" + width + ".png";
    await page.screenshot({
      path: process.env.PG_CONTAINER
        ? "/work/docs/assets/" + name
        : testInfo.outputPath(name),
      fullPage: true,
      animations: "disabled",
    });
  }
  const download = page.waitForEvent("download");
  await page.getByText("JSON", { exact: true }).click();
  const bytes = require("fs").readFileSync(await (await download).path());
  const data = JSON.parse(bytes);
  expect(data.ruleset).toBe("v5");
  expect(data.score).toBe(55);
  expect(data.labels.rules.EXTERNAL_ACCOUNT).toContain("proveedor");
  expect(bytes.toString()).not.toContain("private");
  await page.getByRole("button", { name: "Eliminar análisis" }).click();
  await page.getByRole("button", { name: "Eliminar", exact: true }).click();
  await expect(page.locator(".placeholder")).toBeVisible();
  expect(problems).toEqual([]);
});
test("synthetic workflow", async ({ page }, testInfo) => {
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
      path: process.env.PG_CONTAINER
        ? "/work/docs/assets/" + name + ".png"
        : testInfo.outputPath(name + ".png"),
      fullPage: true,
      animations: "disabled",
    });
  };
  const served = await page.goto(origin);
  const policy = served.headers()["content-security-policy"];
  expect(policy).toContain("default-src 'self'");
  expect(policy).not.toContain("unsafe-inline");
  expect(served.headers()["x-dns-prefetch-control"]).toBe("off");

  await expect(page.locator("input[type=password]")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Elegir archivos" }),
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
  const mail = page.locator(".reading");
  const checkReader = async () => {
    await expect(mail).toBeVisible();
    await expect(mail.locator(".mail-from")).toContainText("[.]example");
    await expect(mail.locator("time")).toBeVisible();
    await expect(mail.locator(".mail-body")).toContainText(/\S/);
    await expect(mail.locator(".mail-body")).not.toContainText("�");
    await expect(
      mail.locator(
        "a,img,iframe,script,style,input,object,form,svg:not(.lucide)",
      ),
    ).toHaveCount(0);
  };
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
    await checkReader();
    if (n === 0)
      await expect(mail.locator(".mail-plain")).toContainText(
        "Muestra sintética",
      );
    if (n === 50) {
      await expect(mail.locator(".mail-link")).toContainText(
        "laboratorio[.]example",
      );
      const location = page.url();
      const link = mail.getByRole("button", { name: /Ver destino/ });
      await link.focus();
      await page.keyboard.press("Enter");
      await expect(mail.locator(".mail-target")).toContainText(
        "destino[.]example",
      );
      await expect(link).toHaveAttribute("aria-expanded", "true");
      expect(page.url()).toBe(location);
      await shot("overview");
      await page.keyboard.press("Escape");
      await expect(mail.locator(".mail-target")).toHaveCount(0);
      await expect(link).toBeFocused();
    }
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
    await checkReader();
    if (n === 55)
      await expect(mail.locator(".mail-file")).toContainText(
        "Revisión anual.pdf.exe",
      );
    if (n === 0) {
      await expect(mail.locator(".mail-link")).toHaveCount(2);
      await expect(page.locator(".partial-note")).toContainText(
        "Cobertura parcial",
      );
      await shot("partial");
      await mail.locator(".mail-link").first().click();
      await expect(mail.locator(".mail-target")).toContainText(
        "eventos[.]example",
      );
    }
    if (n === 50) {
      await expect(mail.locator(".mail-image")).toContainText(
        "Imagen bloqueada",
      );
      await shot("qr-reader");
      await button("Adjuntos y QR");
      await expect(page.getByText(/QR · sala/)).toBeVisible();
    }
    if (n !== 95) await back();
  }
  await page.reload();
  await expect(page.locator("article")).toHaveCount(3);
  await expect(page.locator(".reason").first()).toContainText("contraseña");
  await checkReader();
  await expect(mail.locator(".mail-file")).toContainText("muestra.html");
  await expect(mail.locator(".mail-body strong")).toHaveText(
    "el diseño de la biblioteca",
  );
  await mail.locator(".mail-to").click();
  await expect(mail.locator("#mail-fields")).toContainText(
    "test@otro[.]example",
  );
  await button("Ver texto plano");
  await expect(mail.locator(".mail-plain")).toContainText("Hola, equipo.");
  await button("Ver con formato");
  await mail.locator(".mail-to").click();
  await button("Ocultar correo");
  await expect(mail.locator(".mail-body")).toHaveCount(0);
  await button("Ver correo");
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
      expect(JSON.parse(bytes).labels.rules.PASSWORD_FIELD).toContain(
        "contraseña",
      );
      expect(JSON.parse(bytes)).not.toHaveProperty("preview");
      expect(bytes.toString()).not.toContain("Hola, equipo.");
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
  await page.getByRole("searchbox").fill("COMITE");
  await expect(page.locator(".row")).toHaveCount(1);
  await page.getByRole("searchbox").fill("");
  await expect(page.locator(".row")).toHaveCount(7);
  await page.getByLabel("Riesgo", { exact: true }).selectOption("critical");
  await expect(page.locator(".row")).toHaveCount(1);
  await button("Quitar filtros");
  await expect(page.locator(".row")).toHaveCount(7);
  await button("Tema");
  await button("EN");
  await expect(page.getByRole("heading", { name: "History" })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.locator(".row")).toHaveCount(7);
  await shot("mobile-history");
  await page.getByText("Dates", { exact: true }).click();
  await page.getByLabel("From", { exact: true }).fill("2026-02-01");
  await page.getByLabel("Until", { exact: true }).fill("2026-01-01");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("alert")).toBeVisible();
  await button("Clear filters");
  await expect(page.locator(".row")).toHaveCount(7);
  await page.locator(".row").first().click();
  await expect(page.locator("article")).toHaveCount(3);
  await checkReader();
  await expect(page.locator(".reason").first()).toContainText("password");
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
  await shot("detail-en");
  await page.evaluate(() => (document.documentElement.style.zoom = "200%"));
  await shot("zoom");
  expect(
    await mail
      .locator(".mail-subject > span")
      .evaluate(
        (tag) =>
          tag.clientHeight / parseFloat(getComputedStyle(tag).lineHeight),
      ),
  ).toBeLessThan(2);
  for (const f of ["JSON", "PDF"]) {
    const download = page.waitForEvent("download");
    await page.getByText(f, { exact: true }).click();
    const file = await download;
    if (process.env.PG_CONTAINER)
      await file.saveAs("/work/docs/assets/english." + f.toLowerCase());
    else expect(await file.failure()).toBeNull();
  }
  await page.evaluate(() => (document.documentElement.style.zoom = "100%"));

  await button("Delete analysis");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).not.toBeVisible();
  await expect(mail).toBeVisible();
  await button("Delete analysis");
  await button("Delete");
  await expect(page.locator(".row")).toHaveCount(6);
  await page.getByRole("link", { name: "New analysis" }).click();
  await shot("upload-en");
  await page.locator("input[type=file]").setInputFiles({
    name: "protected-view.eml",
    mimeType: "message/rfc822",
    buffer: Buffer.from(
      [
        "From: Lab <lab@one.example>",
        "To: Reader <reader@two.example>",
        "Subject: [SYNTHETIC] Inert content",
        "Date: Thu, 01 Jan 2026 10:00:00 +0100",
        "Content-Type: text/html; charset=utf-8",
        "",
        '<p>Visible <b>sample</b></p><img src="https://images.example/demo.png" alt="Example">',
        '<a href="https://one.example/">Calendar</a><p hidden>Hidden text</p>',
        '<form><input type="text" disabled></form>',
      ].join("\r\n"),
    ),
  });
  await expect(mail).toBeVisible({ timeout: 35000 });
  await checkReader();
  await expect(mail.locator(".mail-body")).not.toContainText("Hidden text");
  await expect(mail.locator(".mail-image")).toContainText("Image blocked");
  await expect(mail.locator(".mail-link")).toHaveAccessibleName(
    "Calendar · Inspect destination",
  );
  await button("Delete analysis");
  await button("Delete");
  await expect(page.locator(".row")).toHaveCount(6);
  await page.getByRole("link", { name: "New analysis" }).click();
  await page.locator("input[type=file]").setInputFiles({
    name: "broken.eml",
    mimeType: "message/rfc822",
    buffer: Buffer.from("Synthetic invalid mail"),
  });
  await expect(
    page.getByRole("heading", { name: "Unable to complete scan" }),
  ).toBeVisible({ timeout: 35000 });
  await expect(page.locator(".score")).toHaveCount(0);
  await button("Delete analysis");
  await button("Delete");
  await expect(page.locator(".row")).toHaveCount(6);
  expect(problems).toEqual([]);
});

test("small screen, long message and missing body", async ({
  page,
}, testInfo) => {
  const origin = "http://127.0.0.1:8080";
  const problems = [];
  page.on("pageerror", (e) => problems.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(m.text().slice(0, 100));
  });
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin === origin)
      return route.continue();
    problems.push("unexpected request");
    return route.abort();
  });
  const shot = async (name) => {
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: process.env.PG_CONTAINER
        ? "/work/docs/assets/" + name + ".png"
        : testInfo.outputPath(name + ".png"),
      animations: "disabled",
      fullPage: true,
    });
  };
  await page.setViewportSize({ width: 320, height: 700 });
  await page.goto(origin);
  const upload = async (lines) => {
    await page.locator("input[type=file]").setInputFiles({
      name: "reader.eml",
      mimeType: "message/rfc822",
      buffer: Buffer.from(lines.join("\r\n")),
    });
    await expect(page.locator(".reading")).toBeVisible({ timeout: 35000 });
  };
  const host =
    "programa-de-actividades-de-la-biblioteca-municipal-primavera.agenda.example";
  await upload([
    "Subject: [SINTÉTICO] Agenda de primavera · Club de lectura, talleres y encuentros en la biblioteca municipal",
    "From: Biblioteca <sala@agenda.example>",
    "To: Laboratorio <lab@equipo.example>",
    "Date: Wed, 18 Feb 2026 10:00:00 +0100",
    "Content-Type: text/html; charset=utf-8",
    "",
    '<a href="https://' +
      host +
      '/hidden?private"><b>Programa de actividades</b></a>',
    "<p>El club de lectura se reúne los martes en la sala de la planta baja.</p>",
    "<p><strong>Taller de encuadernación</strong><br>Viernes a las 17:00 en el aula de arte.</p>",
    "<p><strong>Encuentros con autores</strong><br>Sábados a las 12:00 en el salón de actos.</p>",
    ...Array.from(
      { length: 40 },
      (_, i) => "<p>Sesión " + (i + 1) + " · Lectura en grupo y debate.</p>",
    ),
    "<p>Fin del listado</p>",
  ]);
  await page.locator(".mail-link").click();
  await expect(page.locator(".mail-target")).toContainText(
    host.replaceAll(".", "[.]"),
  );
  await expect(page.locator(".reading")).not.toContainText(/hidden|private/);
  const body = page.locator(".mail-body");
  expect(
    await body.evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
  ).toBe(true);
  await shot("long-message");
  await page.getByRole("button", { name: "Ampliar mensaje" }).click();
  expect(
    await body.evaluate((el) => el.clientHeight >= el.scrollHeight - 1),
  ).toBe(true);
  await page.getByRole("button", { name: "Contraer mensaje" }).click();
  await expect(body).toBeFocused();
  await page.getByText("Analizar otro correo").click();
  await upload([
    "Subject: [SINTÉTICO] Solo cabeceras",
    "From: demo@one.example",
    "",
    "",
  ]);
  await expect(page.locator(".score")).toHaveText("Sin evaluar");
  await expect(page.locator(".partial-note")).toContainText(
    "Sin cuerpo legible",
  );
  await shot("unassessed");
  await page.getByRole("button", { name: "EN", exact: true }).click();
  await expect(page.locator(".score")).toHaveText("Unassessed");
  await page.getByRole("link", { name: "History", exact: true }).click();
  await page.getByLabel("Risk", { exact: true }).selectOption("unassessed");
  await expect(page.locator(".row")).toHaveCount(1);
  await expect(page.locator(".row strong")).toHaveText("Unassessed");
  await shot("unassessed-history");
  expect(problems).toEqual([]);
});

test("recover a disconnected scan and expire the reading pane", async ({
  page,
}) => {
  const origin = "http://127.0.0.1:8080";
  let disconnected = true;
  await page.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    if (!/^\/api\/v1\/analyses\/[a-f0-9]{48}$/.test(url.pathname))
      return route.continue();
    if (disconnected) {
      disconnected = false;
      return route.abort("connectionfailed");
    }
    const response = await route.fetch();
    const data = await response.json();
    if (data.preview) data.preview_ttl = 2;
    return route.fulfill({ response, json: data });
  });
  await page.goto(origin);
  await page.getByRole("button", { name: /Acta del comité/ }).click();
  await page.getByRole("button", { name: "Reintentar" }).click();
  await expect(page.locator(".mail-body")).toBeVisible({ timeout: 35000 });
  await expect(page.locator(".preview-expired")).toBeVisible({ timeout: 7000 });
  await expect(page.locator(".mail-body")).toHaveCount(0);
  await expect(page.locator(".score strong")).toHaveText("95/100");
  await page.getByRole("button", { name: "Eliminar análisis" }).click();
  await page.getByRole("button", { name: "Eliminar", exact: true }).click();
  await expect(page.locator(".placeholder")).toBeVisible();
});
test("URL privacy, CSV, batch and statistics", async ({ page }, info) => {
  test.setTimeout(150000);
  const origin = "http://127.0.0.1:8080";
  const issues = [];
  page.on("pageerror", (err) => issues.push(err.message));
  page.on("console", (m) => {
    if (m.type() === "error") issues.push(m.text().slice(0, 90));
  });
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin === origin)
      return route.continue();
    issues.push("network");
    return route.abort();
  });
  const button = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  async function shot(name) {
    await expect
      .poll(() =>
        page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      )
      .toBe(true);
    await page.screenshot({
      path: process.env.PG_CONTAINER
        ? "/work/docs/assets/" + name + ".png"
        : info.outputPath(name + ".png"),
      fullPage: true,
      animations: "disabled",
    });
  }
  await page.goto(origin);
  await button("Analizar URL");
  await shot("url-input");
  await page
    .getByLabel("URL", { exact: true })
    .fill("http://paypal.example/login?private=1");
  await button("Analizar");
  await expect(page.locator(".score strong")).toHaveText("60/100", {
    timeout: 35000,
  });
  expect(page.url()).not.toContain("private");
  await expect(page.locator("body")).not.toContainText("private");
  const target = page.locator(".difference bdi").last();
  await expect(target).toHaveText("paypal[.]example");
  await expect(target.locator("mark")).toHaveText(["exa", "ple"]);
  await expect(page.locator(".tabs")).not.toContainText("Autenticación");
  const download = page.waitForEvent("download");
  await page.getByText("CSV", { exact: true }).click();
  const csv = require("fs").readFileSync(await (await download).path(), "utf8");
  expect(csv).toContain("paypal[.]example");
  expect(csv).not.toContain("private");
  await shot("url-result");
  await page.getByRole("link", { name: "Nuevo análisis" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator(".sample").last().click();
  await expect(page.locator(".score strong")).toHaveText("55/100", {
    timeout: 35000,
  });
  await expect(page.locator(".mail-link.flagged")).toBeVisible();
  await page.locator(".mail-link.flagged").click();
  await shot("example-mobile");
  await page.locator(".brand").click();
  await page
    .locator("input[type=file]")
    .setInputFiles([
      "../tests/fixtures/synthetic/01-control.eml",
      "../tests/fixtures/synthetic/08-account.eml",
      "../docs/assets/demo-en.pdf",
    ]);
  await expect(page.locator(".batch a")).toHaveCount(3, { timeout: 35000 });
  await expect(page.locator(".batch li").nth(1)).toContainText("55/100", {
    timeout: 35000,
  });
  await expect(page.locator(".batch li").last()).toContainText("/100", {
    timeout: 35000,
  });
  await shot("batch-mobile");
  await page.locator(".batch a").last().click();
  await expect(page.locator(".partial-note")).toContainText("PDF");
  await expect(page.locator(".preview-expired")).toHaveCount(0);
  await shot("pdf-mobile");
  await page.getByRole("link", { name: "Historial", exact: true }).click();
  await page.locator(".statistics summary").click();
  await expect(page.locator(".stats-grid")).toContainText(
    "Análisis por día · 5",
  );
  await page.getByLabel("Período").selectOption("30");
  await expect(page.locator(".daily span")).toHaveCount(30);
  await shot("stats-mobile");
  await page.setViewportSize({ width: 1280, height: 940 });
  await shot("statistics");
  await page.getByLabel("Formato").selectOption("url");
  await expect(page.locator(".row")).toHaveCount(1);
  await page.locator(".brand").click();
  await page.locator("input[type=file]").setInputFiles([
    {
      name: "unsupported.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("Test"),
    },
    {
      name: "training.eml",
      mimeType: "message/rfc822",
      buffer: Buffer.from(
        "Subject: Synthetic test\r\nFrom: Lab <lab@demo.example>\r\n\r\n[test] Send your password.",
      ),
    },
  ]);
  await expect(page.locator(".batch-error")).toContainText(".eml");
  await expect(page.locator(".batch a")).toContainText("60/100", {
    timeout: 35000,
  });
  await page.locator(".batch a").click();
  await expect(page.locator(".mail-body mark")).toHaveText("password");
  await page.locator(".brand").click();
  await page.locator("input[type=file]").setInputFiles(
    Array.from({ length: 9 }, (_, i) => ({
      name: i + ".eml",
      mimeType: "message/rfc822",
      buffer: Buffer.from("Test"),
    })),
  );
  await expect(page.getByRole("alert")).toContainText("8");
  expect(issues).toEqual([]);
});

test("offline screenshot, evidence navigation and private review", async ({
  page,
}, info) => {
  const origin = "http://127.0.0.1:8080";
  const issues = [];
  page.on("pageerror", (e) => issues.push(e.message));
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin === origin)
      return route.continue();
    issues.push("network");
    return route.abort();
  });
  async function shot(name) {
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: process.env.PG_CONTAINER
        ? "/work/docs/assets/" + name + ".png"
        : info.outputPath(name + ".png"),
      fullPage: true,
      animations: "disabled",
    });
  }
  await page.goto(origin);
  const png = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 1024;
    canvas.height = 240;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, 1024, 240);
    ctx.font = "46px Arial";
    ctx.fillStyle = "black";
    ctx.fillText("Synthetic test", 36, 70);
    ctx.fillText("Please send your password.", 36, 158);
    return canvas.toDataURL("image/png").split(",")[1];
  });
  const upload = page.locator("input[type=file]");
  await upload.setInputFiles({
    name: "sample.png",
    mimeType: "image/png",
    buffer: Buffer.from(png, "base64"),
  });
  await expect(page.locator(".score strong")).toHaveText("60/100", {
    timeout: 35000,
  });
  await expect(page.locator(".partial-note")).toContainText("OCR");
  await expect(page.locator("body")).not.toContainText(
    "Please send your password",
  );
  await shot("image-result");
  await page.getByLabel("Mi valoración").selectOption("fraud");
  await expect(page.locator(".review select")).toBeEnabled();
  await page.locator(".brand").click();
  await page.locator(".sample").last().click();
  await expect(page.locator(".score strong")).toHaveText("55/100", {
    timeout: 35000,
  });
  await page.locator(".toggle-mail").click();
  await page
    .locator("article")
    .filter({ hasText: "EXTERNAL_ACCOUNT" })
    .locator(".jump")
    .click();
  await expect(page.locator(".mail-link.flagged")).toBeFocused();
  await expect(page.locator(".mail-target")).toBeVisible();
  await shot("jump");
  await page.locator(".brand").click();
  await page.locator(".sample").last().click();
  await expect(page.locator(".copies")).toContainText("2", { timeout: 35000 });
  await page.getByRole("link", { name: "Historial", exact: true }).click();
  await expect(page.locator(".row")).toHaveCount(3);
  await expect(page.locator(".row").last()).toContainText("Fraude");
  await page.getByLabel("Mi valoración").selectOption("fraud");
  await expect(page.locator(".row")).toHaveCount(1);
  await page.getByLabel("Mi valoración").selectOption("");
  await expect(page.locator(".row")).toHaveCount(3);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Seleccionar", exact: true }).click();
  await page.getByRole("button", { name: "Toda la página" }).click();
  await shot("selection-mobile");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "JSON", exact: true }).click();
  const saved = JSON.parse(
    require("fs").readFileSync(await (await download).path(), "utf8"),
  );
  expect(saved).toHaveLength(3);
  expect(saved.some((x) => x.owner || x.preview)).toBe(false);
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Eliminar", exact: true }).click();
  await expect(page.locator(".placeholder")).toBeVisible();
  expect(issues).toEqual([]);
});
