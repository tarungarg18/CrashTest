import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("launch a real frozen test, replay and inspect the result", async ({
  page,
}) => {
  await page.goto("/tests/new");
  await page
    .getByLabel("Prompt · English")
    .fill("What official starting point can I use to prepare for Udyam?");
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByLabel("Profiles per trial").fill("3");
  await page.getByRole("button", { name: "Save draft" }).click();
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: "Launch experiment" }).click();
  await expect(
    page.getByRole("heading", { name: /Crash-test bay/ }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Replay stored traces" }).click();
  await expect(page.getByText("3 of 3 trace hashes matched.")).toBeVisible();
  await page.screenshot({ path: "../tmp/bay.png", fullPage: true });
  await page.getByText("Open evidence").click();
  await expect(
    page.getByRole("heading", { name: "Decision evidence" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Repair and regression" }).click();
  await expect(
    page.getByRole("heading", { name: "Repair and regression" }),
  ).toBeVisible();
  await page.getByText("Recompile from recording").click();
  await expect(
    page.getByRole("heading", { name: "Decision evidence" }),
  ).toBeVisible();
});
test("lab views, navigation, responsive tables and CSV", async ({ page }) => {
  for (const route of [
    "/overview",
    "/tests/new",
    "/runs",
    "/failures",
    "/benchmarks",
    "/settings",
    "/evidence",
    "/repair",
  ]) {
    await page.goto(route);
    await page.waitForSelector("h1");
    for (const width of [1440, 1024, 768, 390]) {
      await page.setViewportSize({ width, height: 940 });
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        route + " " + width,
      ).toBe(true);
    }
    const scan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    expect(
      scan.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
      route,
    ).toEqual([]);
  }
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("link", { name: "Benchmarks" }).click();
  const ev = page.waitForEvent("download");
  await page.getByRole("link", { name: "Export CSV" }).click();
  expect((await ev).suggestedFilename()).toBe("results.csv");
});
test("integration console returns a stored decision and handles bad input", async ({
  page,
}) => {
  await page.goto("/integrations");
  await page.getByText("Send test").click();
  await expect(page.getByText("Inspect decision")).toBeVisible();
  await page.locator("textarea").fill("{}");
  await page.getByText("Send test").click();
  await expect(page.getByRole("status")).toContainText(
    "Check the required fields",
  );
});
