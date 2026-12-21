// Run from frontend after npm run build. Every request is intercepted offline.
const { chromium } = require(process.env.PLAYWRIGHT_MODULE_PATH || "playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");

const latest = "2026-06-08T16:00:00Z";
const hit = {
  at: latest, index: 0, period: "Current session", screen: "Pass",
  signals: ["high_short_interest", "insider_cluster_buy"], score: 6,
  price: 12.31, source: "Synthetic fixture", quoted: "2026-06-08T15:38:00Z",
  average_volume: 3150000,
};
const old = { ...hit, index: 2, at: "2026-06-05T16:00:00Z", quoted: null, period: "Earlier" };
const fixture = {
  latest, as_of: latest, snapshots: 3, latest_count: 1, invalid: 0, duplicates: 1,
  rows: [{ ticker: "DEMO", events: [hit, old] }, { ticker: "FAKE", events: [old] }],
};

async function audit(browser, width) {
  const page = await browser.newPage({ viewport: { width, height: 920 } });
  page.setDefaultTimeout(10000);
  const requests = [];
  await page.addInitScript(() => sessionStorage.setItem("case_capital_terminal_session_v1", JSON.stringify({ mode: "fixture" })));
  await page.route("**/*", route => {
    const req = route.request();
    const url = new URL(req.url());
    if (url.pathname.startsWith("/api/")) {
      requests.push([req.method(), url.pathname]);
      return route.fulfill({ json: url.pathname === "/api/scan/early_finding" ? fixture : {},
        headers: { "Access-Control-Allow-Origin": "*" } });
    }
    if (url.hostname !== "127.0.0.1") return route.abort();
    const file = path.join("build", url.pathname.startsWith("/static/") ? url.pathname : "index.html");
    return fs.existsSync(file) ? route.fulfill({ path: file }) : route.abort();
  });
  await page.goto("http://127.0.0.1:4173/");
  if (width < 500) await page.getByText("More", { exact: true }).first().click();
  await page.getByTestId("nav-early-finding").click();
  await page.locator("summary").first().click();
  await page.getByText("Returned after gap", { exact: false }).first().waitFor();
  assert.equal(await page.locator("summary").count(), 2);
  assert.equal(await page.locator(".terminal-execution-actions").count(), 0);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
  assert.match(await page.locator("summary").first().innerText(), /Quote Stale/);
  if (process.env.UI_AUDIT_SCREENSHOTS) {
    fs.mkdirSync(process.env.UI_AUDIT_SCREENSHOTS, { recursive: true });
    await page.evaluate(() => document.body.insertAdjacentHTML("beforeend",
      '<div style="position:fixed;top:0;right:0;z-index:99999;background:#602044;color:white;font-size:12px">SYNTHETIC TEST DATA</div>'));
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(process.env.UI_AUDIT_SCREENSHOTS, "finding-" + width + ".png") });
  }
  await page.getByText("+ Watch", { exact: true }).first().click();
  await page.getByRole("button", { name: "Watchlist" }).click();
  assert.equal(await page.locator("summary").count(), 1);
  await page.getByLabel("Outcome", { exact: true }).selectOption("Fail");
  assert.equal(await page.locator("summary").count(), 0);
  assert.ok(requests.every(([method]) => method === "GET"));
  requests.length = 0;
  await page.reload();
  await page.getByRole("button", { name: "Saved", exact: true }).first().waitFor();
  const allowed = ["/api/auth/config", "/api/status", "/api/desktop/diagnostics", "/api/scan/early_finding"];
  assert.ok(requests.every(([method, endpoint]) => method === "GET" && allowed.includes(endpoint)), JSON.stringify(requests));
  await page.getByLabel("Period", { exact: true }).selectOption("Earlier");
  assert.match(await page.locator("summary").innerText(), /FAKE/);
  console.log("Early Finding passed at width", width);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  try {
    for (const width of [390, 1440]) await audit(browser, width);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
