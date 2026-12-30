import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./public-tests",
  workers: 1,
  timeout: 90000,
  expect: { timeout: 15000 },
  webServer: {
    command: '".venv\\Scripts\\python.exe" -m scripts.public_e2e_server',
    cwd: "..",
    url: "https://127.0.0.1:8042/healthz",
    ignoreHTTPSErrors: true,
    reuseExistingServer: false,
    timeout: 120000,
  },
  use: {
    channel: "chrome",
    baseURL: "https://127.0.0.1:8042",
    ignoreHTTPSErrors: true,
    headless: true,
    acceptDownloads: true,
  },
});
