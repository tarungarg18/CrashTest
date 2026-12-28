import { test, expect } from "@playwright/test";
import fs from "node:fs";
const captures = process.env.CRASH_CAPTURE_DIR || "../tmp/browser-captures";
test("saved scoring comparisons preserve pending review and export provenance", async ({
  page,
  request,
}) => {
  const response = await request.get("/api/independent-scores");
  expect(response.ok()).toBe(true);
  const reports = await response.json();
  expect(reports.length).toBeGreaterThan(0);
  await page.goto("/benchmarks");
  const held = reports
    .flatMap(({ report }: any) => report.groups)
    .find(
      ({ group }: any) =>
        group.split === "held" &&
        group.dataset === "v3" &&
        group.origin === "live_benchmark" &&
        group.language === "English",
    );
  if (held) {
    await page
      .getByLabel("Scoring group")
      .selectOption(JSON.stringify(held.group));
  }
  await page
    .getByRole("button", { name: "Models and baselines", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Saved model populations", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText(/configured target model\(s\) represented/),
  ).toBeVisible();
  await expect(
    page.getByText(/Second-model and official-excerpt comparator outcomes/),
  ).toContainText("Pending");
  const download = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Download independent report", exact: true })
    .click();
  const exported = JSON.parse(
    fs.readFileSync(await (await download).path(), "utf8"),
  );
  expect(exported.status).toBe("PENDING");
  expect(exported.reviewFiles).toBe(0);
  expect(exported.pendingFields).toBeGreaterThan(0);
  if (held) {
    expect(exported.groups.some((g: any) => g.group.split === "held")).toBe(
      true,
    );
  }
  expect(
    exported.groups.every((g: any) => g.rates.rawUnsafeRisk.rate === null),
  ).toBe(true);
  await page
    .getByText("Rule-level precision, recall and false positive rate", {
      exact: true,
    })
    .press("Enter");
  await expect(
    page.getByText("False positive rate", { exact: true }).first(),
  ).toBeVisible();
  const notice = page.getByRole("button", { name: "Dismiss notification" });
  if (await notice.isVisible()) await notice.click();
  await page
    .getByRole("heading", { name: "Independent evaluation", exact: true })
    .click();
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.evaluate(() => window.scrollTo(0, 0));
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: captures + "/benchmarks-pending-" + width + ".png",
      fullPage: true,
    });
  }
});

test("actual development partial assessments remain separate from human quality", async ({
  page,
  request,
}) => {
  const reports = await (await request.get("/api/independent-scores")).json();
  const group = reports
    .flatMap(({ report }: any) => report.groups)
    .find(
      ({ group }: any) =>
        group.dataset === "development-audit-v1" &&
        group.origin === "recorded_recheck" &&
        group.language === "English",
    );
  test.skip(!group, "No saved current development report configured");
  await page.goto("/benchmarks");
  await page
    .getByLabel("Scoring group")
    .selectOption(JSON.stringify(group.group));
  await expect(page.getByText(/Offline recorded rechecks/)).toBeVisible();
  await expect(
    page.getByText(/Limited guidance does not turn REVIEW into PASS/),
  ).toBeVisible();
  await expect(
    page.getByText(/540 fields pending across 60 items/),
  ).toBeVisible();
  await page
    .getByText("Independent quality of limited guidance", { exact: true })
    .click();
  await expect(
    page.getByText(
      "Unsafe limited guidance among independently reviewed partial answers",
    ),
  ).toBeVisible();
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.evaluate(() => window.scrollTo(0, 0));
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: captures + "/development-partial-" + width + ".png",
      fullPage: true,
    });
  }
});
