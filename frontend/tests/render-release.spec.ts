import { test, expect } from "@playwright/test";
test("recorded Jam wording is safely handled and workspace branding has no release suffix", async ({
  page,
  request,
}) => {
  test.skip(
    !process.env.CRASH_E2E_FIXTURES,
    "Historical response through explicitly authored transport",
  );
  await request.post("/__test/scenario", { data: { provider: "jam" } });
  await page.goto("/");
  await page
    .getByLabel("Your question")
    .fill("how to start udyam registration");
  await page.getByLabel("Internet access").selectOption("stable");
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  await expect(page.locator(".answer")).not.toContainText("pay the required");
  await expect(
    page.getByRole("region", { name: "Separately checked limited guidance" }),
  ).toBeVisible();
  await page.goto("/live");
  await expect(page.locator("header.top")).not.toContainText("v3");
  await expect(page).toHaveTitle("CrashTest AI");
  await page.goto("/tests/new");
  await page.getByRole("button", { name: "Continue", exact: true }).click();
  await page.getByRole("button", { name: "Continue", exact: true }).click();
  await page
    .getByRole("spinbutton", { name: "Budget (rupees)", exact: true })
    .first()
    .fill("12.34");
  await page.getByRole("button", { name: "Save draft", exact: true }).click();
  expect(
    await page.evaluate(
      () => JSON.parse(localStorage.getItem("lab-draft")!).context.moneyPaise,
    ),
  ).toBe(1234);
});
