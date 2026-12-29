# J+38 Macro and Intel calendar display receipt — December 28, 2026

## Reproduced defect
The retained Forex Factory response could show CURRENT when fetched_at was missing, malformed, naive or future, or when coverage_end was missing. A cached 48-hour warning list remained unchanged as dates passed or entered the horizon; the claimed next event was not checked against the received rows. This is a UI evidence defect, not a verified live incident. The 16 new isolated tests all failed against exact J+37 before the repair.

## Changes
Require an explicitly zoned, nonfuture fetch clock, bounded 15-minute age, matching Forex Factory source and a future valid coverage boundary. Explicit fresh/empty status must match received rows. Recompute upcoming timed rows and imminence on the existing local 30-second clock, remove passed rows, and avoid treating untimed rows as imminent. Require coverage and requested-through timestamps to actually extend across the current 48-hour warning horizon. Warnings are counted from verified received rows with explicit sector lists, not the frozen warning list; unknown evidence is not measured zero. Bind the next release to received evidence and respect explicit null. Legacy unverified rows remain visible without current timing claims. Retained event history is not mutated. No new fetches, strategy or risk changes, no broker, execution, settings or production changes.

## Exact replay
Apply to exact J+37 per [immutable handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/21cf9de07a900c41dec2611c976642fc0a68809a/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_37_2026-12-28.md), zero-fuzz dry run and application. Do not reapply older patches. [J+38 immutable patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/ba1fdb4fb95070bac20121f7e929420b0ca68c47/docs/patches/CCTT_Macro_Calendar_Clock_after_Spread_Watch.patch), SHA-256 e11e1951f7a833b88439295ed76ac18797e28d73e52ec157581bd60d41c9da64, Git blob d03df9312f92c04b16c6e596e07f4c6d1eba0e3e. Independently applied and verified 244 combined ledger paths; backend 369 files byte-identical to J+37. Isolated 16/16 pass, focused and independent replay 45/45. Two actual component regressions cover Intel clock expiry and Macro malformed receipt, with no new provider calls or POST during timer. Full frontend 646/37 suites, optimized build/static 34 files; 144 mock scenarios, 24 workspaces, 90 interactions, 2,286 GETs on 115 paths, zero render errors, exceptions, missing routes or unexpected mutations. Prior exact 3,714 backend tests unaffected; no new backend suite claimed. Live frontend, Windows/native build and runtime not verified. Review only; no deploy.

```text
ec8c8013148db4a0cfd03a4b311ce743803291ea 2931e0a782d03c475394a1f1d4a83b044172c8fd frontend/src/components/CalendarEvidence.jsx
- 5ada292d71293da16ec0db80f7dbafcbf1db768a frontend/src/components/CalendarEvidence.test.js
4b35c3e431496b2e4385c7dd0155eb9a3910b7f1 4c8c8931bba4394462f7be4170ed9dd4a3a06459 frontend/src/components/MacroPage.jsx
a6a74c42dbdc915ec6a27d062b059bb3effa3068 9560efca3b486582a5df9907bdef0496a714cbcd frontend/src/components/IntelPage.jsx
f1a9249862ec49ae0460e25f7d83d54a0fa67d6a ffed4af3371f606327c8b800d268bf94cd740940 frontend/src/components/ResearchDisplay.test.jsx
b744ca28837ef5d3989c7f9c41f390bb2de6c5c8 a89ffe4ce2ca0215dedc08c95e40d21a3d92cf65 frontend/src/components/IntelTabDisplayAudit.test.jsx
```
