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
  expect(d.origin).toBe("live_app");
  expect(d.original).toBeTruthy();
  expect(d.calls[0].output).toBe(d.original);
  expect(
    d.calls.some((c: any) => c.role === "compiler" && c.output),
  ).toBeTruthy();
  expect(
    d.linkChecks.every((r: any) => r.state === "current" && r.status === 200),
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
  await page.getByRole("link", { name: "Open official portal" }).click();
  const portal = await popup;
  expect(portal.url()).toBe("https://www.udyamregistration.gov.in/");
  await portal.close();
  await page.screenshot({ path: "../tmp/citizen.png", fullPage: true });
  fs.mkdirSync("../evidence", { recursive: true });
  fs.writeFileSync("../evidence/citizen.json", JSON.stringify(d, null, 2));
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
  expect(d.origin).toBe("authored_control");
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
