# Public stale-quote retry receipt integrity — 2026-12-27

Review-only incremental patch after exact J → Claude → catalyst timing → Public BUY receipt. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No live provider calls, orders, settings, scheduling changes, strategy changes or deployment. Actual VPS/live frontend unverified.

## Reproduced in the previous reviewed tree
1. Queue contains same ticker from Dec 18 and Dec 21, with one Dec 21 broker submission. Resolver reported two retried/two executed and marked both EXECUTED_1030.
2. Equity stage skipped (lock-lost mock), but approved PM row exists. Resolver counted a retry and marked REJECTED_1030 without a ticker rejection receipt.
3. Same ticker, different screener, one submission. Resolver credited the original screener's retry as executed.
4. Persist at 10:30 before resolve overwrote the original morning cycle ID/time with the retry cycle itself.
5. Real PostgresCollection.doc_key maps ticker-only payloads for Dec 21 CORE, Dec 21 OTHER, Dec 22 CORE to the same physical key TEST, despite distinct retry_key fields. New queue records use _id=retry_key; legacy records remain keyed as before, no migration or recovery claimed.

## Repair
- Queue is reporting only. The 10:30 scheduled operation was already a full fresh scan and PM cycle; no replay of old approval discovered. Actual execution calls/rules unchanged.
- Only a unique, funded approved PM row with source matching the order-recording attribution and a unique stale-quote rejection qualifies. Keep original cycle/PM evidence on later rejection; do not reopen resolved rows. No same-session 10:30 queue after its existing deadline, including late execution after an early scan and the retry cycle itself. ET timestamps must be aware and consistent.
- Resolve only same ET date, distinct prior cycle, fresh PM scan identity, same source, unique ticker/order evidence. Missing/ambiguous/skipped stages preserve unresolved status and record last attempted reason rather than invent rejection or success. No current PM row is not proof of non-discovery. Actual non-approved PM action, a specific confirmed rejection, or unique order submission resolve; submission is not fill. Legacy executed count alias remains labeled submission, new explicit submitted count included. Query cap surfaced. Older pending rows are intentionally not marked as today's outcomes. No database migration; no claim of atomic real-DB concurrency or missing historical reconstruction.
- No change to the actual 10:30 cadence, scan breadth, execution eligibility, protective rules, or broker interaction.

## Verification
27 new focused regressions; baseline tests fail new API/receipt expectations (the five functional defects above independently reproduced). 36 combined focused tests passed, including prior lock/cycle and stale-quote tests. Full offline 2,708 backend passed, 14 skipped, 154 deselected, 126 subtests; exit 0. Frontend untouched, prior J 603/build not rerun. Reconstructed previous tree from exact remote immutable patches; J path hashes and later source/test identities verified. Two changed paths clean replay at zero fuzz and byte-identical.
- [Patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/9a19dfe23b6fd10b7380e40cd7afb93c5675e415/docs/patches/CCTT_Stale_Retry_Receipt_Integrity_after_J_Claude_Timing_Buy.patch)
- SHA256 ec2ee9bee439c780775a9629e09f09519a36bf343f8f1aa5bee60f9d2befab6a; Git blob 6b0369996f97f3b514a5c315f8d680de3f6b481d, exact remote verified.
- backend/services/terminal_cycle.py before 36206824c19dca567951619549ec11e757de755e, after d9eac7f21fed86ffe701da1235a3b71356673854.
- backend/tests/test_stale_retry_receipt_lifecycle.py absent → c42d488386748e3baac8fc6b500db65e253cab3d.

This corrects operational diagnostics and durable retry records, not a proven return improvement. No live incidents or P&L attribution established. Existing live preflight, operator review and separate deployment authorization remain necessary.
