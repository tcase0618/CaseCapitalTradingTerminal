# J+39 passive macro calendar display — December 28, 2026

## Defect reproduced
The shared header, Intel and Macro mount read the active `/v32/macro` producer. On stale/missing evidence this could fetch external Forex Factory XML and write cache records just to display a page. Malformed saved metadata/time/rows could crash or present false fresh data. Baseline 17 failures / 1 pass with mocked cache and provider; existing live-source incidence not established. Header fallback also ignored explicit null next-event and retained receipt freshness.

## Repair
Add `GET /api/v32/macro/saved`, one saved DB read, no external requests or writes, explicit display-only proof. Validate bounded 1,000 rows, exact source/meta/count/time, week boundary, row identity/date/time/sector lists; invalid/missing/failed evidence stays unavailable or historical, not an invented empty feed. Recalculate scoped upcoming rows and warnings. Ordinary header, Intel and Macro calendar loads now use this retained route. The existing producer route, scanner use, ingestion and strategy logic are unchanged. Explicit Macro-page refresh still invokes the original active producer; no replacement automatic refresh schedule added. Without a scheduled or explicit producer refresh the saved calendar can correctly go stale; review that operational dependency before rollout. Macro overview and other Intel feeds are outside this change. Header countdown validates the J+38 receipt and sidebar clock rerenders only its badge; no extra polling. No trade, scoring, thresholds or live settings changes.

## Independent review
Use exact J+38 from [prior handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/bc2514654b04154b5470b34b4ea2a828093186fa/docs/patches/CCTT_Macro_Calendar_Clock_Review_2026-12-28.md), then apply [J+39 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/facfc058dc8e115dd8479a65ebb02219e70a782a/docs/patches/CCTT_Passive_Macro_Calendar_after_Calendar_Clock.patch) SHA-256 c8a0c69340bdda9fe3b9593626ddc98e1ba88a07f38982995d4f351eeb4ccf5e, Git blob d03e7e53ff39d8eaa97e5f449c73142ff0056e31, exact zero-fuzz dry run + apply. 246 combined paths verified. Candidate new 18/18, existing calendar + new 35/35 backend focused and independent replay; 70/70 frontend focused/replay. All 3,732 backend passed, 14 skipped, 154 deselected, 126 subtests; 648 frontend/37 suites, optimized build and static 34 assets. Initial full UI run caught the static API route inventory needed update (144/144 cases flagged the new route); verified actual FastAPI GET registration and updated inventory, full rerun passed 144 scenarios, 24 workspaces, 90 interactions, 2,286 mock GETs, 115 paths, no missing routes, render errors, exceptions or unexpected mutations. No live latency result or runtime claim. Prior live inspection at 22:57 ET Dec28 showed display degraded, gate unknown and Early Finding unavailable on existing browser page; this patch is not a verified cause or live fix. No deployment or order actions.

```text
19b6b210a3a0680e4a019b79e1438b273f362fa7 5f84ce06b8a18220f768363b551ad11c50019192 backend/server.py
- 73dabd501df6368384bd3fff0eee680650b467b2 backend/services/macro_display.py
- a1004d6de2cf06a70589759d832d34eeb37d4e73 backend/tests/test_macro_saved_display.py
59d394b5bb94c9fd660ef3d88f111a1534e0c975 e62dfee75525c67581dc55bbe2a72b072126ae63 frontend/src/components/CrtShell.jsx
9560efca3b486582a5df9907bdef0496a714cbcd 2337743350562be87000d9a2bcc6907e23e57a4d frontend/src/components/IntelPage.jsx
4c8c8931bba4394462f7be4170ed9dd4a3a06459 df3860a0b43f663b2fdd81a43878b227a8753011 frontend/src/components/MacroPage.jsx
a89ffe4ce2ca0215dedc08c95e40d21a3d92cf65 e8328ed46e0249f890bc116252f0bdf7472b510f frontend/src/components/IntelTabDisplayAudit.test.jsx
ffed4af3371f606327c8b800d268bf94cd740940 80bc84e21926fbbfccd0715ccac5fac6ee6b349b frontend/src/components/ResearchDisplay.test.jsx
b5ce8d9285b3e448d2bf87f29eccf9de03d24d52 56fece7a220a01df1be81a62f266858c6b920274 frontend/src/components/ShellAuditOct12.test.jsx
0aca70992737e8c1fdc6bec66e8176c3f4d2d5ea 5dbd659dcbb4018beb798c5aaab6845497b2af88 frontend/src/testFixtures/terminalApiRoutes.json
```
