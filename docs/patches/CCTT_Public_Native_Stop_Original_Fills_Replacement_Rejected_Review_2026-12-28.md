# Original native-stop terminal execution after rejected replacement — offline review (2026-12-28)

**Review only. Do not apply independently or deploy.** 24th increment after consolidated exact J (main e1912bf355d35ea90cb60c1aa492509fa64229f4). Immediate predecessor 7277c93855d2b9011b630c889977716265ab5453; apply all ordered prerequisites.

## Reproduced fault
A stop may execute while its replacement is pending, and the new request may be rejected. The existing rejection recovery required the original to remain working with zero fills. It left an exact terminal original execution unresolved even where broker inventory and both order receipts agreed. 23 of 53 synthetic regression cases failed on the predecessor; 30 passed. No live incident or account loss is inferred.

## Repair
- Require exact saved request/root lineage, original FILLED or positive CANCELLED/CANCELED/EXPIRED with cumulative quantity and average, exact new REJECTED with affirmative zero, matching identities/terms/account and compatible optional clocks/links. Positive REPLACED, partial still working, and positive/missing/contradictory replacement evidence remain unresolved.
- Require later complete same-account inventory and open-order book to reflect the exact remaining quantity; both original and rejected child, prior retired or rejected IDs and competing/duplicate orders must be absent. Verify owner and submitted root again.
- CAS records original positive observation and rejected child's disposition in the retained history without calling the original working or decrementing inventory. Lock original order for existing cumulative recovery. Re-read both original and rejected child on recovery and after ambiguous writes; require another independent book, exact first terminal observation and durable rejection receipt. Root intent and terminal receipt preserve rejected child identity. No invented P&L or execution time.
- Full and partial-terminal original, fractional remainder, second generation, second-generation intent CAS response lost, independent holding, isolated later rearm, missing/contradictory second proof, adoption/intent/stage/final CAS failures and lost responses covered. No same-pass rearm/submit/cancel for affected holding. Explicit open/unprotected remainder until independently verified subsequent protection.

## Verification
53/53 new fake-HTTP cases pass (baseline 23 failures/30 passes). Full offline backend 3,533 passed, 14 skipped, 154 deselected, 126 subtests passed. Independent zero-fuzz patch replay verifies 216 path hashes. Frontend unchanged, previous 603/build not rerun. Actual broker/DB contention and live release unverified. Zenbook offline, authorized read-only frontend audit pending. No VPS/main/orders/settings changes.

- [Patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/692d083673580a93a412c8ad1388664c802cde8f/docs/patches/CCTT_Public_Native_Stop_Original_Fills_Replacement_Rejected_after_Pending_Fills.patch)
- SHA256: 1227cf9d282d32d798562f234a765464ae7aacaf336a2266fc77798a181c64fa
- Git blob: cd08683c0e0a2c83060e8d0b82347f19ee4aef9f
- Source backend/services/public_execution.py e2d811c18a6e0f6fc6ba3dbe5b920fd125436f33 → 6cfa2b293aa109c0a672c813b724d5ad0889fd96
- New backend/tests/test_public_native_replace_original_fill.py 9558478f28c4e719b54973809b57f9956274319c

Next: original partially filled and still open with exact rejected child. Positive REPLACED/dual execution, legacy unbound cancel/handoff, stale resurrection, queue/global freshness, and release gates remain open. No direction signal or strategy profitability claim.
