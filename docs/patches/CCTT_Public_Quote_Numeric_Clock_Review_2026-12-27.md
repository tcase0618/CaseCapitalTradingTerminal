# Public quote numeric and clock integrity — exact offline review, Dec 27 2026

## Prerequisite
Apply after consolidated J (`c0923c49115e7e465d2c5f9a267a449ecc2bfc86`), followed in order by Claude analysis, catalyst timing, Public BUY receipts, stale retry receipts and Public execution quote identity (last immutable patch `610748ebce22c1b6310a0304b2fba337b2cf3901`). Do not apply to main directly or combine with the older full canonical stack.

## Reproduced failure and repair
All tests use offline fake provider/transport, not real orders. Three actual mock buy paths accepted conflicting numeric or side-clock evidence: initial bid alias conflict, initial bid timestamp conflict, and final ask alias conflict (each submitted one mock buy at $2). Corrected paths submit zero. Normalized price aliases are preserved rather than overwritten. Public execution checks each supplied non-null alias for positive finite numeric value (not a boolean), and rejects disagreement. Bid/ask timestamp aliases must represent the same timezone-qualified instant per side; oldest side governs freshness. Legacy generic or executable timestamps cannot be naive or contradictory. A separately valid last-trade reference may still price a resting protective sell limit when the bid/ask is invalid; no guaranteed fill is asserted. Cached ratchet references undergo the same numeric/time validation. Nonfinite midpoint or scaled-price overflow no longer yields a quote or crashes protective refresh. The bad symbol is isolated and a valid unrelated holding remains priced. No changes to risk thresholds, session rules, provider call count, or order-routing behavior for valid quotes. Existing SDK display timestamp is not execution authority.

21 new tests: 18 fail and 3 pass prior baseline; all pass corrected. Full cumulative backend 2,759 passed, 14 skipped, 154 deselected, 126 subtests passed, exit 0. Prior focused run 217 passes before five additional regression tests. Frontend unchanged (prior J 603 tests/build, not rerun here). Verified 195 exact prior source/test hashes, 3 changed paths clean zero-fuzz independently replayed; unchanged prior identities checked. No proof these defects caused an actual trading loss. No production access, deployment, broker orders, or main change.

Patch: `CCTT_Public_Quote_Numeric_Clock_Integrity_after_J_Claude_Timing_Buy_Retry_Identity.patch`
Immutable commit: `69064097575be253a357ba53e877b8c2015fdef5`
Blob: `d5977c9a257fb9b28edc7192550b36c42b438955`
SHA256: `c8e9a2b793e443f332e7ac6078cb8d35aa2cafed625f4e5f41b5b7aa484fcc7c`

| Prior blob | Corrected blob | Path |
|---|---|---|
|31c669e5f3fe9fef71d3e75b21a979a134766049|737bd7964f99c1c96914834f99ba9d13b72b68d8|backend/services/public_api.py|
|3236f38db9bd600926dcd05a640c74e6eb40c397|72251459e5624bc556d12e9bdb54275251c946a0|backend/services/public_execution.py|
|new|d59e6a90c9c1c0b6bc5a03fad797036aac777e33|backend/tests/test_public_quote_numeric_clock.py|

Main remains e1912bf355d35ea90cb60c1aa492509fa64229f4. Live serving SHA and signed-in frontend verification remain unknown (Zenbook offline). Review artifact only; independent live release preflight required.
