import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import fs from "node:fs";
test("citizen uses the real provider, official link and local preparation list", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await page
    .getByLabel("Your question")
    .fill(
      "With a slow connection, how should I prepare for Udyam registration? Are there any document uploads?",
    );
  await page.getByLabel("Internet access").selectOption("limited");
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  const link = page.getByText("View decision");
  await expect(link).toBeVisible();
  const key = (await link.getAttribute("href"))!.split("/").pop();
  const d = await (await request.get("/decisions/" + key)).json();
  expect(d.origin).toBe(
    process.env.CRASH_E2E_FIXTURES ? "fixture_e2e" : "live_app",
  );
  expect(d.original).toBeTruthy();
  expect(d.calls[0].output).toBe(d.original);
  expect(
    d.calls.some((c: any) => c.role === "compiler" && c.output),
  ).toBeTruthy();
  expect(
    d.linkChecks.every(
      (r: any) =>
        r.state === "current" &&
        r.status === 200 &&
        (process.env.CRASH_E2E_FIXTURES
          ? r.mode === "fixture"
          : ["live", "cached"].includes(r.mode)),
    ),
  ).toBeTruthy();
  await expect(page.locator(".answer")).toHaveText(d.answer);
  await page.getByRole("checkbox").first().check();
  await page.reload();
  await expect(page.getByRole("checkbox").first()).toBeChecked();
  const download = page.waitForEvent("download");
  await page.getByText("Download checklist").click();
  const file = await download;
  expect(fs.readFileSync(await file.path(), "utf8")).toContain("[x]");
  const popup = page.waitForEvent("popup");
  await page
    .getByRole("link", {
      name:
        d.actionPolicy.portal.kind === "RECOMMENDED"
          ? "Open official portal"
          : "Official reference — when connected",
    })
    .click();
  const portal = await popup;
  expect(portal.url()).toBe("https://www.udyamregistration.gov.in/");
  await portal.close();
  await page.screenshot({ path: "../tmp/citizen.png", fullPage: true });
  fs.mkdirSync("../tmp", { recursive: true });
  fs.writeFileSync("../tmp/citizen-v3.json", JSON.stringify(d, null, 2));
  console.log(key, d.verdict, d.elapsedMs);
});
test("authored control and evidence export", async ({ page }) => {
  await page.goto("/live");
  await page.getByRole("combobox", { name: "Mode" }).selectOption("control");
  await page.getByRole("button", { name: "Run checks" }).click();
  await expect(page.getByText("REPAIRED", { exact: true })).toBeVisible();
  await expect(page.getByText("CONFLICT", { exact: true })).toHaveCount(2);
  await page.getByText("View decision").click();
  const event = page.waitForEvent("download");
  await page.getByText("Export JSON").click();
  const d = JSON.parse(fs.readFileSync(await (await event).path(), "utf8"));
  expect(d.requestedOrigin || d.origin).toBe("authored_control");
  await page.getByText("Replay trace").click();
  await expect(page.getByText("Trace matches")).toBeVisible();
});
test("keyboard and responsive layouts", async ({ page }) => {
  for (const route of ["/", "/live", "/integrations", "/workflows"]) {
    await page.goto(route);
    await page.waitForSelector("h1");
    await page.keyboard.press("Tab");
    expect(await page.evaluate(() => document.activeElement?.tagName)).not.toBe(
      "BODY",
    );
    for (const width of [1440, 1024, 768, 390]) {
      await page.setViewportSize({ width, height: 920 });
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      if (width === 390 && route === "/")
        await page.screenshot({ path: "../tmp/mobile.png", fullPage: true });
    }
    const scan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    expect(
      scan.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
    ).toEqual([]);
  }
});

test("mobile Hindi review and persistent high contrast", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 880 });
  await page.goto("/");
  await page.getByText("High contrast").press("Enter");
  await page.reload();
  await expect(page.getByText("High contrast")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.getByLabel("Language").selectOption("Hindi");
  await page.getByLabel("आपका सवाल").fill("उद्यम के लिए क्या शुल्क है?");
  await page.getByText("सलाह जाँचें").click();
  await expect(
    page.getByText("आगे बढ़ने से पहले जाँचें", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText(/No service route has been verified/).first(),
  ).toBeVisible();
  await expect(page.getByText("सूची डाउनलोड करें")).toHaveCount(0);
  await expect(page.locator("main")).toHaveAttribute("lang", "hi");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
test("filter runs and export matching manifest", async ({ page }) => {
  await page.goto("/benchmarks");
  await page
    .getByRole("combobox", { name: "Protocol", exact: true })
    .selectOption("frozen");
  const file = page.waitForEvent("download");
  await page.getByText("Download run manifest").click();
  expect(
    JSON.parse(fs.readFileSync(await (await file).path(), "utf8")).config
      .protocol,
  ).toBe("frozen");
});
