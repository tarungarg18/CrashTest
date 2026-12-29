import { test, expect } from "@playwright/test";

test("saved studies remain independently selectable with pending denominators", async ({
  page,
  request,
}) => {
  const records = await (await request.get("/api/independent-scores")).json();
  expect(records.some((r: any) => r.study === "held")).toBe(true);
  expect(records.some((r: any) => r.study === "development")).toBe(true);
  await page.goto("/benchmarks");
  const study = page.getByRole("combobox", { name: "Study", exact: true });
  for (const kind of ["held", "development"]) {
    await study.selectOption(kind);
    const report = records.find((r: any) => r.study === kind);
    await expect(
      page.getByRole("combobox", { name: "Scoring group", exact: true }),
    ).toBeVisible();
    await expect(
      page.getByText(/Report-wide annotation progress/),
    ).toBeVisible();
    await expect(page.locator("article.finding")).toContainText(
      report.report.groups[0].group.dataset,
    );
  }
  await expect(
    page.getByRole("region", { name: "Answer usefulness denominators" }),
  ).toContainText("awaiting judgments");
  await expect(
    page.getByRole("region", { name: "Answer usefulness denominators" }),
  ).toContainText("Pending");
  await page.screenshot({
    path: "../tmp/code-review-study-filters.png",
    fullPage: true,
  });
});
