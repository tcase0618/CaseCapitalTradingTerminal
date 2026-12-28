# Public native protective stop: exact zero-fill terminal recovery
Review-only • 2026-12-28 • T-Dot • no VPS release

## Reproduced defect and outcome
After a stop-placement acknowledgement is lost, the preceding working-stop recovery accepts only an unexecuted working order. A definitively cancelled, expired or rejected order can leave the original holding's submission unresolved even when the original broker ID and unchanged position can be proven. This is not evidence of a historical account loss.

The new review patch recognizes exact zero-fill terminal receipts. In a fake HTTP test, the original stop is accepted and the reply lost; a later account-specific order GET shows the exact original order ended without filling. An independent subsequent same-account portfolio response must confirm unchanged holdings and no matching or competing open order. Only then stage the receipt, compare-and-set the original execution intent, and clear the exact pending marker. A failed write or contradictory later observation leaves the marker locked. The receipt is explicitly not working protection; the position and proceeds are unchanged. The existing recovery-pass exclusion prevents another submit/cancel/rearm on that pass. Other holdings retain their own independent protection paths. This does not change fractional eligibility, entry scores or policy thresholds.

Public's [Get order documentation](https://public.com/api/docs/resources/order-placement/get-order) describes the account-bound exact order lookup, cumulative fill fields, trades and the legacy REGULAR session response; [portfolio V2](https://public.com/api/docs/resources/account-details/get-account-portfolio-v2) describes the separate snapshot of current positions and open orders. The patch normalizes only the documented REGULAR-to-CORE response alias (not extended-hours aliases), and rejects contradictory aliases, non-null notional or multileg data, fill/replacement timestamps, unexpected statuses, incomplete execution evidence, wrong account or shape, changed holdings, and competing orders. Absence alone is never cancellation proof.
 
## Exact application
Base main remains e1912bf355d35ea90cb60c1aa492509fa64229f4. Use consolidated J plus the twelve previously ordered review increments ending with [working native stop recovery](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/6f5a361113b62e54a1751634ad40385e71c1f3b0/docs/patches/CCTT_Public_Working_Native_Stop_Recovery_Review_2026-12-28.md).
Apply ONLY after that stack:
- [CCTT_Public_Zero_Fill_Native_Stop_Terminal_Recovery_after_Working.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/00d355cd4c2b74902b8f272a029010dcf90f757b/docs/patches/CCTT_Public_Zero_Fill_Native_Stop_Terminal_Recovery_after_Working.patch)
- SHA256 7cc77d12ed9dbfc7870c9e2733d566760d92580869c735645e7a880302690e70
- Git blob 8abdfd21b13f659c5b4b7dc3a0fa05f866ca45db
- Immutable commit 00d355cd4c2b74902b8f272a029010dcf90f757b

| Path | Previous Git blob | Result Git blob |
|---|---|---|
| backend/services/public_execution.py | a94a19dd5f94ff6d153f6c8dd7f5caee1b3fd39e | 6320edc1f0987262e887083d6c38e16dcc7b4ea7 |
| backend/tests/test_public_working_stop_recovery.py | bae324b410f698cae60dff5e5c507fcf8985fc24 | 6436a32ad33031a0840ca953e0fdd029915483b7 |

204 predecessor and 204 resulting tracked path identities independently verified; patch reapplied with zero fuzz. Remote patch content verified byte-for-byte.

## Regression evidence
- 88 focused cases (44 added). On preceding code: 15 failures, 73 passes. On repaired tree: 88 passes. Includes three durability-write failure/retry scenarios and a changed terminal receipt after staging, with no extra fake placement, replacement or cancellation calls.
- Full controlled offline backend: 2,984 passed, 14 skipped, 154 deselected, 126 subtests passed (exit 0). Frontend unchanged; previous frontend results not re-run. Fake HTTP only; no live broker calls, orders, account records, settings changes, main push or deployment.

## Remaining release blockers
Positive cumulative partial/full fills still deliberately unresolved; need exact original quantity, cumulative execution/price proof, post-poll actual remaining inventory, durable replay-safe partial or closed progress. Ordinary working stop polling and replacement/legacy cancellation identities need their own review. Real account receipt compatibility, database concurrency and current running VPS SHA remain unverified. Zero-fill terminal recovery records that protection ended; it does not claim that a replacement stop is working or approve a trade. No tested trading edge or P&L improvement is claimed.
