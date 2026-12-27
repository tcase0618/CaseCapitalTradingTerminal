# Public preflight receipt integrity — Dec 27 2026, offline review

Prerequisite: consolidated J and six incremental receipt patches in exact order, ending with quote numeric/clock patch `69064097575be253a357ba53e877b8c2015fdef5`. This is a review artifact, not a production release.

Public's [single-leg preflight documentation](https://public.com/api/docs/resources/order-placement/preflight-single-leg) describes a non-mutating estimate of order economics, including instrument, order value, commission and fee components, and buying-power impact. It is not a fill or a final cost receipt. No production broker access was required.

## Proven defects and repair
In the actual offline PM-to-fake-HTTP path, eight invalid receipts each submitted a mock $2 limit buy: contradictory outcomes; explicit false outcome; false success flag; error envelope; foreign equity; non-equity instrument; nonfinite order value; contradictory cost aliases. All now stop at preflight; one other malformed-cash case already stopped. Fractional buys and valid fractional protective sell preflight (including negative projected cost and zero cash requirement) still pass. We do not add a new fractional budget cap, require undocumented verdict fields, or change valid sizing/session rules. Optional returned instrument must match the requested equity when present. Explicit legacy success verdict remains supported; a verdict-free response now requires finite positive recognized economics, not just non-null keys. Existing whole-share cap is finite and positive, and both required estimates must be finite positive and within it. Only a confirmed budget excess triggers the existing smaller-quantity fallback; malformed evidence is definite preflight failure. No extra requests.

Fee reporting: bool, infinity, malformed/contradictory aliases, partial component sets, malformed regulatory entries and failed receipts cannot synthesize a fee total. Explicit zero remains valid. When raw preflight is retained, analytics recomputes fee evidence instead of trusting the saved normalized total. Legacy normalized-only estimates remain included for compatibility but are separately counted as unverified; unknown counts visible, actual paid fees still separate. Mixed four-row test: old estimated total 999.13 vs corrected $0.05 ($0.02 raw recomputed and $0.03 legacy), two unknown. This is a synthetic attribution test, not actual-account correction or proof of any realized loss.

## Verification
32 new regression tests, prior 26 failed / 6 passed; corrected full backend 2,791 passed / 14 skipped / 154 deselected / 126 subtests; exit 0. Earlier focused run 303 passed before three additional cases. Rebuilt from exact J and six immutable patches; 196 prior source/test hashes verified, three changed paths replayed zero fuzz byte-identical, prior unchanged paths verified. No frontend source changed, prior J frontend tests/build not rerun.

Patch `CCTT_Public_Preflight_Receipt_Integrity_after_Quote_Clock.patch`
Immutable commit `251e826cb0e9cd89821dff601394c04b9a664a0a`
Blob `4557e54c0a8650a2330476d3318a816a6a390deb`
SHA256 `ce907fc7711417d171c971b65c347800f7a6749d3da27d910564011a35077085`

| Prior blob | Result blob | Path |
|---|---|---|
|737bd7964f99c1c96914834f99ba9d13b72b68d8|ee2db05d9b89fe3a88a02bfa7b63fb87142eb705|backend/services/public_api.py|
|72251459e5624bc556d12e9bdb54275251c946a0|43759e5bd15f16efd15517792d55ba164ad9cb45|backend/services/public_execution.py|
|new|167db852e25bf964f7c5d8545dbe776d91c24f9e|backend/tests/test_public_preflight_receipts.py|

No live orders, broker request, restart, main merge or VPS deployment. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged; Zenbook offline, actual live SHA unverified.
