# Public buy receipt integrity review — 2026-12-27

**Review-only incremental patch.** Reconstruct exact J → Claude receipt patch → catalyst timing patch → this patch. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. Actual VPS SHA and live account evidence unverified. No provider calls, orders, deployment, settings or learning threshold changes.

## Confirmed with offline mocks
- A two-fill native BUY with $4 and $5 posted lots matched normally. Changing only a nested execution's symbol, side or security type still produced MATCHED for both lots in the prior tree. A conflicting duplicate order ID returned MATCHED or NO_POSTED_BUY_MATCH depending on input order. Corrected strict outer and nested equity/BUY/identity/finite-positive economics, unique trade IDs, complete quantity reconciliation and consistent aware timestamps. Conflicting duplicate receipts quarantined; byte-identical receipts deduplicated. Exact verified two-fill candidate still matches unchanged.
- Empty, 500-row capped and timed-out order-search responses all formerly reported a matched $0.47 cash gain, persisted the cash posting timestamp as broker_entry_filled_at, and called the learning interval BROKER_FILL_TIMESTAMPS. Cash gain stays $0.47; coverage now reports limited 30-day window, capped, invalid or unavailable and requested/returned/conflicting native-order identity counts. The posted interval remains a compatibility estimate, explicitly labeled POSTED_HISTORY_ESTIMATE, not an actual execution interval. Existing learning classification/threshold and cash economics unchanged.
- Separate actual native receipt first/final execution timestamps and verification flag, with order receipt status and cash link basis. A validated order's execution clock remains distinct from saved cash transaction associations even when cash timestamps lag. No receipt or conflicting receipt cannot masquerade as an exact time. Last verified clock retained on coverage loss without certifying it current. Missing or conflicting evidence does not erase verified net cash returns; no added broker requests.
- Public [order lifecycle](https://public.com/api/docs/additional-info/order-lifecycle) distinguishes individual execution receipts from cash history and its posting lag; [search documentation](https://public.com/api/docs/resources/order-placement/search-orders) limits the recent search to 500 orders created within 30 days. These are the reasons for labeling coverage and preserving distinct clocks rather than increasing request count or assuming exact attribution.

The old broker_entry_filled_at field is intentionally kept as the posted-history compatibility alias so this review does not change current learning eligibility. The new exact entry clock is a reporting/evidence field, not approval authority. Exit timestamp from posted accounting is still not confirmed execution time; do not use this patch to claim a precise hold period or causal strategy edge. Dec 23 raw buy evidence not present in the current workspace or exact-title Library search; only sanitized sell replay and retained summaries available. Previously reported 8-vs-6 one-minute comparison remains provisional until raw BUY timestamp provenance is verified. No live incident or loss attribution established. Do not request broker records without approval. Dec 23-created orders start rolling out of 30-day order search near Jan 22.

## Verification
23 new tests, 23 fail baseline (some due to newly required metadata; functional grouping and coverage defects separately reproduced), all pass corrected. 82 focused tests passed including existing accounting, outcome and posted sell price tests. Full offline 2,681 passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unchanged; previous J 603/build not rerun. Prior 185 J paths and Claude/timing source/test hashes verified; four changed paths independently clean-applied with zero fuzz and matched byte-identically. Scope prior changes preserved.

Patch [CCTT_Public_Buy_Receipt_Integrity_after_J_Claude_Timing.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/6dcd846706310ce82d7a90cf66d4587871a0c851/docs/patches/CCTT_Public_Buy_Receipt_Integrity_after_J_Claude_Timing.patch)
SHA256 01c8fd0ba15a4702984dc83f58e309b347cb94c48271253bbd641e922d91ab6e; blob 16d2a64ea09c520c6628b25dcbba5a8affacfe2b; exact remote bytes verified.

| Path | Before | After |
|---|---|---|
| backend/services/public_accounting.py | 3562c3ae5aae685d474a1e39bdeefe16a79caeec | 15a6ed7f921449f5222a6e33df42ab0d55a95b8e |
| backend/services/public_execution.py | d5c6a267a413c6f5344acfc8dfdb3287789219bc | bce7ec25faede15dd8befa49c5dd09d955aa356c |
| backend/tests/test_public_accounting.py | 02fe55e57c2cee90b36922fbb87727d7f01191b8 | 5e52a63992d35bc7b195cbbb7ceed94a8260c191 |
| backend/tests/test_public_buy_receipt_integrity.py | absent | dbd0ddc7d9d96d793c5b4150c392aed8b5a4a0ef |

No main or VPS change. The release review still needs real signed-in evidence, preflight, and authorization.
