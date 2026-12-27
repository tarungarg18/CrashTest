const { chromium } = require("../frontend/node_modules/playwright");
const fs = require("fs"),
  zlib = require("zlib");
(async () => {
  const b = await chromium.launch({ channel: "chrome" });
  const runs = [];
  try {
    for (let i = 0; i < 5; i++) {
      const context = await b.newContext();
      const p = await context.newPage();
      await p.goto(process.env.CRASH_TEST_URL || "http://127.0.0.1:8030/");
      await p
        .getByRole("heading", {
          name: "Prepare for your official registration",
          exact: true,
        })
        .waitFor();
      await p.evaluate(
        () =>
          new Promise((resolve) =>
            requestAnimationFrame(() => requestAnimationFrame(resolve)),
          ),
      );
      runs.push(
        await p.evaluate(() => ({
          citizenReadyAfterPaintMs: performance.now(),
          navigation: performance.getEntriesByType("navigation")[0].toJSON(),
          paint: performance.getEntriesByType("paint").map((p) => p.toJSON()),
          scripts: performance
            .getEntriesByType("resource")
            .filter((x) => x.name.endsWith(".js"))
            .map((x) => ({
              url: x.name.split("/").pop(),
              transfer: x.transferSize,
            })),
        })),
      );
      await context.close();
    }
  } finally {
    await b.close();
  }
  const assets = fs
    .readdirSync(process.env.PERF_ASSETS || "frontend/dist/assets")
    .filter((n) => n.endsWith(".js"))
    .map((n) => {
      const data = fs.readFileSync(
        (process.env.PERF_ASSETS || "frontend/dist/assets") + "/" + n,
      );
      return { file: n, bytes: data.length, gzip: zlib.gzipSync(data).length };
    });
  fs.writeFileSync(
    process.argv[2],
    JSON.stringify(
      {
        protocol:
          "Five new browser contexts, loopback Chrome, no throttling, wait for citizen heading and two animation frames",
        assets,
        runs,
      },
      null,
      2,
    ),
  );
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
