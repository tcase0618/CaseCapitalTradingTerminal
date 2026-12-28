# Pending replacement native-stop execution — offline review, 2026-12-28

**Review-only; do not deploy independently.** This is the 23rd sequential increment after exact consolidated J. Base main e1912bf355d35ea90cb60c1aa492509fa64229f4; apply J and increments 1–22 in documented order. Immediate predecessor: active replacement fill patch 503d4314b80522d420018749c7a570aa23499dca. 

## Reproduced fault
A native stop replacement acknowledged asynchronously may be partially or fully executed before the first confirmed working observation. The prior implementation required the child to have first been observed working (or terminal with zero fills). The already-executed child remained pending; even legitimate filled or partly cancelled orders could not be reconciled. 26 of 53 synthetic tests failed on the exact predecessor; 27 negative/guard cases passed. These are fake HTTP and synthetic holdings, not live trade incidents or attributed losses.

## Repair
- Require the original exact UUID's explicit REPLACED and zero execution, valid optional relationship/clock, immutable replacement request and exact child UUID, terms, account, status, cumulative quantity and average. A child partial, full, positive CANCELLED/CANCELED or EXPIRED is not a working acknowledgement.
- A later independent complete same-account inventory/open-order book must agree with remaining quantity and child status. Reject old/rejected/competing/duplicate identities, wrong account, conflicting quantities and invalid relationships. Recheck owner and original submitted intent.
- Conditional row adoption transfers ownership to the child with exact request lineage and a locked first positive observation; no inventory decrement or proceeds posting at adoption. Root lineage accepts this only as the final locked generation with its matching durable observation. Existing cumulative root-bound recovery gets another independent book, applies partial or terminal receipts idempotently using the original intent, and keeps accounting pending posted history. Terminal residual is not claimed protected. No same-pass submit/rearm/cancel for that holding.
- Repeated partial, partial-to-terminal, multiple generations, fraction residual, independent positions, missing second book, lost and failed adoption/stage/intent/final CAS and inconsistent evidence covered. Positive original execution remains unresolved and locked; it requires a separate dual-order reconciliation. Legacy unbound cancel/handoff, stale resurrection, queue clocks and actual Public continuity remain release blockers.

## Verification
53/53 new fake HTTP regression cases pass, baseline 26 fail/27 pass. Full offline backend 3,480 passed, 14 skipped, 154 deselected, 126 subtests passed. Existing frontend unchanged (previous 603 tested and build; not rerun this increment). Independent zero-fuzz replay from exact predecessor verifies 215 paths. No VPS, main, settings, order or broker activity. Zenbook offline, previously authorized read-only live audit still pending.

- Patch: [CCTT_Public_Native_Stop_Pending_Replacement_Fills_after_Active.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/7277c93855d2b9011b630c889977716265ab5453/docs/patches/CCTT_Public_Native_Stop_Pending_Replacement_Fills_after_Active.patch)
- SHA256: dc16ddb7ead6f61f973103931f52e58409fc033cb1ef3e3659ec63cd4ccb1253
- Git blob: bedf96a5f21743d996cefcee0194591cee59e034
- Changed source: backend/services/public_execution.py 19673fbfccf9e785e4bd573a191eaacdb5fa3e6a → e2d811c18a6e0f6fc6ba3dbe5b920fd125436f33
- New test: backend/tests/test_public_native_replace_pending_fill.py ab20b592a340785dbf936855f9d49a557faca8c5

No strategy, sizing threshold, active schedule, or live order authority changed. This is execution receipt integrity, not evidence of a profitable trading edge.
