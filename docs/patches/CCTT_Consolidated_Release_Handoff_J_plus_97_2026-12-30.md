# CCTT J+97 — vertical spread leg binding and historical full-lot receipt proof

Review-only J97 patch derived from the exact J96 reviewed source, independently reconstructed and compared. No live provider or broker calls, order placement, settings, VPS deployment, restart or main merge. J96's selector speedup and independently qualified PM mandates remain; J97 repairs the existing downstream option spread logic and legacy retired-Alpaca outcome attribution. Do not apply to bare main or promote live without ordinary review and exact runtime verification.

## Options spread: direct defect, reproduced before repair
J94 and exact J96 selected a short OCC leg outside the long leg's expiry and reported the long expiry while calculating same-expiry vertical max gain/loss. Synthetic ABC long Feb 3 2027, short Mar 30 2027, reported Feb 3. J97 binds *both* raw quotes to exact OCC root, right, expiration, strike and direction, rejects contradictory aliases and duplicate receipts and crossed/one-sided/missing quotes, requires actual positive midpoint debit less than width, no fabricated $0.05 minimum. It chooses the best eligible same-expiry short, or reports no supported spread; the existing primary selection and independent single-leg discovery are untouched. Both legs' bid/ask and quote-time diagnostics are retained with MIDPOINT_RESEARCH_ONLY label, not execution authority. Existing Options Desk multi-leg execution block is unchanged. Mock Public combined-quote request uses exact selected contract IDs and matching requested root; no actual provider response verification. Older retained spread display records are not rewritten; they remain unpriced/unsupported in research, no live spread authority.

| Controlled replay | J96 | J97 |
|---|---:|---:|
| 84 candidate cases: valid spread | 21 | 42 |
| Invalid spread | 63 | 0 |
| No supported spread | 0 | 42 |
| Batch total | 204.43 ms | 148.07 ms |
| 84 valid chain rows, median | 7.701 ms | 7.849 ms |
| 84 mixed chain rows, median | 5.479 ms | 5.830 ms |

All existing valid ordinary payoff fields and chosen short are exactly equal. Tiny valid-path validation overhead +0.148ms, mixed +0.351ms; no overall scan-to-fill speed claim. Same-workload 31 interleaved repeats, p95 valid 18.511→12.626ms; mixed 6.321→6.559ms (host tail variability). 28 new regressions, 27 failed before and all pass after in 291 focused tests plus 2 subtests. Include explicit expiry/right/root/strike alias, crossed and malformed markets, fake minimum, unsupported debit, conflicts, fractional strike, requested root and synthetic combined quote request. Offline venv pandas 3.1.2; exact pin 3.0.2 not installed.

## Historical Alpaca full-lot truth and shadow evaluation
The historical resolver pooled every matching same-ticker sell after entry, let proposed price replace absent buy fills, double-counted identical broker receipts and could label a partial sale as a complete realized outcome. J97 requires unique exact returned buy identity, actual price and filled quantity, strict receipt timing, no visible overlapping prior or intervening buy, full sold quantity (fractional amounts compared exactly), valid unambiguous sell IDs, and stops at the next cycle/retained close. Identical repeated receipts deduplicate; conflicting IDs, bad clocks or malformed actual amounts are unverified. Exact Fraction arithmetic for retained quantity/value, versioned durable entry/exit receipt validation. A legacy label alone cannot qualify for shadow learning; retained display returns remain historical diagnostics, prior complete valid v2 receipt survives a later bounded broker window lacking it. No retired Alpaca buy or sell activation. Bounded returned order history cannot prove invisible account history, and broker base namespace is not a verified account identity across different accounts on the same host; overlapping or insufficient evidence is unverified.

| 84 synthetic same-symbol lot closures | J96 | J97 |
|---|---:|---:|
| All valid verified | 84 | 84 |
| Mixed verified | 84 | 63 |
| Incorrectly verified mixed returns | 42 | 0 |
| Mixed mean from verified rows | +33.125% | +15.000% |
| Valid median resolve time | 0.689 ms | 7.961 ms |
| Mixed median resolve time | 0.700 ms | 10.169 ms |

These are deliberately synthetic prices, not actual performance or a backtest edge. Mixed contains 42 valid complete cycles, 21 partial or incomplete and 21 with subsequent unrelated cycles. All 42 wrong verified values corrected: exclude 21 incomplete, correctly bind 21 complete. This is a necessary receipt-integrity cost in historical shadow reporting, not an order submission path. Focused 97 passed, five direct J96 failures reproduced; tests include exact fractional receipts, duplicate/ambiguous order identity, timing, tampered persisted outcome, malformed quotes, legacy unknown and safe re-repair. Current model uses existing entry/exit risk gates, not any new score or allocation threshold.

## Exact review stack
Patch CCTT_Strategy_Options_Spread_and_Lot_Receipt_Proof.patch
SHA256 5f20b012757010a29df1b0af784ef9c3d9de9e78e06abbe17d40da85a598dbe0
Git blob a8d2456474f00848906a4c5159a0e9dc838ff05a
9 changed paths; 427 cumulative-path manifest SHA256 6f799d66a7284067179a76794c94a6ce4ac638e803fe1b42800f6ea694c4df8d; 885 filtered source manifest SHA256 683f3772fec901a1caff10f36a4d6f1b0dd41e0cc68ff5be30e7342d8aa6b5fb. Independent exact reconstruction from J96 passed git apply.

## Final integrated verification
5,168 backend tests passed, 15 skipped, 154 deselected, 128 subtests passed; 780 frontend tests passed across 41 suites, optimized production build compiled. Exact filtered source manifest (885 files) rechecked after both suites and build. Immutable T-Dot patch commit 70803b267f0b570d34188a19e2b51be72e34c97a verified remote content and blob. No main change; no VPS/runtime verification or production action.
