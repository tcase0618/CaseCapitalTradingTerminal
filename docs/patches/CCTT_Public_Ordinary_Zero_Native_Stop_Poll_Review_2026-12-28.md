# Ordinary Public native stop polling: zero-fill evidence (J+16)
Review-only, December 28, 2026. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No VPS deployment, broker requests, order actions, or live session. Apply only after the [exact J+15 handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/8940d52469ae7eef7818ba0922b9e24b2dbd9040/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_15_2026-12-28.md).
 
## Reproduction
26 additional tests on exact J+15: 26 failed; 22 invalid ordinary poll cases had returned successful reconciliation (including missing identity, failed/ambiguous terminal, missing fill proof, missing direct response, book mismatch, ownership/intent mismatch). Successful prior reconciliation is not proof that each was counted as fully covered. Direct poll could refresh stale/foreign working evidence or clear terminal status without a reliable zero-fill receipt. No assertion that the cases occurred live.

## Repair
- Persist original stop request/account fingerprint on acknowledged submission and exact working recovery; do not synthesize historical request terms for older rows.
- Ordinary forward-managed zero-fill working/terminal observations require direct original account-specific GET, exact request/identity/terms/expiry, owner and submitted intent, affirmative zero or empty trades, and independent later same-account portfolio inventory and open order list.
- Unknown evidence keeps existing ID, clears checked/verified timestamps, labels coverage unknown and defers a conflicting sell for that holding. Fresh known breach remains reported. Independent holding still receives verified protection. Supported fractional residual remains separately uncovered, not a fabricated full coverage.
- Exact zero-fill terminal stages the existing durable recovery path; same-pass read-only reconciliation, no rearm/cancel. Recovering working evidence from uncertainty also observation-only. Normal already-verified working path retains original ratchet logic; earlier full entry receipt cannot overwrite current inventory before active stop observation.
- Scope is forward-managed zero-fill ordinary polling only. Positive ordinary fill, legacy non-forward cancellation, existing replacement lookup and replacement-origin identity/handoff, and stale book resurrection after terminal close still release blockers. A replacement without its own retained request cannot be certified by the old binding. Legacy managed rows lacking receipt become unknown, not automatically adopted. Existing global reconciliation freshness gate remains unchanged; an unresolved order can degrade global reconciliation health, not because a share is fractional. Do not deploy until operator inventory and legacy migration/recovery are reconciled. No real DB contention or broker continuity tested; no proven P&L/strategy improvement.
- Existing fake tests now supply affirmative zero for known acknowledged stops only; lost acknowledgement exercises retain missing evidence. Entry search conflict fixture now returns actual later book after a stop is created (the original conflict remains).
 
## Evidence
26/26 new tests; 59/59 focused with buy TTL; full 3116 passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unmodified; not rerun. Independent zero-fuzz application to exact predecessor, 206 previous paths checked, 207 resulting paths exact.
 
Patch [CCTT_Public_Ordinary_Zero_Native_Stop_Poll_after_Positive_Terminal.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/91dd4792134c32344d66ec1680e139e4f2a4af84/docs/patches/CCTT_Public_Ordinary_Zero_Native_Stop_Poll_after_Positive_Terminal.patch)
- SHA256 8e2cec249d00a2d7d1e842bb1b6e41e06b0f5d3483ea22edcafd8c15d9d995a2
- Git blob 208288f20f6ce2a86acc2f6b9c3078d7031a7e42
- Changed paths (before / after / path):
```
a1d12c706bbdfef8957ee598d6bfbf0f83786dbb 4b11fc44358145e5c7b77b80d4bded2946dcdd31 backend/services/public_execution.py
af9637568dd44935365a6659bdaa4b6ec5577c77 a4e73d9147164cac4c6c19d97c05cb70e418e8fc backend/services/saved_protection.py
- da41282162661e83ba292b41d5872ebe70c91879 backend/tests/test_public_ordinary_zero_stop_poll.py
4a347ec55f146b6b57196122f1a300d798f99cf6 89706ebf058ca81200afd7e8d65eb928b84149cc backend/tests/test_public_native_stop_ack.py
6436a32ad33031a0840ca953e0fdd029915483b7 e8c0a4df1247cb2c5326e8419cbadcd4289dbc27 backend/tests/test_public_working_stop_recovery.py
aaba2b1b951fabf64f0e685c5570c90d40f03e45 4c3d13580698e2e2af749bab64222b5acf2f86b4 backend/tests/test_rebound_lifecycle_dry.py
d2170da913847f496c5f3ff1c7ddb1fc10eb378c 808afd85049e5546c7e78e7f214d181f928b5ce5 backend/tests/test_public_buy_ttl_receipts.py
```
