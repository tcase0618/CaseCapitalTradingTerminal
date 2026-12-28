# Exact working native-stop replacement confirmation (J+19)
Review-only, December 28, 2026. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No VPS deployment, live broker calls, orders, settings or restarts. Apply only after [J+18 replacement ACK](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/5799f728b0b3be56b3741b695607052d265847e0/docs/patches/CCTT_Public_Native_Stop_Replacement_Ack_Review_2026-12-28.md).

## Evidence
57 new fake-HTTP cases against exact J+18; 14 failed, 43 passed (the previous review intentionally held all new pending representations). Valid replacement confirmations, lost ACK, fractional remainder, consecutive replacement and subsequent poll could not complete. Invalid cases remained locked. This is an offline lifecycle completion, not proof of a historical incident.

[Public Get Order](https://public.com/api/docs/resources/order-placement/get-order) identifies the replaced old-order state and optional replacement time. [Order update schema](https://public.com/api/docs/streaming/order-updates) distinguishes replaced from working and execution states. [Replace order](https://public.com/api/docs/resources/order-placement/replace-order) describes asynchronous submission. Documentation only.

## Repair
- Validate immutable staged request exact original/new UUIDs, owner/source/account fingerprint, original bound terms, unchanged expiration/session, deterministic payload, original observation and held quantity, and root submitted intent. No fabricated replacement execution intent.
- Direct same-account old order must be REPLACED with exact original shape and affirmative zero executions: a positive prior fill, even with otherwise valid cumulative fields, cannot clear. Validate supplied replacement relationship, timestamps (documented second-level clock precision) and effectiveness. Direct new order must show exact new working zero proof. Independent later complete same-account portfolio must still match held quantity, new working order, no competing/retired/duplicate IDs. Optional account aliases cannot contradict.
- One conditional row write adopts verified new UUID/terms and archives a compact immutable replacement lineage back to original intent; no cash/quantity attribution. CAS loss/retry is observational. Subsequent zero working poll validates lineage, root intent and current receipt/book, including relationship/effectiveness. Two generations verified, as well as a root with a previous stop. No new replacement or cancel on confirmation pass; independent holding and fractional residual preserved.
- Old terminal rejection or cancellation without exact replacement proof, positive old/new fills, unknown legacy pending records remain unresolved. Confirmed replacement positive/zero-terminal ordinary execution still needs root-lineage-aware terminal accounting; currently kept unknown rather than inventing an initial intent or proceeds. Legacy handoff/cancellation, stale book resurrection, queue timing, real DB and broker continuity, live verification and actual VPS SHA remain release blockers. No profitability claim. Do not deploy this slice as a full lifecycle release.

## Tests
57/57 new cases; 99 focused incl J+18; full 3,262 backend passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Frontend unchanged, not rerun. Independently applied with zero fuzz from 210-path preceding ledger, 211 result paths exact.

Patch [CCTT_Public_Native_Stop_Replacement_Working_after_Ack.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/e73892a3a19c1b93b1e5dbda62029b3d19f2619d/docs/patches/CCTT_Public_Native_Stop_Replacement_Working_after_Ack.patch)
- SHA256 8465215404e108ea23f52989e43aeeab8a5b51538f9594682272750b6b987a7a
- Git blob af8229329da5bebb0f8eeb18f39a5175012a679e
- Paths before / after:
```
47ef90074df89b07cb64de0c201bde7081c524cb bc05a5983dcb81f90bef6f561c2f1436f6b1a9a7 backend/services/public_execution.py
- 3d6bc6c879222eaad563f76b71cbb3d776a9dcd0 backend/tests/test_public_native_replace_working.py
```
