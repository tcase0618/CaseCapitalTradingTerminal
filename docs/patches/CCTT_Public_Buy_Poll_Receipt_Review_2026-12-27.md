# Public pending BUY receipt review — 2026-12-27
Review-only increment on exact consolidated J + eight preceding increments. No main merge, deployment, broker traffic, or live order/config changes.

## Reproduced and repaired
Public's documented order receipt contains order ID, instrument, side, status, quantity, cumulative filled quantity and average fill price (https://public.com/api/docs/templates/place-equity-order and https://public.com/api/docs/streaming/order-updates). A placement acknowledgement is not a fill.

The previous reconciliation accepted an unrelated order ID/ticker/side, contradictory aliases, malformed cumulative quantity/average, overfill or regressive cumulative fill, and could use that evidence to create local inventory and protective orders. A same-ticker portfolio balance could also promote a pending unrelated order to FILLED. A valid newly observed entry could be immediately closed against the earlier portfolio snapshot.

The patch binds the exact expected order ID, equity symbol/type, BUY side, status aliases, numeric fill and average, and known requested quantity; missing/conflicting/invalid evidence stays unresolved. No protective stop or Lottery fill record is issued from the rejected receipt. A terminal cancellation with a positive valid cumulative fill preserves the actual partial quantity rather than discarding it. A fresh confirmed fill is not overwritten by the pre-poll book. A merely working order cannot acquire attribution from a same-symbol position. Existing independent positions and exit processing stay available; the existing reconciliation health flag reports unresolved observations. Fractional amount orders are not required to carry a whole-share quantity. The existing actual broker-position check continues controlling the forward protective quantity; no new broker call, retry or threshold.

## Verification
27 offline regressions via the actual Public API client and in-memory HTTP transport: 25 failed and 2 passed on the preceding baseline; all pass on corrected version. Scenarios include foreign/missing/conflicting identity; invalid or contradictory quantities/prices; cancellation with/without valid binding; partial fill regression; late portfolio snapshot; working order plus unrelated inventory; valid whole/fractional entries. An independently verified second holding is protected in every test. Full controlled offline suite: 2,834 passed, 14 skipped, 154 deselected, 126 subtests; exit 0. Legacy partial-fill mock updated only to include the order identity fields that the documented broker provides. Independent zero-fuzz replay verified 201 paths, 200 predecessor file hashes checked. No fresh frontend claim (unchanged).

## Remaining boundary
The stale pending TTL cancellation branch executes before the ordinary entry poll; its cancel confirmation and search fallback ambiguity need a separate audit. Do not auto-resend uncertain BUY claims or reconstruct their original PM plan from incomplete intent metadata. Historical fill attribution and actual live loss effects remain unverified. The VPS running SHA and secure signed-in account remain unavailable. No claim of actual savings or production readiness.

## Exact patch
- Name: `CCTT_Public_Buy_Poll_Receipt_Integrity_after_Ack.patch`
- SHA256: `f55332534a34b5ebce472e6291327071d06c4d932ce199008982da917e50e0a2`
- Git blob: `b5e926fe6fbab0d9537af562ed4d94ce81904a68`
- Immutable T-Dot commit: `cc0fd3c7be4edc2952641a2523ef56e924766bc9`
- Apply after `CCTT_Public_Buy_Ack_Identity_after_Preflight.patch` (3be4ad5ca5154074b70cf67de199558a987a8de9), not directly to main.
- Main base e1912bf355d35ea90cb60c1aa492509fa64229f4 remains unchanged; Daily P&L V4 is already on main.

| Before blob | After blob | Path |
|---|---|---|
|064b337075ccb4b8d470b747a4a2042df6e8f113|9ba2b5d3465b4e7bdac89e53b50113b428ab237b|backend/services/public_execution.py|
|77da6bdf21ab2435633b405c6c57f549a0bf2048|6e701cad198e14fcade102eb2cac158ea530b947|backend/tests/test_public_execution_helpers.py|
|new|cfd44b93c633734729f7c897297666590d8deed9|backend/tests/test_public_buy_poll_receipts.py|
