# Native Public stop replacement request / acknowledgement (J+18)
Review-only, December 28, 2026. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No VPS deployment, live broker requests, orders, settings or restarts. Apply after [J+17 ordinary positive native stop](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/0d8812242edbbe44def82894a22d93345e9f9091/docs/patches/CCTT_Public_Ordinary_Positive_Native_Stop_Poll_Review_2026-12-28.md).

## Reproduction
42 new in-memory HTTP cases against exact J+17: 38 failed, four passed. 31 scenarios reported successful reconciliation before confirming replacement. Specifically, a foreign ACK UUID replaced the terminal's requested UUID; a missing ACK was marked awaiting broker; an ambiguous HTTP 400 cleared the pending request as rejection; a failed claim still dispatched one mock PUT; a competing exit trigger still allowed the replacement. All are simulated code defects, not live executions.

[Public replacement API](https://public.com/api/docs/resources/order-placement/replace-order) documents an asynchronous request and caller-generated ID for the new order. The original order ID identifies the order to modify; the acknowledgement does not prove the new order is working. [Cancel-replace usage](https://public.com/api/docs/additional-info/advanced-orders#cancel-and-replace) advises serializing replacements and checking order status. Documentation read only.

## Repair
- Require the already independently verified same-account ordinary working order, retained original identity/terms and fresh observation before replacement. No new tier, price formula or sizing threshold.
- CAS stages immutable version 1 marker (original/new exact UUID, owner/source/hashed account, original bound receipt, full exact transmitted request, original observation/held evidence) before PUT. Conditional claim failure or lost response never dispatches. Explicit account on transport.
- ACK must bind caller's new UUID; supplied request/original ID aliases, account, side/instrument, quantity/stop/limit/type/session/expiry, status and fill evidence must not contradict it. A matching ACK saves only asynchronous submission; prior order ID remains active for reconciliation, working coverage is unknown. Empty/wrong/timeout/ambiguous 400 retains exact request; even definite 400 requires reconciliation before releasing original stop. No replay.
- Conditional ACK write, no second caller overwrite. New pending marker skips old permissive confirmation, older entry and order snapshots, no cancel/submit/rearm; a concurrent fresh breach is visible and deferred. CAS trigger latch and replacement claim are mutually exclusive for bound native rows, preventing stale monitor cancellation if replacement claim won. Legacy non-forward/unbound handoff is outside this patch.
- Valid replacement request still dispatched in simulation; independent holding remains verified; whole-share sizing leaves fractional residual explicitly uncovered. Existing global freshness gate unchanged.
- **Release blocker:** new version 1 replacement marker deliberately remains pending until exact old/new working or terminal confirmation is implemented and tested. Do not deploy this isolated patch as a completed lifecycle. Legacy pending shortcut, cancellation/handoff, stale-book resurrection, real concurrency and broker continuity, current VPS SHA and live frontend remain unresolved. No profitability claim.

## Verification
42/42 new tests; 62 focused including amount-fallback unit cases (old unbound direct-dispatch expectation now explicitly blocked; full replacement tested via HTTP). Full 3,205 backend passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unchanged, not rerun. Independently applied with zero fuzz; 208 previous ledger paths plus two newly listed (one existing source test, one new) = 210 exact resulting paths.

Patch [CCTT_Public_Native_Stop_Replacement_Ack_after_Ordinary_Positive.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/0fdfd4514335b339f6b0558c6ebd32303e96ca07/docs/patches/CCTT_Public_Native_Stop_Replacement_Ack_after_Ordinary_Positive.patch)
- SHA256 30ea4e6210932ff57256edae1c019fcc951524c51b3bec80c194efdb9b1a6e65
- Blob f323d56515eadaacc5163f8ecc3650f6786f3f78
- Paths before / after:
```
fe418e2aa17bac084fcdfed8b3c76d5456cf8ca1 47ef90074df89b07cb64de0c201bde7081c524cb backend/services/public_execution.py
5584fb69216dd73a0843cbe17c70b45d718c42d0 195032961bc620121a3a78a1ae0650789c9e461b backend/tests/test_public_amount_fallback.py
- 79d2c11c545964e7b50c1e3930ed94aa96637a85 backend/tests/test_public_native_replace_ack.py
```
