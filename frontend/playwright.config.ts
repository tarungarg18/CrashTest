import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 240000,
  expect: { timeout: 180000 },
  use: {
    channel: "chrome",
    baseURL: process.env.CRASH_TEST_URL || "http://127.0.0.1:8000",
    headless: true,
    acceptDownloads: true,
    viewport: { width: 1440, height: 980 },
  },
});
