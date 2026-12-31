# J139 — PM Options row integrity (REVIEW ONLY)

Exact code-level full regression and optimized build passed. Physical desktop/mobile verification pending; not an ordered release, main merge, deployment or order change. Apply only on exact J138 candidate, after preceding J129–J137 evidence.

## Defects fixed

Retained candidate and broker row receipts verify identity/count but do not authenticate every optional cell. Nested strategy/data quality/contracts or broker status/quantity/type objects reached React rendering and could crash Portfolio Manager. Missing, malformed and boolean values could become fabricated zero scores/RR/contract counts. Order filled average of zero was overwritten by limit price. Preserve returned row identity and exact count, render malformed/missing fields UNKNOWN and actual zero as zero. Explicit position entry vs reported order fill average and limit price. Historical Learning/Backtest readiness is strict recorded/replay only, never current approval; Fund remains SAVED ONLY/UNBOUND. J138 follow-on label issue addressed. Existing GET paths, group, scope, requests, 20-second timeouts, order/active policy unchanged. No measured scan-to-fill or browser performance improvement.

## Exact evidence

- Patch `CCTT_J139_PM_Option_Row_Integrity_REVIEW_ONLY.patch` immutable `03e48c19d2766a9d42ea5698e9b5166f54add11f` blob `71904c57dd88870c37e218faa9d30c27d6832b39` SHA-256 `135e0eb4398abef5b6ee6a7da2c2eed00226fa6addb2ddb9ba4d4de192ada439`.
- Parent J138 `9008369bd4a94b6f40b11fb6c1579fb5b0cc27d8552054c2f5ba56a7f4aec001`; J139 exact 1,019 source paths `ceaf6163fc6c303ddfcd0eb443b1c1e6491efe39939cb4a410f11ddbe1987905`. Only PortfolioManagerPage.jsx and PortfolioManagerOwnedAudit.test.jsx. Forward/reverse exact.
- Augmented baseline 3 expected failures, 43 previous passes; candidate 46/46, six related suites 90/90; optimized CI build exit0, 91 asset ledger SHA-256 `367a2c35ddea798f7d57e41f1634cd2768f4e0879e6a9c7ff774d188242e1207`. Focus/build evidence SHA `ee05019a51232a1c2f74856e08e6f86190e3e08fa0f3b5f4224fd773b9f04c64`. Independent full **1,620/1,620 across 79 suites**, 16 disjoint shards, zero failed/pending; exact source post-test. Raw regression archive SHA-256 `f5a54f12b64cfd2575151714e3173b4a6c17f2636d573aff00af3fac36f782b9`. Node24.24.0, Router7.18.5, test-only CJS mapper.
- Fixed51 synthetic fixture SHA `cab60dc8f515abc0e34aeaf438072cd270e4cb7411254ccf69f6fc47f6835130`, 54 runtime assets /2,437,771 bytes (+1,430 B vs J138). Same responses/observer, physical timing unmeasured.

Next gate: equivalent desktop/mobile physical routes including PM Options Fund, Learning and Backtest, nested malformed/empty cases, account scope, no unauthorized requests or layout overflow. J140 separately scopes equity sandbox request and stale results; pending. Keep J129 last physically accepted. No live order/change.