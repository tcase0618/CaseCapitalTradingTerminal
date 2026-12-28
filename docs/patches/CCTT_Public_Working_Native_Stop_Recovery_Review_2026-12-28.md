# Public exact working native-stop recovery — 2026-12-28
Twelfth review-only increment after consolidated J. No live broker activity, orders, settings changes, main merge or VPS deployment.

## Evidence and repair
The previous acknowledgement repair correctly prevented another sell on an unresolved holding, but had no path to recover a broker stop which in fact was already working. This could indefinitely defer same-holding protection even with a valid existing order.

Public describes [Get Order V2](https://public.com/api/docs/resources/order-placement/get-order-v2) as an account-specific order lookup with cumulative fills and trades, and [Portfolio V2](https://public.com/api/docs/resources/account-details/get-account-portfolio-v2) as an account snapshot of positions/open orders. Its [order-update reference](https://public.com/api/docs/streaming/order-updates) documents nullable fields for nonapplicable values. The patch uses direct expected UUID GET followed by an independent later account-specific portfolio GET, not old search or portfolio fallback. Only a verified exact, unfilled working native stop may be recovered; no submission, cancellation, replacement, replay, or synthesized fill.

Requirements: original persisted marker/source entry, deterministic client key and caller UUID, configured account fingerprint and matching returned account, one local owner, already verified stored positive holding, exact equity SELL STOP_LIMIT quantity/stop/limit/session/expiry, exact working state, affirmative zero cumulative execution or explicit empty trades without contradictory quantity or price. The later account snapshot must show the same holding quantity, exactly one matching open same-symbol stop, and no overlapping order or conflicting identity. Missing, unbound, contradictory, partial, filled and terminal evidence remains unresolved. A fractional residual or newly increased ledger floor does not get certified as fully protected.

The persisted marker and exact matching intent remain until conditional row staging, intent transition and final row release are acknowledged. Subsequent retries of observation recover from simulated row-write, intent-write or final-release failures without sending a new order. Claimed-only, previously staged acknowledgement, and already-submitted intent crash states are checked separately. The older reconciliation snapshot cannot overwrite a recovered lot or trigger a second stop action on that pass. Independent positions continue their ordinary path.

## Verification
44 actual fake HTTP scenarios; preceding baseline **10 failed / 34 passed** (no ability to recover seven valid states or recover after three injected conditional-write failures). Candidate all passed. Included exact recovery, explicit null with empty trades, claimed/ack-staged/submitted states, fractional residual/floor change, wrong direct receipt fields, absent direct GET, partial/filled/terminal state, account mismatch, duplicated/unbound/mismatched positions and orders, competing same-symbol sell, owner and intent conflicts, missing local fill evidence, and three simulated conditional-write failure/recovery sequences. Zero additional mock order mutations during recovery; independent holding retained. Full controlled offline suite **2,940 passed, 14 skipped, 154 deselected, 126 subtests**, exit 0. Verified 203 predecessor hashes and 204 resulting paths via independent zero-fuzz application. No frontend changes.

## Outstanding release boundaries
This establishes working-order recovery only. Do not clear a marker for an unknown filled, partly filled, expired, cancelled, rejected or absent order without an account-bound cumulative receipt/holding and matching CAS evidence. Existing ordinary protective working-order polling and replacement/legacy stop cancellation need independent identity verification. A crash before the local fill ledger was durably recorded is intentionally unresolved; no invented position attribution. No proof of historical losses addressed or actual live account compatibility. No production readiness claim.

## Exact patch
- `CCTT_Public_Working_Native_Stop_Recovery_after_Ack.patch`
- SHA256 `7590388a25037ec551639afe6ae4405789b091c2501307768c403a9fe4de4640`
- Git blob `10accdc12603b5b413610fc7fef44bdd5802607d`
- Immutable T-Dot patch commit `acafca8c0533853520c3f295ec2445856c4c23c2`
- Apply after `CCTT_Public_Native_Stop_Ack_Integrity_after_Buy_TTL.patch` (9e3bd71c00b184b2de69f5acc6d2e78051a59af8), not directly to main.
- Main base e1912bf355d35ea90cb60c1aa492509fa64229f4 (Daily P&L V4 already present).

|Before blob|After blob|Path|
|---|---|---|
|505d0414c958cde114c26471db20d386f7653eeb|a94a19dd5f94ff6d153f6c8dd7f5caee1b3fd39e|backend/services/public_execution.py|
|new|bae324b410f698cae60dff5e5c507fcf8985fc24|backend/tests/test_public_working_stop_recovery.py|
