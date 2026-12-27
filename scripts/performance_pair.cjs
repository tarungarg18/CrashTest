const { chromium } = require("../frontend/node_modules/playwright");
const fs = require("fs"),
  zlib = require("zlib");

async function sample(browser, url) {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto(url);
  await page
    .getByRole("heading", {
      name: "Prepare for your official registration",
      exact: true,
    })
    .waitFor();
  const ready = await page.evaluate(() => performance.now());
  await page.screenshot();
  const data = await page.evaluate(
    (ready) => ({
      citizenHeadingReadyMs: ready,
      navigation: performance.getEntriesByType("navigation")[0].toJSON(),
      paint: performance.getEntriesByType("paint").map((p) => p.toJSON()),
      scripts: performance
        .getEntriesByType("resource")
        .filter((r) => r.name.endsWith(".js"))
        .map((r) => ({
          file: r.name.split("/").pop(),
          transferBytes: r.transferSize,
        })),
    }),
    ready,
  );
  await context.close();
  return data;
}
function assets(directory) {
  return fs
    .readdirSync(directory)
    .filter((n) => n.endsWith(".js"))
    .map((file) => {
      const body = fs.readFileSync(directory + "/" + file);
      return {
        file,
        bytes: body.length,
        gzipBytes: zlib.gzipSync(body).length,
      };
    });
}
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  const samples = { baseline: [], current: [] };
  try {
    for (let i = 0; i < 5; i++) {
      for (const arm of i % 2
        ? ["current", "baseline"]
        : ["baseline", "current"]) {
        samples[arm].push(
          await sample(
            browser,
            arm === "baseline"
              ? "http://127.0.0.1:8044/"
              : "http://127.0.0.1:8042/",
          ),
        );
      }
    }
  } finally {
    await browser.close();
  }
  const result = {
    protocol:
      "Five alternating pairs, fresh browser contexts, installed Chrome, loopback, no throttling. Heading readiness measured before a screenshot flushes paint timing. No provider inference.",
    baseline: {
      assets: assets("tmp/perf-baseline-159/frontend/dist/assets"),
      samples: samples.baseline,
    },
    current: {
      assets: assets("frontend/dist/assets"),
      samples: samples.current,
    },
  };
  fs.writeFileSync(process.argv[2], JSON.stringify(result, null, 2));
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
