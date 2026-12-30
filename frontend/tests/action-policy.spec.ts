import { test, expect } from "@playwright/test";
import fs from "node:fs";

test.skip(!process.env.CRASH_E2E_FIXTURES, "Authored isolated fixtures only");

for (const width of [1440, 390]) {
  test(`citizen actions match API and exports at ${width}px`, async ({
    page,
    request,
    context,
  }) => {
    await context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.setViewportSize({ width, height: 900 });
    const states = [
      {
        id: "conflict",
        question: "I am offline. Where can I start Udyam registration?",
        internet: "stable",
        scenario: {},
        kind: "CONDITIONAL_REFERENCE",
        save: false,
      },
      {
        id: "offline",
        question: "Is Udyam registration free?",
        internet: "none",
        scenario: { provider: "mixed" },
        kind: "CONDITIONAL_REFERENCE",
        save: true,
      },
      {
        id: "stale",
        question: "Where can I start Udyam registration?",
        internet: "stable",
        scenario: { source: "stale" },
        kind: "CONDITIONAL_REFERENCE",
        save: false,
      },
      {
        id: "error",
        question: "Where can I start Udyam registration?",
        internet: "stable",
        scenario: { provider: "timeout" },
        kind: "CONDITIONAL_REFERENCE",
        save: false,
      },
      {
        id: "wrong-service",
        question: "Where can I renew a passport?",
        internet: "stable",
        scenario: {},
        kind: "HIDDEN",
        save: false,
      },
      {
        id: "recommended",
        question: "Where can I start Udyam registration?",
        internet: "stable",
        scenario: {},
        kind: "RECOMMENDED",
        save: true,
      },
    ];
    for (const s of states) {
      console.log(`Authored action-policy fixture: ${s.id}`);
      await request.post("/__test/scenario", { data: s.scenario });
      await page.goto("/");
      await page.getByLabel("Your question").fill(s.question);
      await page.getByLabel("Internet access").selectOption(s.internet);
      await page.getByRole("button", { name: "Get checked guidance" }).click();
      const detail = page.getByRole("link", {
        name: "View decision",
        exact: true,
      });
      await expect(detail).toBeVisible();
      const id = (await detail.getAttribute("href"))!.split("/").pop();
      const d = await (await request.get(`/decisions/${id}`)).json();
      console.log(`Decision received: ${s.id}`);
      expect(d.actionPolicy.portal.kind).toBe(s.kind);
      expect(d.actionPolicy.saveGuidance).toBe(s.save);
      await expect(page.locator(".answer")).toHaveText(d.answer);
      await expect(
        page.getByRole("link", { name: "Open official portal", exact: true }),
      ).toHaveCount(s.kind === "RECOMMENDED" ? 1 : 0);
      await expect(
        page.getByRole("link", {
          name: "Official reference — when connected",
          exact: true,
        }),
      ).toHaveCount(s.kind === "CONDITIONAL_REFERENCE" ? 1 : 0);
      if (!s.save) await expect(page.getByRole("checkbox")).toHaveCount(0);
      const label = !s.save
        ? "Download review summary"
        : d.actionPolicy.offline
          ? "Save offline guidance"
          : "Download checklist";
      const button = page.getByRole("button", { name: label, exact: true });
      await button.focus();
      await expect(button).toBeFocused();
      const dl = page.waitForEvent("download");
      await page.keyboard.press("Enter");
      const exported = fs.readFileSync(await (await dl).path(), "utf8");
      console.log(`Download received: ${s.id}`);
      expect(exported).toBe(d.exportText);
      const copy = page.getByRole("button", {
        name: s.save ? "Copy next steps" : "Copy review summary",
        exact: true,
      });
      await copy.focus();
      await page.bringToFront();
      await page.keyboard.press("Enter");
      await expect
        .poll(
          async () =>
            (await page.evaluate(() => navigator.clipboard.readText())).replace(
              /\r\n/g,
              "\n",
            ),
          { timeout: 10000 },
        )
        .toBe(d.exportText);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      await page.screenshot({
        path: `${process.env.CRASH_CAPTURE_DIR || "../tmp/action-policy-browser"}/after-${s.id}-${width}.png`,
        fullPage: true,
      });
    }
  });
}
