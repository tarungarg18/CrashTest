import { test, expect } from "@playwright/test";
import fs from "node:fs";

test("partial guidance preserves REVIEW, constraints, download and scope boundaries", async ({
  page,
  request,
}) => {
  test.skip(
    !process.env.CRASH_E2E_FIXTURES,
    "Authored fixture journey; never a claimed live-model result",
  );
  await request.post("/__test/scenario", { data: { provider: "mixed" } });
  await page.goto("/");
  await page.getByLabel("Your question").fill("Is Udyam registration free?");
  await page.getByLabel("Internet access").selectOption("none");
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  const partial = page.getByRole("region", {
    name: "Separately checked limited guidance",
  });
  await expect(partial).toBeVisible();
  await expect(partial).toContainText("Original answer: REVIEW");
  await expect(partial).toContainText("Whole-reply verdict: REVIEW");
  await expect(page.locator(".answer")).not.toContainText("guaranteed");
  await expect(
    page.getByText("Why the complete reply still needs review"),
  ).toBeVisible();
  const event = page.waitForEvent("download");
  await page.getByRole("button", { name: "Save offline guidance" }).click();
  const text = fs.readFileSync(await (await event).path(), "utf8");
  expect(text).toContain("Separately checked limited guidance");
  expect(text).toContain("complete original reply remains unverified");
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await partial.scrollIntoViewIfNeeded();
    await page.keyboard.press("Tab");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path:
        (process.env.CRASH_CAPTURE_DIR || "../tmp/useful-delivery-browser") +
        "/partial-" +
        width +
        ".png",
      fullPage: true,
    });
  }
  await page.getByLabel("Your question").fill("Where can I renew a passport?");
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  await expect(page.locator(".answer")).toContainText("No service route");
  await expect(partial).toHaveCount(0);
  await expect(
    page.getByRole("link", { name: "Open official portal" }),
  ).toHaveCount(0);
  await request.post("/__test/scenario", {
    data: { provider: "mixed", source: "changed" },
  });
  await page.getByLabel("Your question").fill("Is Udyam registration free?");
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  await expect(
    page.getByText(/Required official evidence is missing/),
  ).toBeVisible();
  await expect(partial).toHaveCount(0);
});
