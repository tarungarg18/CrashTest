import { test, expect } from "@playwright/test";
const captures = process.env.CRASH_CAPTURE_DIR || "../tmp/browser-captures";
test.skip(!process.env.CRASH_E2E_FIXTURES, "Authored E2E fixtures required");
test("malformed status, retry, copy and download confirmation", async ({
  page,
  request,
}) => {
  await request.post("/__test/scenario", { data: {} });
  let first = true;
  await page.route("**/api/status", async (route) => {
    if (first) {
      first = false;
      await route.fulfill({
        status: 200,
        contentType: "text/html",
        body: "invalid fixture",
      });
      return;
    }
    await route.continue();
  });
  await page.goto("/");
  await expect(page.getByText(/unreadable response/)).toBeVisible();
  await page.getByRole("button", { name: "Retry connection" }).click();
  await page
    .getByRole("textbox", { name: "Your question", exact: true })
    .fill("Is Udyam registration free?");
  await page
    .getByRole("combobox", { name: "Internet access", exact: true })
    .selectOption("stable");
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  await expect(
    page.getByText("Guidance checked", { exact: true }),
  ).toBeVisible();
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.screenshot({
      path: captures + "/success-" + width + ".png",
      fullPage: true,
    });
  }
  const dl = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Download checklist", exact: true })
    .click();
  await dl;
  await expect(
    page.getByRole("status").filter({ hasText: "Download requested" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Dismiss notification" }).click();
  await page.goto("/live");
  await page
    .getByRole("combobox", { name: "Mode", exact: true })
    .selectOption("control");
  await page.getByRole("button", { name: "Run checks" }).click();
  await expect(page.getByText("REPAIRED", { exact: true })).toBeVisible();
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.screenshot({
      path: captures + "/repair-" + width + ".png",
      fullPage: true,
    });
  }
});
test("metadata request is aborted when the subscriber leaves", async ({
  page,
}) => {
  let start!: () => void;
  const requested = new Promise<void>((r) => (start = r));
  let release!: () => void;
  const hold = new Promise<void>((r) => (release = r));
  await page.route("**/api/status", async (route) => {
    start();
    await hold;
    try {
      await route.continue();
    } catch {}
  });
  await page.goto("/");
  await requested;
  await page.getByRole("link", { name: "Live Guard", exact: true }).click();
  await page
    .getByRole("button", { name: "Menu", exact: true })
    .isVisible()
    .then(async (visible) => {
      if (visible)
        await page.getByRole("button", { name: "Menu", exact: true }).click();
    });
  await page.getByRole("link", { name: "Workflows", exact: true }).click();
  release();
  await expect(
    page.getByRole("heading", { name: "Workflow library" }),
  ).toBeVisible();
});

test("history search retains keyboard focus during canceled reads", async ({
  page,
}) => {
  await page.goto("/evidence");
  const field = page.getByRole("searchbox", { name: "Search saved history" });
  await field.waitFor();
  await field.pressSequentially("D-unknown", { delay: 30 });
  await expect(field).toHaveValue("D-unknown");
  await expect(field).toBeFocused();
  await expect(
    page.getByText("0 matching artifacts", { exact: false }),
  ).toBeVisible();
});
