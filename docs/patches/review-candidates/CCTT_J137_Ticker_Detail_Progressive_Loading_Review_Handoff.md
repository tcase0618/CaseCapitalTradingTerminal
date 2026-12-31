# J137 — Ticker Detail independent research rendering (REVIEW ONLY)

**Status:** Code-level full regression verified and optimized CI build passed. Physical desktop/mobile browser gate pending. Not an ordered release, main merge, VPS deployment, or trading change. Apply only to the exact J136 candidate after J129 and J130–J135 review candidates.

## Repair

Ticker detail already starts seven independent GETs; its primary loading shell withheld separately received issuer-bound PM memory and Accountant research until the primary company profile returned. Render the two existing independent cards during primary pending, with explicit saved/advisory read-only evidence and no current quote/execution approval. No invented company profile, price, score, signal or chart while primary is pending. Preserve the normal full profile, actual request paths, 12-second timeout, session/remount ownership, cancellation, and validation. On wrong issuer or rejected response, unavailable remains unavailable; old-session evidence disappears when scope changes.

| Controlled mounted test | Before | After |
|---|---:|---:|
| First independent research evidence | 1,000 ms | 100 ms |
| Primary company details | 1,000 ms | 1,000 ms |
| GET calls / timeouts | 7 / 12s | 7 / 12s |

90% lower deliberately imposed waiting to first research evidence; not actual network/browser paint or scan-to-fill latency. No order/provider/POST changes.

## Exact evidence

- Patch `CCTT_J137_Ticker_Detail_Progressive_Loading_REVIEW_ONLY.patch`, immutable commit `16c0a501bc43b7b91f1aef73208e1b13fb03dbab`, blob `293c37538ba23f92499f4de78fd8a50ecddb716e`, SHA-256 `5ad0cb261796e32a8c319fe25b05c7af4b49334e959f58f6e690c8bd2264a4f2`.
- Exact J136 source SHA-256 `09830d36b12a2bbf18dd27e56a3f0b4a938fea5d47772d337c16f7f93cdcf3ec`; J137 1,019 filtered source paths SHA-256 `15a4c99f0d7a13ede12b5150103d1454c327751628db5f8a05dddfa5c29d99a6`. Only TickerPage.jsx and TickerDisplay.test.jsx changed. Forward/reverse check verified.
- Three intended baseline defects reproduced; independent baseline timing characterization passed and 233/233 focused and related candidate tests directly observed before cloud reset. Those original raw focused logs were lost; do not claim archived baseline logs.
- After reconstructing the identical source from immutable artifacts, root independently ran exact optimized CI build (exit 0, compiled successfully, 91 asset ledger SHA-256 `917ede331cbb218ea45b8633511583d4aa4a9825539bbc120bc31539332ae438`, durable build receipt SHA-256 `7120b0340059191e2f3c0aba101c07884263ee13a9225756735c8c01afacd0b5`) and independent full **1,610/1,610 in 79 suites**, 16 disjoint shards, zero failures/pending. Raw regression receipt archive SHA-256 `a2b725c63ecf14da56eee7ce0820c4f24e2522e943306af0ab3cb6e092896279`. Node 24.24.0, official Router 7.18.5 pair matched lock SRI, test-only CJS mapper.
- Fixed 51-response physical fixture asset bundle SHA-256 `4e0c83cb8d57ae016403ce8e2d8a3eee3fbf50d95174539c9fe79c5a1782c620`; same fixed responses and observer, 54 runtime assets, 2,430,423 bytes (+256 B vs J136). Physical comparison still unmeasured.

## Required next gate

Sequential equivalent desktop/mobile physical browser tests including the actual Ticker Detail route, fault/empty/pending and account scope cases; no layout overflow or unauthorized requests. Keep J129 last physically accepted; no production change or execution authority.