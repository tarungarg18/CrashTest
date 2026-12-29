import { defineConfig } from "@playwright/test";
export default defineConfig({
  webServer: process.env.CRASH_E2E_FIXTURES
    ? {
        command: '".venv\\Scripts\\python.exe" -m scripts.e2e_server',
        cwd: "..",
        url: "http://127.0.0.1:8040/__test/config",
        reuseExistingServer: false,
        timeout: 120000,
      }
    : undefined,
  testDir: "./tests",
  workers: 1,
  timeout: 240000,
  expect: { timeout: 180000 },
  use: {
    channel: "chrome",
    baseURL: process.env.CRASH_E2E_FIXTURES
      ? "http://127.0.0.1:8040"
      : process.env.CRASH_TEST_URL || "http://127.0.0.1:8000",
    headless: true,
    acceptDownloads: true,
    viewport: { width: 1440, height: 980 },
  },
});
