import { test, expect } from "@playwright/test";
for (const width of [1440, 390]) {
  test(`Public synthetic guidance and private visitor data at ${width}px`, async ({
    page,
    context,
    browser,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect(
      page.getByRole("heading", { name: "Protected jury workspace" }),
    ).toHaveCount(0);
    await expect(page.getByRole("button", { name: /Sign out/ })).toHaveCount(0);
    const question = page.getByRole("combobox", {
      name: "Synthetic example question",
    });
    await expect(question).toBeVisible();
    await question.selectOption("Is Udyam registration free?");
    await page.getByLabel("Internet access").selectOption("stable");
    await page.getByRole("button", { name: "Get checked guidance" }).focus();
    await page.keyboard.press("Enter");
    const link = page.getByRole("link", { name: "View decision", exact: true });
    await expect(link).toBeVisible();
    const id = (await link.getAttribute("href"))!.split("/").pop();
    expect((await context.request.get("/decisions/" + id)).status()).toBe(200);
    const other = await browser.newContext({
      baseURL: "https://127.0.0.1:8042",
      ignoreHTTPSErrors: true,
    });
    await other.request.get("/auth/session");
    expect((await other.request.get("/decisions/" + id)).status()).toBe(404);
    expect(
      (await other.request.get("/evidence/" + id + ".json")).status(),
    ).toBe(404);
    expect((await other.request.get("/api/history")).status()).toBe(200);
    expect((await (await other.request.get("/api/history")).json()).total).toBe(
      0,
    );
    expect(
      (await other.request.post("/sources/refresh", { data: {} })).status(),
    ).toBe(403);
    expect(
      (
        await other.request.post("/v1/assistant/respond", { data: {} })
      ).status(),
    ).toBe(403);
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: "Download checklist" }).click();
    expect((await download).suggestedFilename()).toContain("checklist");
    await expect(page.locator("body")).not.toContainText(
      "fixture-operator-secret",
    );
    await page.screenshot({
      path: `../evidence/public-demo/public-${width}.png`,
      fullPage: true,
    });
    await other.close();
  });
}
test("Provider credit failure is safely shown without a login or unchecked answer", async ({
  page,
  context,
}) => {
  await context.request.post("/__test/scenario", {
    data: { provider: "credits" },
    headers: {
      "x-gate-key": "fixture-operator-secret-never-use-in-production",
    },
  });
  await page.goto("/");
  await expect(
    page.getByRole("combobox", { name: "Synthetic example question" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Get checked guidance" }).click();
  await expect(page.locator("body")).toContainText(
    "AI credits or provider spending allowance are unavailable",
  );
  await expect(page.getByRole("button", { name: /Sign out/ })).toHaveCount(0);
  await expect(page.locator(".answer")).not.toContainText(
    "Open the official Udyam portal",
  );
});
