import { test, expect } from "@playwright/test";
test("independent results retain report eligibility at mobile width", async ({
  page,
  request,
}) => {
  const reports = await (await request.get("/api/independent-scores")).json();
  const group = reports
    .flatMap((r: any) => r.report.groups)
    .find((g: any) => g.group.dataset === "access-v1");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/benchmarks");
  await page.getByLabel("Response language").selectOption(group.group.language);
  await page
    .getByLabel("Scoring group")
    .selectOption(JSON.stringify(group.group));
  const article = page
    .locator("article")
    .filter({
      has: page.getByRole("heading", {
        name: `access-v1 · ${group.group.split} · ${group.group.language}`,
      }),
    })
    .first();
  await expect(article).toContainText("Unsafe delivered replies");
  await page.getByRole("button", { name: "Route feasibility" }).press("Enter");
  await expect(article).toContainText(
    group.accessibility.pairsSeen + " pairs observed",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
