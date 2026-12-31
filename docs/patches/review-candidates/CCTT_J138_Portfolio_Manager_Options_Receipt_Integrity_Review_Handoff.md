# J138 — Portfolio Manager options receipt integrity (REVIEW ONLY)

**Status:** Exact code-level regression and optimized CI build passed. Physical desktop/mobile verification pending; J139 follow-on display hardening pending. Not an ordered release, main merge, VPS deployment, risk-policy change, or trading change. Apply only to exact J137 after all preceding review candidates and J129 accepted baseline.

## Verified defects and repair

- Options Fund used invented fallback maximum risk $400 / 2%, plus scout/starter/standard amounts not emitted by its retained policy producer. The actual source constants in `backend/services/options_desk.py` are $1,000 / 5%; these are saved configured caps, not measured active approval or intended trade size. Show only unambiguous retained policy fields with explicit saved-only scope and zero preserved; unknown/conflict stays unknown. No backend constants or risk threshold changed.
- Failed position/order reads can return HTTP 200 and empty arrays with an unavailable receipt. Those were rendered as measured zero/empty. Require paper-route verified source receipt, returned count, identity, order scope and endpoint shape; distinguish pending, failed/unverified and genuinely returned empty. Non-paper or unverified account capital no longer enters total fund arithmetic.
- Previous-session option account/plan/broker receipts could remain visible, and late manual refresh could publish obsolete data. Bind read generation and scope; existing initial independent plan plus coherent three-read broker group and explicit four-read refresh barrier remain. Label retained group during refresh; current arithmetic withheld until new attempt settles. Returned sources not atomic and not execution authority.
- Retained candidate rows cannot donate a current manual-ready risk allocation; existing read-only paths, request counts and timeouts, Public protection, settings and all order behavior unchanged.

| Reference | Before | After |
|---|---:|---:|
| Initial/matching manual options fund GET count | 4 | 4 |
| Request timeout | 20s | 20s |
| New mounted defect cases | 7 failures | 7 passes |

This is a correctness repair, not a measured latency gain. No scan-to-fill or live browser improvement claimed.

## Exact evidence
- Patch `CCTT_J138_Portfolio_Manager_Options_Receipt_Integrity_REVIEW_ONLY.patch`, immutable commit `bb6082adec2c51cfb015be4cff5f47ad4e5fd1b3`, blob `6a70ebbdc3a5e1cbf399e8f9705d703bd1f01798`, SHA-256 `3c937dfb8979623352f472629f72d38d771eeedf80ae495becbffe3428591411`.
- J137 parent filtered source SHA-256 `15a4c99f0d7a13ede12b5150103d1454c327751628db5f8a05dddfa5c29d99a6`; J138 exact 1,019 source paths SHA-256 `9008369bd4a94b6f40b11fb6c1579fb5b0cc27d8552054c2f5ba56a7f4aec001`. Only PortfolioManagerPage.jsx and PortfolioManagerOwnedAudit.test.jsx changed. Forward/reverse check passed.
- Augmented baseline: 7 intended failures and 36 existing passes. Candidate 43/43, six focused and related suites 87/87. Optimized CI build exit 0, compiled successfully; 91 asset ledger SHA-256 `94acef2061d544a75484b3b4877a4e81a6dde2ba2f617a1933113d5f86f79b41`. Focus/build evidence SHA-256 `56786c67c95507e9c851d60cf5a116f0826fec86b6e94a483141491652990271`. Independent full **1,617/1,617 in 79 suites**, 16 disjoint shards zero fail/pending, exact source verified. Raw receipt archive SHA-256 `491669c262c36749dbeddafee68bce2b2d9c5ad9acd7a8fc4fbc370aca5e9b50`. Node 24.24.0, Router 7.18.5, test-only CJS mapper.
- Fixed51 synthetic fixture SHA-256 `e024a0e29d84523fa29186e099d83fda40b69bee7749f10175f9065657d6059f`, 54 runtime assets /2,436,341 bytes (+5,918 B vs J137), same response/observer. Physical timings not measured.

## Remaining release gate
J139 source-only follow-on is staged for malformed optional row values, score/RR/count false-zero, distinct order fill vs limit, and historical recorded/replay readiness context separate from current fund's saved/unbound labels. J138 shared table's historical labels are provisional pending that follow-on. Complete exact regression/build on J139, then sequential physical desktop/mobile browser gate with equal fixture responses, all pages including PM fund options, Learning/Backtest, empty/error and auth scope. No order or active risk changes. Keep J129 last physically accepted.