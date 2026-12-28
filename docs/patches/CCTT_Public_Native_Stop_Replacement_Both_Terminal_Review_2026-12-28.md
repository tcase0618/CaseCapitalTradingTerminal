# Exact both-terminal zero-fill native-stop replacement (J+21)
Review only, December 28, 2026. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No production deployment, live broker request, order, restart or setting change. Apply after [J+20 consolidated handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/4d0999049fb0fb29adf535599a5603b36bc2de55/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_20_2026-12-28.md).

## Evidence
59 new mock-HTTP cases on exact J+20, 20 failed/39 passed. Previous version intentionally left this disposition unresolved. [Public Get Order](https://public.com/api/docs/resources/order-placement/get-order) documents REPLACED and terminal statuses and cumulative execution fields; [Replace Order](https://public.com/api/docs/resources/order-placement/replace-order) is asynchronous. Documentation only.

## Repair
- v1 exact pending replacement, original bound root/lineage, owner, account, staged payload. Direct original REPLACED zero and exact new CANCELLED/CANCELED/EXPIRED/REJECTED zero (not merely HTTP response, missing lookup, or any positive execution). Verify optional link/effectiveness, supplied times and conflicting aliases; use later complete same-account book with exact unchanged holdings and neither original, replacement, prior retired/rejected nor competing open orders.
- Persist exact retained terminal receipt **before** conditional root intent reconciliation. Only the original root intent is transitioned; no invented replacement intent. Resume a reconciled root only with the exact durable terminal stage and freshly matching direct and book proof. Lost stage/intent/final responses and conflicting later terminal statuses tested. Final CAS clears pending and both managed IDs, preserves lineage and historical receipt, full remaining quantity explicitly unprotected. No quantity, cash or proceeds changes.
- No cancel/rearm/replace on confirmation pass; next independent reconciliation may validly rearm from the exact last order ID. Multiple generations, independent holding, fractional residual and lost ACK verified. Prior original working + rejected replacement path preserved, no old/new positive receipt silently treated as zero.
- **Release blockers:** any positive fills during pending replacement; ordinary active replacement zero-terminal or positive execution needs lineage-aware root-intent accounting; legacy handoff/cancellation, stale-book resurrection, queue clocks, actual broker/database concurrency, current VPS SHA and live frontend remain unverified. No profitability claim. Do not deploy as a complete lifecycle.

## Tests
59/59 new; 211 focused with prior replacement suites; full 3,374 backend passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unchanged, not newly rerun. Independent zero-fuzz application from 212 exact predecessor ledger paths; 213 result paths verified.

Patch [CCTT_Public_Native_Stop_Replacement_Both_Terminal_after_Rejected.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/d5ed6f3f26e90501b7b4e5b5a9e8bb7a044611a9/docs/patches/CCTT_Public_Native_Stop_Replacement_Both_Terminal_after_Rejected.patch)
- SHA256 eacc7cc88ffb0f970aa63e2ebc32770ca0f1f2af3ad36811a47101468aaba88a
- Blob 4082e7ec60d21c9be73f3b5255352fa28e3a63e0
- Paths before / after:
```
3eab74061b42b8c1dfb6b3ea1e8b235b8d81f10b 22c0e0e2606b528d1c427137a4060b499fb49ca1 backend/services/public_execution.py
- 661791af089f9e532ced76285a948bc125f90545 backend/tests/test_public_native_replace_terminal.py
```
