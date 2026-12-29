# CCTT J+61 — Early Finding narrow saved-evidence window
**Review candidate only. Not deployed. Real PostgreSQL contract and cost validation required before release.**

## Observed incident
At 11:05 ET December 29 the existing signed-in Early Finding screen displayed the 08:02 saved scan (28 hits, 42 names, 24 snapshots), age 114 minutes as of 09:57, approximately 183 minutes old at observation. Refresh was disabled. The page had recovered from an unavailable display, but no later scan receipt was visible. That is not proof of a failed 10:00 scan or a particular database cause. The VPS diagnostic remains blocked at SSH authentication; user confirms existing key unchanged. No key rotation, server settings, broker actions, deployment, restart, or new production requests.

## Reproduced local inefficiency
The existing collection adapter applies its field projection in Python after transferring full JSONB documents. Early Finding asks for 24 scan snapshots, then uses only the timestamp, per-ticker signal/score/price/quote/short-interest display fields, and an optional timing receipt. In a synthetic 28-snapshot fixture with 28 rows each, including malformed and duplicate evidence, the old read transferred 2,923,221 JSON bytes. The mock projected query transferred 164,700 bytes (94.37% smaller) with identical displayed projection. This is a **mocked transfer-volume demonstration**, not a real PostgreSQL benchmark, not actual elapsed time, and not evidence that the live outage was caused by this path.

## Repair
Scoped `PostgresCollection.early_finding_window(24)` selects the same timestamp-sorted limited window and projects its JSON in SQL. Keeps results element ordering via ordinality; malformed/nonarray results and malformed rows remain visible to the ordinary validity/duplicate adjudication. Valid empty arrays stay empty, absent/malformed results remain invalid. Retains the entire timing receipt; no change to market session or signal logic, quote/score freshness, PM, order routing, schema, scanner writes, generic reads, or external sources. This passive route cannot initialize storage on a race. Query failures don't silently retry a wider payload. Existing equal-timestamp ordering is unspecified; isolated PostgreSQL test must verify tie and malformed behavior, and EXPLAIN ANALYZE on representative non-production data must show CPU/elapsed-time improvement before any release. No production load test.

## Validation
- Baseline 9 failures, 1 pass, 1 real-DB test skipped; targeted final 66 pass, 1 skipped.
- Independent clean J60 replay: patch check and apply succeeded; source equality 784 files, cumulative 276 file hashes. Backend Python compile succeeded.
- Full controlled backend suite 4,193 passed, 15 skipped, 154 deselected, 126 subtests passed. No trade execution. Frontend byte-identical to J60 (755 tests previously passed).
- No PostgreSQL server or asyncpg installed in this environment; explicit isolated TEMP-table test is included and skipped. Do NOT characterize the SQL as integration-tested. Real database validation is a hard review gate, not a blocker to preserving the candidate for review.

## Exact identities
J60 base cumulative ledger: b994b3f0edf93d5999f2cbd91f1ac7ccf0791bba22ee5f97192ec3ec7135d3be (275 paths), source ff8c180da45d05ede97fe030e6eeb0319a91ec45fbb5f22b3d3861008aae04c3 (783).
Patch: CCTT_Early_Finding_Evidence_Window_after_Display_Queue.patch
SHA256 565524d2c6ed80fe4f135fed790e88420a6553f01266103ba9c8740e99f0cb73
Git blob 158de5707b129f19ea9708da48f7f97c54d30a4a
Immutable T-Dot d20bb57e7b7dbcd6d8d0c8674f582d22f4d3f880
Result ledger SHA256 50edf03fbdfdfcfdba9b3d988cf492a2070416d612109ef97828b584ed0d2aec (276)
Filtered source SHA256 74581b5c9e7a51c17e5e1abf0afe0a813474e83715d7a40ef0b7ba3b66e7841f (784)

| File | Old blob | New blob |
| --- | --- | --- |
| backend/services/early_finding.py | 59f6f809d4a0fed7b8b381272b2c84952c95c875 | 09c6918f039a1b7edd804bd5c6e460445edeac5c |
| backend/services/postgres_store.py | e9314661b86114fccbbd0cca751d48f47ef6b0f8 | 97ac00d3a699e41b86223ef1dcc82fc193213247 |
| backend/tests/test_early_finding_window_projection.py | new | 214419b1fef77ebf6b97219fba722a1ce1495e57 |

Release is not authorized. J61 is a conditional review stage; do not assume real live improvement or deploy until the isolated PG gate, release integration, exact runtime, disk capacity, and operator review are resolved.
