import { test, expect } from "@playwright/test";
const captures = process.env.CRASH_CAPTURE_DIR || "../tmp/browser-captures";
test.skip(
  !process.env.CRASH_E2E_FIXTURES,
  "Deterministic authored E2E configuration required",
);
test.use({ viewport: { width: 390, height: 844 } });
test.beforeEach(async ({ request }) => {
  await request.post("/__test/scenario", { data: {} });
});
async function ask(page: any, q = "Is Udyam registration free?") {
  await page.goto("/");
  await page
    .getByRole("textbox", { name: "Your question", exact: true })
    .fill(q);
  await page
    .getByRole("combobox", { name: "Internet access", exact: true })
    .selectOption("stable");
  await expect(
    page.getByRole("button", { name: "Get checked guidance" }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Get checked guidance" }).click();
}
test("lazy route, history, inspectors, keyboard and read cancellation", async ({
  page,
}) => {
  const scripts: string[] = [];
  page.on("request", (r) => {
    if (r.url().endsWith(".js")) scripts.push(r.url());
  });
  await page.goto("/");
  await page
    .getByRole("heading", {
      name: "Prepare for your official registration",
      exact: true,
    })
    .waitFor();
  expect(scripts.some((p) => /\/Lab-/.test(p))).toBe(false);
  await page.getByRole("link", { name: "Live Guard", exact: true }).click();
  await expect(page).toHaveURL(/\/live$/);
  await page.getByRole("button", { name: "Menu", exact: true }).click();
  await page.getByRole("link", { name: "Benchmarks", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Benchmark analytics" }),
  ).toBeVisible();
  expect(scripts.some((p) => /\/Lab-/.test(p))).toBe(true);
  const texts = await page.locator("pre").count();
  await page.getByText("Inspect score and provenance").first().press("Enter");
  await expect.poll(() => page.locator("pre").count()).toBeGreaterThan(texts);
  await page.goBack();
  await expect(page).toHaveURL(/\/live$/);
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Check and protect a real reply" }),
  ).toBeVisible();
});
test("actual job stages, reconnect and no duplicate submission", async ({
  page,
  request,
}) => {
  await request.post("/__test/scenario", { data: { delay: 2 } });
  await ask(page);
  await expect(
    page.getByText("Target model responding · started"),
  ).toBeVisible();
  await expect(page.locator(".answer")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: /Checking guidance/ }),
  ).toBeDisabled();
  await page.screenshot({
    path: captures + "/loading-390.png",
    fullPage: true,
  });
  await page.reload();
  await expect(page.locator(".answer")).toBeVisible();
  const saved = await (await request.get("/api/history?limit=1")).json();
  expect(saved.items).toHaveLength(1);
  await expect(
    page.getByText("Guidance checked", { exact: true }),
  ).toBeVisible();
});
for (const source of ["current", "unavailable", "changed", "stale"]) {
  test(
    "source " + source + " preserves evidence state",
    async ({ page, request }) => {
      await request.post("/__test/scenario", { data: { source } });
      await ask(page);
      await expect(page.locator(".answer")).toBeVisible();
      const id = (await page
        .getByText("View decision", { exact: true })
        .getAttribute("href"))!
        .split("/")
        .pop();
      const d = await (await request.get("/decisions/" + id)).json();
      expect(d.origin).toBe("fixture_e2e");
      expect(d.sourcesValid).toBe(source === "current");
      expect(d.verdict).toBe(source === "current" ? "PASS" : "REVIEW");
      await page.setViewportSize({ width: 390, height: 844 });
      await page.screenshot({
        path: captures + "/source-" + source + "-390.png",
        fullPage: true,
      });
    },
  );
}
for (const provider of ["timeout", "malformed"]) {
  test(
    "provider " + provider + " is operational",
    async ({ page, request }) => {
      await request.post("/__test/scenario", { data: { provider } });
      await ask(page);
      await expect(
        page.getByText("Check unavailable", { exact: true }),
      ).toBeVisible();
      await expect(page.locator(".answer")).toContainText("could not respond");
    },
  );
}
test("cancel backend and reconnect after network disconnection", async ({
  page,
  request,
  context,
}) => {
  await request.post("/__test/scenario", { data: { delay: 3 } });
  await ask(page);
  await expect(
    page.getByText("Target model responding · started"),
  ).toBeVisible();
  await page.getByRole("button", { name: "Cancel backend work" }).click();
  await expect(page.getByText(/^canceled ·/)).toBeVisible({ timeout: 15000 });
  await expect(page.locator(".answer")).toHaveCount(0);
  await page
    .getByRole("textbox", { name: "Your question", exact: true })
    .fill("Is registration free?");
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  await expect(
    page.getByText("Target model responding · started"),
  ).toBeVisible();
  await context.setOffline(true);
  await expect(
    page.getByRole("button", { name: "Reconnect to saved request" }),
  ).toBeVisible();
  await page.screenshot({
    path: captures + "/offline-390.png",
    fullPage: true,
  });
  await context.setOffline(false);
  await page
    .getByRole("button", { name: "Reconnect to saved request" })
    .click();
  await expect(page.locator(".answer")).toBeVisible();
});
test("rate cooldown, retry, malformed read and unsupported service", async ({
  page,
}) => {
  let limited = true;
  await page.route("**/v1/jobs/respond", async (route) => {
    if (limited) {
      limited = false;
      return route.fulfill({
        status: 429,
        headers: { "Content-Type": "application/json", "Retry-After": "2" },
        body: JSON.stringify({
          detail: "Fixture cooldown",
          code: "RATE_LIMITED",
        }),
      });
    }
    await route.continue();
  });
  await ask(page);
  await expect(page.getByText(/Retry after 2 seconds/).first()).toBeVisible();
  await page.screenshot({
    path: captures + "/rate-limit-390.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  await expect(page.locator(".answer")).toBeVisible();
  await ask(page, "Where do I start passport renewal?");
  await expect(page.locator(".answer")).toContainText("No service route");
  await expect(
    page.getByRole("link", { name: "Open official portal" }),
  ).toHaveCount(0);
});
