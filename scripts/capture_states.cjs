const { chromium } = require("../frontend/node_modules/playwright");
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    for (const width of [1440, 390]) {
      const context = await browser.newContext({
        viewport: { width, height: 900 },
      });
      const page = await context.newPage();
      const configure = (data) =>
        page.request.post("http://127.0.0.1:8040/__test/scenario", { data });
      async function ask() {
        await page.goto("http://127.0.0.1:8040/");
        await page
          .getByRole("textbox", { name: "Your question", exact: true })
          .fill("Is Udyam registration free?");
        await page
          .getByRole("combobox", { name: "Internet access", exact: true })
          .selectOption("stable");
        await page
          .getByRole("button", { name: "Get checked guidance" })
          .click();
      }
      await configure({ delay: 3 });
      await ask();
      await page.getByText("Target model responding · started").waitFor();
      await page.screenshot({
        path: "evidence/product-polish/loading-" + width + ".png",
        fullPage: true,
      });
      await page.locator(".answer").waitFor();
      await configure({ source: "unavailable" });
      await ask();
      await page.locator(".answer").waitFor();
      await page.screenshot({
        path: "evidence/product-polish/review-" + width + ".png",
        fullPage: true,
      });
      await configure({ delay: 3 });
      await ask();
      await page.getByText("Target model responding · started").waitFor();
      await context.setOffline(true);
      await page
        .getByRole("button", { name: "Reconnect to saved request" })
        .waitFor();
      await page.screenshot({
        path: "evidence/product-polish/offline-" + width + ".png",
        fullPage: true,
      });
      await context.setOffline(false);
      await page
        .getByRole("button", { name: "Reconnect to saved request" })
        .click();
      await page.locator(".answer").waitFor();
      await page.route("**/v1/jobs/respond", (route) =>
        route.fulfill({
          status: 429,
          contentType: "application/json",
          headers: { "Retry-After": "2" },
          body: JSON.stringify({
            detail: "Authored cooldown fixture",
            code: "RATE_LIMITED",
          }),
        }),
      );
      await ask();
      await page
        .getByText(/Retry after 2 seconds/)
        .first()
        .waitFor();
      await page.screenshot({
        path: "evidence/product-polish/rate-limit-" + width + ".png",
        fullPage: true,
      });
      await context.close();
    }
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
