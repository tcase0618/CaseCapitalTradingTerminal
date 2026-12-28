# Exact rejected native-stop replacement recovery (J+20)
Review-only, December 28, 2026. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No VPS deployment, live broker calls/orders/settings/restarts. Apply only after [J+19 working replacement](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/e056a692a67eddf995494813cf841f6ce658908e/docs/patches/CCTT_Public_Native_Stop_Replacement_Working_Review_2026-12-28.md).

## Evidence
53 new fake-HTTP cases against J+19: 14 failed, 39 passed (prior correctly kept ambiguous outcomes locked but could not release exact rejected replacement). 53/53 repaired. [Public Get Order](https://public.com/api/docs/resources/order-placement/get-order) documents REJECTED order status and aggregate execution fields; [replace request](https://public.com/api/docs/resources/order-placement/replace-order) is asynchronous. Documentation only.

## Repair
- Require immutable exact v1 replacement request and original root intent/lineage, direct same-account original exact working zero and new exact REJECTED zero (not missing lookup, HTTP 400 alone, positive fill, canceled/expired, or contradictory status/terms/ID). Optional effectiveness, relationship and closed clock checked. Independent later same-account inventory/book shows only original working, no new/retired/rejected/competing/duplicate order.
- One conditional row update archives rejected request/receipt, retains original bound ID, root intent and lineage, clears pending only after proof. Lost CAS response recoverable by later ordinary observation. No inventory or proceeds changes and no same-pass dispatch.
- Rejected desired floor and original ID retained; exact rejected request UUIDs never replay, even if later floor cycles back. A genuinely different higher-floor request can qualify on a subsequent verified working pass. Reappearing rejected UUID even under a foreign symbol revokes working certification. Multiple rejections including after a successful replacement supported.
- A verified original below the raised ratchet floor is **not** verified full protection. Fractional residual remains uncovered; independent holding still verifies.
- **Release blockers:** old REPLACED + new terminal (zero or positive) and any pending old/new positive fill, ordinary confirmed-replacement terminal/positive lineage accounting, legacy handoff/cancellation, stale book resurrection, queue clocks, actual broker/DB concurrency, live verification and current VPS SHA. These remain unknown, never guessed. Global freshness gate unchanged. No strategy or profitability claim.

## Verification
53/53 new; 152 focused with J+18/J+19; full 3,315 backend passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unchanged, not rerun. Independent zero-fuzz application from exact 211-path predecessor; 212 result paths exact.

Patch [CCTT_Public_Native_Stop_Replacement_Rejected_after_Working.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/327f15ff19cee14d810796a639a523c6276b54e5/docs/patches/CCTT_Public_Native_Stop_Replacement_Rejected_after_Working.patch)
- SHA256 f17e9521860de001dabeb30de71a4b122ac1119870db64e3db506c427858141f
- Blob 08943becdab0e483a7355583402efa5519330ba1
- Paths before / after:
```
bc05a5983dcb81f90bef6f561c2f1436f6b1a9a7 3eab74061b42b8c1dfb6b3ea1e8b235b8d81f10b backend/services/public_execution.py
- 1161822f36b98f23520af50031ccbad37d175b86 backend/tests/test_public_native_replace_rejected.py
```
