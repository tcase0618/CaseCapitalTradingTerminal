# Ordinary managed Public native-stop positive execution (J+17)
Review-only, December 28, 2026. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No VPS deployment, live broker calls, orders, settings or restarts. Apply only after [J+16 ordinary zero-fill polling](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/4342124741bcba9dc8492dbefc8cf9b143c98aca/docs/patches/CCTT_Public_Ordinary_Zero_Native_Stop_Poll_Review_2026-12-28.md), following the exact J+15 handoff.

## Reproduction
47 new simulated tests against the exact predecessor: 46 failed, 1 passed. 31 invalid scenarios reported successful reconciliation; five other invalid scenarios still certified the prior working stop. These are replay conditions, not live incident attribution. The older path could treat a cumulative positive execution as enough to update inventory/proceeds or end a stop without later matching account/position/order evidence, including conflicting aliases, missing identity or average, and an adverse book.

## Repair
- Ordinary forward-managed stop needs its retained original request/account/owner identity, the exact direct account-specific receipt and an independent later complete matching account book. No old portfolio fallback.
- First valid positive direct observation is CAS-staged as an immutable lower bound on quantity/gross and exact terminal status if terminal. It does not itself change inventory or cash. Existing bound recovery then checks the submitted intent, request terms and expiry, cumulative fills/average, optional trade rows, exact position remainder and open-order membership.
- A later retry cannot regress quantity, change same-quantity average, report zero, or admit incremental execution below original limit. Terminal first observation must repeat exactly. Confirmed partial progression and final fill use existing staged cumulative receipt/intent/final-row proof. Lost staging response is recoverable without dispatch. An unchanged row after failed staging has its old working certification revoked; if DB is unavailable no durability claim is made.
- Full closes only at exact zero; positive cancellation/expiry or fractional residual stays open, unprotected remainder visible. Direct gross is not posted net P&L, no invented actual fill time. Same pass no new submit, cancel, replace, or old inventory import. Independent holding still verified. Legacy lacking an original request or exact historic partial receipt stays unknown, no guessed accounting.
- Scope ordinary forward-managed positive execution only; legacy non-forward paths, pending replacement lookup/ack/handoff, stale post-terminal book resurrection, real broker/DB contention and live verification remain blockers. Prior global reconciliation freshness gate unchanged; no blanket fractional exclusion. Do not deploy unreviewed. No strategy, net-return improvement, or actual live order claim.

## Verification
47/47 new cases, full 3,163 backend passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unchanged (not rerun). Independent zero-fuzz application from exact 207-path predecessor, 208 result paths matched.
 
Patch [CCTT_Public_Ordinary_Positive_Native_Stop_Poll_after_Zero.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/d73131d1089e50ed647bd64d32ef665ee368250e/docs/patches/CCTT_Public_Ordinary_Positive_Native_Stop_Poll_after_Zero.patch)
- SHA256 9bad6804b5683ad629fb6fc334f650e5d52a9d9d574b1bdd1e5216fd8ed3edbb
- Blob 77765133c32d8ca56451b2d868efdd4945507b3d
- Changed paths (before / after / path):
```
4b11fc44358145e5c7b77b80d4bded2946dcdd31 fe418e2aa17bac084fcdfed8b3c76d5456cf8ca1 backend/services/public_execution.py
- 649ce53ce6905601da48b446bee2d8e8a87f18a3 backend/tests/test_public_ordinary_positive_stop_poll.py
```
