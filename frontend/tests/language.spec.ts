import { expect, test } from "@playwright/test";

test("mobile language switch works from the keyboard", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const selector = page.getByRole("combobox", { name: "Language", exact: true });
  await selector.focus();
  await page.keyboard.press("ArrowDown");
  await expect(page.getByRole("combobox", { name: "भाषा", exact: true })).toHaveValue("Hindi");
  await page.keyboard.press("ArrowDown");
  await expect(page.getByRole("combobox", { name: "Bhasha", exact: true })).toHaveValue("Hinglish");
  await page.keyboard.press("Tab");
  expect(await page.evaluate(() => document.activeElement?.tagName)).toBe("SUMMARY");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
