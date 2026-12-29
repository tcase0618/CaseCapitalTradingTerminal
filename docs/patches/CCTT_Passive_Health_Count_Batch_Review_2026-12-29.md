# J+58 — Passive health count batching (2026-12-29)
**Review only; no production change, deployment, live database or broker test.**
Apply after the exact J+57 consolidated release handoff at fd9aff36cd1e60a6fcfc2beb317e40ec23f17ff4. The active operator backend refresh and postgres_store.status() retain their old reads and readiness semantics. The passive system health and desktop diagnostics routes previously awaited eight independent collection counts and then the saved latest scan. They use an already initialized pool, so the replacement requests one exact count grouped over those eight collections only, followed by the same latest scan temporal order and decoding. Both queries use one acquisition; no DDL, provider probe, global count, new connection pool, cache or trading authority. Latest scan timestamp validation, independent Public-book saved evidence, backup evidence and unknown readiness remain unchanged. This is not transaction-level snapshot consistency; the two statements may observe changes between reads.

**Regression:** New route-through-service transport fixtures against J+57: 7 failures and 9 passes (optimization and newly required grouped receipt checks). After repair 47 focused tests passed. Failed count or latest query stays unavailable, true empty returns eight zeros, malformed/duplicate/unexpected grouped row rejected, malformed/future latest timestamp remains unknown, uninitialized pool does not acquire, active path retains eight individual reads. Actual PostgreSQL query planner and latency remain unverified; synthetic connection fixture checks SQL shape and result equivalence. With 12 repetitions at deliberately imposed 10 ms per query, SQL calls 9→2, acquisitions 9→1, median 96.11→21.02 ms (78.1% reduction), identical database payload and no execution authority. Not a live speed claim or promised order latency reduction.

**Exact independent replay:** copied J+57, git apply --check then apply; matched all 782 non-generated source files with reviewed candidate, four touched files. 4,166 backend tests passed, 14 skipped, 154 deselected, 126 subtests passed (72.29s), independently from replay. Frontend source byte-identical to J+57 (751 tests, 41 suites, compiled build and 144 page scenarios from J+57). Not rerun for backend-only change. Local test/benchmark/manifest logs retained. No deployment until independent Windows, disk, runtime and protection reconciliation complete.

Patch: `CCTT_Passive_Health_Count_Batch_after_Short_Observation.patch`
Immutable patch commit: 60ab238a14a349a02d739e554dcd71affbec03ff
Patch SHA256: 2ad15f60ecc8ec8c4b99dfdd9aafa713156cbbfff1ba0504e6c7e62302745b29
Git blob: 8fccc4379fd1f0fd126ba2d5384c5e8e2a607698
Cumulative changed-path ledger 274: post-J58-blobs.txt SHA256 5215f20d519c2898c008c2566ca8f83dc330bff5a8e7baaa4d2f786932d5c102
Full 782 filtered source manifest SHA256 07bc0ecd4c95cbf82f6f226bcbd84a281d8a052040b28e26f7282df0206691f5

## Changed-path before/after blobs
```
4f6ea7b488828cbc311311d21c9f31286b0461e4 c3eee04632c55fb5cc969d86a60338fac8a3debf backend/services/system_health.py
0368d472295c57dfd00d38d6364b85077a302e67 2403808657954299983aa582006da5e96b87677e backend/services/postgres_store.py
7c915c0b0ceae6e0675a44555f6afd26eb4be301 a45525f97309e2421f87c0aed72aeb4d21cdddff backend/tests/test_diagnostics_display_receipts.py
0000000000000000000000000000000000000000 6348a9caff01d25e40e2b59322194224091e5266 backend/tests/test_passive_health_count_batch.py
```
