# J105 physical Chromium audit — blocked by absent runtime

## Exact artifact and actual checks
- Exact reconstructed J105 source manifest c15dd16a2b9f1956b6a46facbaba671c8c88973f4ac238db9a9789a6b85d7ea2; build compiled successfully in the verified source checkout.
- Build index SHA256 01df0ccd639413b8c2172110dcdc62a0bf487e2f63fc6d0527c95adbc66e6a86; asset-manifest SHA256 bc257805584b22f87375c1091991349e1b744846d97615c7e5a879b152f596d5.
- 67/67 asset manifest paths exist, 31/31 compiled JS bundles parse with Node syntax checker (1,947,954 bytes), exact source route registry equals existing fixture script route list (24/24, ticker parameter expanded AAA). These are artifact checks only, not browser mount/behavior.
- Full J105 FE tests separately passed 914/914 across 50 suites; BE suite 5,555 passed, 15 skipped, 154 deselected, 128 subtests passed. Actual Chromium initial routes, screenshots, responsive overflow, keyboard/focus/Escape, tab interactions and route-ready milliseconds: **0 verified**. A missing browser is not a failure of CCTT frontend.

## Exact blocker
Playwright 1.62.0 driver loaded. /usr/bin/chromium launches wrapper, but /usr/lib/chromium is symlink to nonexistent /opt/codex/browsers/chromium; wrapper attempts /usr/lib/chromium/chromium and exits 127. Local executable search under /opt, /usr, relevant workspace/cache found only wrapper; no Chromium binary or Playwright local browsers found.
Official command dry-run pins Chrome Headless Shell 151.0.7922.34 / v1234:
  PLAYWRIGHT_BROWSERS_PATH=$PWD/J105-browser-cache python -m playwright install chromium --only-shell
Regular download from official https://cdn.playwright.dev/builds/cft/151.0.7922.34/linux64/chrome-headless-shell-linux64.zip returned 403 Site Unavailable. Approved narrower escalation of same official command also returned 403. Both stopped after explicit failure; no other mirrors, network workaround or system changes.

## Rerun once pinned trusted Chrome available
Harness J105-physical-ui-audit.cjs based on existing repository fixture audit (same 24 registered routes, fixtures, plus gate strict local origin, all non-GET/HEAD denied, all external blocked, static-only loopback fallback refusing API). Additional checks 390 and 1440 CSS px, 900 height, 48 direct route loads, existing safe subtabs plus eight scanner tabs, per-route page/body and main widths, action bounds, pageerrors, fixture coverage ledger, screenshots, keyboard search and mobile drawer/Escape/focus, genuine sidebar navigation, local refresh only. Timing captures shell-ready after no suspense loading and path header match with two animation frames; fixture-only, not API/data-ready or production latency. No sample exists yet; no before/after speed comparison.
Run in workspace:
  PLAYWRIGHT_MODULE_PATH=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/site-packages/playwright/driver/package CHROME_PATH=<trusted local chromium executable> node J105-physical-ui-audit.cjs "$(cat J105-verified-dir.txt)/frontend/build" J105-physical-ui-audit-rerun
  python J105-physical-ui-summary.py J105-physical-ui-audit-rerun

Default known fixture payloads match existing audit; unprovided routes return explicit *unverified* empty-object mocks in ledger, not actual API verification. For a separate unavailable-response audit run with UI_AUDIT_UNKNOWN_STATUS=503. Full backend API semantics, live authentication, data values and trading are out of scope. No external network during fixture run; no trade/action controls invoked, no mutation forwarded, no provider traffic. Real browser audit requires installed trusted browser artifact; do not claim perfect frontend from static artifacts or JSDOM alone.

## Separate authorized CUA browser feasibility
A strict loopback-only static fixture server (J105-local-browser-fixture.cjs, verified source index hash as above, CSP self-only, no external connections or mutations, only build assets and mock GET JSON, synthetic preview session) was started locally at http://127.0.0.1:41597. Root's separate authorized cloud-browser surface attempted that exact URL; observed net::ERR_CONNECTION_REFUSED. No request reached fixture server; server was stopped immediately. No exposed port or proxy workaround. Physical browser checks remain unavailable (0/48 initial routes, no interaction or timing observation). User's laptop remains offline per parent.
