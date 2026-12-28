# Public stale BUY cancellation and duplicate fallback review — 2026-12-27
Review only; tenth increment after consolidated J. No live broker requests, orders, settings, main merge, VPS deploy or restart.

## Evidence and repair
Public's [cancel-order documentation](https://public.com/api/docs/resources/order-placement/cancel-order) explicitly describes an async DELETE acknowledgement with no body; confirmation requires a subsequent GET. Its [Get Order V2 reference](https://public.com/api/docs/resources/order-placement/get-order-v2) distinguishes working, partial, pending-cancellation, cancelled, rejected and filled states. Order updates can include trades before cancellation.

Previous TTL handling dispatched DELETE before observing an entry's current status and accepted a cancellation-shaped response without binding it to the expected order. An already filled/partially filled order could be cancelled or closed locally; a foreign or ambiguous acknowledgement could expire a live entry. The earlier search/portfolio fallback could also choose the last of contradictory duplicate orders, allowing an incorrect local fill and protection.

Corrected: direct exact BUY equity receipt before any TTL cancellation; account-scoped original deterministic UUID and conditional persisted cancellation claim; no cancellation when already filled, partial, terminal, transitional, foreign, or only fallback-observed. A valid unambiguous fallback still permits discovery of an existing positive fill when initial direct GET is unavailable. Only a subsequent directly observed, bound terminal receipt with no execution may close/expire an attempted cancellation. A partial/full race is reconciled as inventory, not a zero position. A timeout is followed by the same direct read; an unresolved durable attempt is not automatically cancelled again or resubmitted as a new BUY. Pending-cancel with actual cumulative fills still records those fills and preserves separate protection, with unresolved health. Null no-fill quantity is allowed when explicitly returned; absent quantity, positive average or trades inconsistent with zero cannot establish terminal zero. No stale pre-cancel fallback is used as post-cancel confirmation.

For entry fallback only, duplicate contradictory identities or failed envelopes in one source are excluded. Equivalent duplicates remain usable, later unambiguous search can supersede earlier portfolio observations, and exact direct GET can resolve a disputed fallback. Existing exit index and Grade-A SELL logic left unchanged.

## Verification
33 actual in-memory HTTP regressions: preceding version 28 failed/5 passed, candidate all passed. Included no-cancel for already filled or partial, foreign ID/side, unknown GET, pending-cancel, conditional claim failure, incorrect original UUID; foreign/empty acknowledgement, missing direct confirmation, confirmed timeout, unresolved timeout, partial/full fill racing cancellation, explicit null vs missing quantity, independently verified second holding and duplicate search/portfolio cases (including order-ID case difference). Full controlled offline suite **2,867 passed, 14 skipped, 154 deselected, 126 subtests**, exit 0. No frontend changes or new frontend test claim. 201 predecessor source/test paths hash-verified; independent zero-fuzz application reproduces 202 exact paths.

An unresolved cancel claim deliberately remains visible/pollable rather than generating repeated requests; no operator recovery or automatic resubmission is added. Uncertain historical BUY intents do not retain complete original PM plans; they cannot safely be reconstructed as managed positions from a broker lookup alone. No proof of historical loss attribution. Live running SHA and account access remain unverified.

## Exact patch
- `CCTT_Public_Buy_TTL_Cancel_Receipt_after_Poll.patch`
- SHA256 `b876680a0f3e9689fbd7cfd23df6f051f06f25ee89d010923e7e12a7b9e90adf`
- Git blob `65c588a9fd399b0f917dfa39f6bffd2f2fb11c37`
- Immutable T-Dot patch commit `e8ed63f90d6cca080eb5c2e2dc5e553dd98574de`
- Apply after `CCTT_Public_Buy_Poll_Receipt_Integrity_after_Ack.patch` (cc0fd3c7be4edc2952641a2523ef56e924766bc9), not directly to main.
- Main baseline e1912bf355d35ea90cb60c1aa492509fa64229f4 (Daily P&L V4 already present).

|Before blob|After blob|Path|
|---|---|---|
|9ba2b5d3465b4e7bdac89e53b50113b428ab237b|18244a2c7c8f075cdc5aa93ac017a3185b406ec1|backend/services/public_execution.py|
|new|d2170da913847f496c5f3ff1c7ddb1fc10eb378c|backend/tests/test_public_buy_ttl_receipts.py|
