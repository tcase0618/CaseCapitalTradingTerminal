# Active native-stop replacement execution / zero-terminal recovery (J+22)
Review-only, December 28, 2026. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No production deployment, live broker requests/orders/settings/restarts. Apply after [J+21 both-terminal zero replacement](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/e628e299af1c23ea9cab99d6c541b56b5f8989de/docs/patches/CCTT_Public_Native_Stop_Replacement_Both_Terminal_Review_2026-12-28.md), following [J+20 consolidated application order](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/4d0999049fb0fb29adf535599a5603b36bc2de55/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_20_2026-12-28.md).

## Evidence
53 new simulated HTTP cases, 26 failed and 27 passed at exact J+21. The confirmed replacement's child UUID could not pass the initial-order intent key check even for valid partial/full or zero-terminal receipts; invalid cases remained locked.

## Repair
- Validate confirmed active child against immutable replacement lineage, original submitted root intent, exact child terms/identity/source/account/owner and later independent matching account book. Reject retired, rejected and duplicate order IDs even if a conflicting symbol is supplied; require optional child linkage/effectiveness and valid closed clock. No invented replacement intent.
- Reuse strict cumulative accounting: exact decimal fill quantity/average/limit, reported gross and actual remaining held, partial replay monotonic with same-quantity price consistency and incremental minimum limit. Track root lineage in partial and terminal receipt; exact stage CAS before root intent transition, final row CAS. Reconciled root may resume solely with matching staged root+child details and fresh exact evidence. Direct gross distinct from posted net P&L; no guessed execution timestamp.
- Zero terminal on confirmed child retains first exact disposition before completing; retry cannot transform it to working or positive. Positive first evidence likewise cannot regress to zero. Full remainder open/uncovered if positive cancellation/expiry or zero terminal; full close only when zero held. No same-pass dispatch, cancel, rearm or stale book overwrite. Independent holding, fractional residual, multiple replacement generations and subsequent separate rearm tested.
- **Release blockers:** any positive executions while replacement is still pending (old/new simultaneous evidence); legacy unbound stop cancellation/handoff; stale book reappearance after prior close, queue clocks, global freshness, real DB and broker continuity, running VPS SHA and live frontend/native build. No live return improvement claim. Do not deploy isolated patch.

## Verification
53/53 new tests; full 3,427 backend passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unchanged, not rerun. Independent zero-fuzz application from exact 213-path predecessor; 214 resulting paths verified.

Patch [CCTT_Public_Native_Stop_Active_Replacement_Fills_after_Both_Terminal.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/503d4314b80522d420018749c7a570aa23499dca/docs/patches/CCTT_Public_Native_Stop_Active_Replacement_Fills_after_Both_Terminal.patch)
- SHA256 529336b1cccc32e3783b08c4429f993285f4eca2479670f891f3954ba185f73f
- Git blob ad7a10d8e74ed4019f6b871bd10e4cfe9bb33e74
- Before / after:
```
22c0e0e2606b528d1c427137a4060b499fb49ca1 19673fbfccf9e785e4bd573a191eaacdb5fa3e6a backend/services/public_execution.py
- 183f2406df578a603c3c5902af69de5ffbab165c backend/tests/test_public_native_replace_active_fill.py
```
