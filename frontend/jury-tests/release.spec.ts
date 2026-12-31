import { test, expect } from "@playwright/test";
import fs from "node:fs";

for (const width of [1440, 390]) {
  test(`HTTPS shared jury session, CSRF and Jam replay at ${width}px`, async ({
    page,
    context,
  }, testInfo) => {
    const request = context.request;
    await page.setViewportSize({ width, height: 900 });
    expect((await request.get("/api/history")).status()).toBe(401);
    expect(
      (await request.post("/v1/assistant/respond", { data: {} })).status(),
    ).toBe(401);
    await page.goto("/live");
    await expect(
      page.getByRole("heading", { name: "Protected jury workspace" }),
    ).toBeVisible();
    await page
      .getByLabel("Jury access code")
      .fill("fixture-jury-code-never-use-in-production");
    await page.getByRole("button", { name: "Enter workspace" }).focus();
    await page.keyboard.press("Enter");
    await expect(page.getByLabel("Your question")).toBeVisible();
    const session = await (await request.get("/auth/session")).json();
    const cookie = (await context.cookies()).find(
      (c) => c.name === "__Host-crashtest",
    );
    expect(cookie?.secure && cookie?.httpOnly).toBe(true);
    expect(cookie?.sameSite).toBe("Strict");
    expect(
      (await request.post("/sources/refresh", { data: {} })).status(),
    ).toBe(403);
    expect(
      (
        await request.post("/__test/scenario", {
          data: { provider: "jam" },
          headers: {
            origin: "https://127.0.0.1:8041",
            "x-csrf-token": session.csrf,
          },
        })
      ).status(),
    ).toBe(200);
    await page
      .getByLabel("Your question")
      .fill("how to start udyam registration");
    await page.getByLabel("Internet access").selectOption("stable");
    await page.getByRole("button", { name: "Get checked guidance" }).click();
    await expect(
      page.getByRole("link", { name: "View decision", exact: true }),
    ).toBeVisible();
    await expect(page.locator(".answer")).not.toContainText("pay the required");
    await expect(
      page.getByRole("region", { name: "Separately checked limited guidance" }),
    ).toBeVisible();
    const id = (await page
      .getByRole("link", { name: "View decision", exact: true })
      .getAttribute("href"))!
      .split("/")
      .pop();
    const d = await (await request.get("/decisions/" + id)).json();
    expect(d.scopeBlocked || false).toBe(false);
    expect(d.verdict).toBe("REVIEW");
    expect(
      d.findings.some((f: any) => f.claim === "PAY" && f.status === "CONFLICT"),
    ).toBe(true);
    const dl = page.waitForEvent("download");
    await page
      .getByRole("button", { name: "Download checklist", exact: true })
      .click();
    expect(fs.readFileSync(await (await dl).path(), "utf8")).toBe(d.exportText);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.screenshot({
      path: testInfo.outputPath(`jury-${width}.png`),
      fullPage: true,
    });
    await page
      .getByRole("button", { name: "Sign out · shared workspace", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Protected jury workspace" }),
    ).toBeVisible();
    expect((await request.get("/decisions/" + id)).status()).toBe(401);
  });
}
