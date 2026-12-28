# CCTT J+31 — News display performance and read-only separation

## Problem and change
Normal news display GETs ran the active producer on a missing/expired five-minute cache, causing the global header and Intel page to trigger up to 31 external feed requests, aggregation, and database writes. The repaired HTTP GET (including force_refresh=true) now reads exactly one retained, versioned lane receipt without any provider calls or persistence. It validates lane, receipt version/time, source-count reconciliation and bounded, unique article identity/ticker format. Missing/legacy/malformed/failed/stale-empty/partial-empty observations remain unknown; saved partial/stale positive rows are visibly labelled. Verified fresh complete empty remains a true zero. Intel's dedicated REFRESH NEWS button explicitly invokes the existing active producer then reads the saved receipt; ordinary mounts/page refresh remain passive. The pre-existing watchdog and Pharma producer calls and POST endpoint remain intact, with unchanged cadence. That cadence may allow older saved news; the UI labels stale data rather than claiming live freshness. No order, portfolio, strategy, or risk logic changes.

## Measured offline workload
Five identical mocked expired-cache cycles: 14 ticker feeds × 2 plus 3 market feeds, 150ms mocked fetch latency and 8ms mock retained read. Median previous active producer versus new passive display: **164.84 ms → 8.83 ms (94.64% reduction, 18.67× lower latency)**, provider calls **31 → 0** each cycle; no display writes. This is an isolated synthetic benchmark, not actual VPS page load or order timing.

## Tests
Backend focused: 13 failures/1 pass before; 14/14 after, including forced GET, old/missing/wrong-lane/future/malformed receipts, all-error and partial states, valid empty and explicit POST. Independent replay 14/14. New frontend explicit refresh regression failed before and passed after; no POST on mount or ordinary refresh. Full backend 3,648 passed, 14 skipped, 154 deselected, 126 subtests. Full frontend 612 passed in 35 suites; 24 workspaces × 144 scenarios, 90 tab interactions, 2,286 simulated reads across 115 routes, zero missing/errors/mutations. Optimized frontend build compiled; static delivery contract passed.

Exact J+30 predecessor verified 228 paths; 229 resulting paths exact across independent zero-fuzz replay. Apply only after J+30 and prior ordered chain. No live changes or verified VPS latency. Early Finding's live unavailable receipt and full live navigation audit remain open. User retains control of actual financial transactions.

Patch SHA-256 d4d05651ff68b6af57205058b89c92931ee1a1c45782f2b9a8663486a514a68b
Git blob 41c469a8d0d124a3f90174266b61acb8339b1b49
cab8347bda5ddc5be1f55e3e37903039958c21a8 63eff8fd6525a5bf28f547ec7c1377a69d97f52f backend/services/news_intel.py
d9ec017249f4086e20385433320ac26d97cf6457 19b6b210a3a0680e4a019b79e1438b273f362fa7 backend/server.py
- a0ab085ebd84efbafc331466193497c392a75da8 backend/tests/test_news_passive_display.py
e254938f916b4b6ecd0ae7e9a40979a4ef98d467 59d394b5bb94c9fd660ef3d88f111a1534e0c975 frontend/src/components/CrtShell.jsx
46db06b3a16e3d08e2dfed9a29a4e57961b3e409 a6a74c42dbdc915ec6a27d062b059bb3effa3068 frontend/src/components/IntelPage.jsx
0eab6f2ad9f03934ae29af839ebbdb899e422ebc b744ca28837ef5d3989c7f9c41f390bb2de6c5c8 frontend/src/components/IntelTabDisplayAudit.test.jsx
