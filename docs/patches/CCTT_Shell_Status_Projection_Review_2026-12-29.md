# J+59: Shell status narrow scan counters (2026-12-29)

**Review only, not deployment.** Base J+58, reconstructed from immutable patch 60ab238a14a349a02d739e554dcd71affbec03ff after workspace checkpoint rollback. Recovered ledger matches exact digest 5215f20d519c2898c008c2566ca8f83dc330bff5a8e7baaa4d2f786932d5c102; 782 source manifest digest 07bc0ecd4c95cbf82f6f226bcbd84a281d8a052040b28e26f7282df0206691f5.

## Defect and repair

Frequent /api/status shell polling read the entire latest saved scan JSON even though only three counters were used. The generic adapter performs projection on the client after transfer. The new dedicated scan_results method computes these three JSONB fields at the database, preserving the existing latest row selection, explicit JSON null vs missing-key defaults, empty/malformed non-object rows, and classified read failures. No new cache, generic matcher change, schema change, provider request, or trading change. Same acquisition and SQL statement count for this query; actual database CPU/latency and tie ordering are not newly claimed. Status fake/non-Postgres collection path uses ordinary three-field projection. Full scan consumers remain unmodified.

## Evidence

- Regression baseline: 9 failed, 3 passed; corrected focused suite: 73 passed.
- Independent clean patch replay: 4,178 passed, 14 skipped, 154 deselected, 126 subtests, 62.53 seconds. Frontend source unchanged from verified J57 751 tests/build.
- A controlled mock 260-candidate payload (4,000 characters per candidate) would transfer 1,049,366 JSON bytes before vs 74 after, 99.9929% less response payload for this specific query. Both status responses show identical counters. This is a simulated transport payload comparison, NOT measured PostgreSQL execution time, network framing, VPS load or entire frontend acceleration. Real PostgreSQL contract/planner and production verification outstanding.
- Failure attribution remains scan_results, all counters unknown on read failure; existing full scan receives full results.

## Reconciliation

Patch CCTT_Shell_Status_Projection_after_Passive_Health_Counts.patch SHA256 31ee46cfa6d0ae711425a02cde25a07f9c7b484d5983f43d9e1f462f864c83ec blob 0439c7b3e71e14a59df360f7d6334516bcbf80e0 immutable 0e48ee80dd59cd3163fc1be2b3e29a0f4cc58c4e.
Three exact paths (old / new Git blob):
- backend/server.py bde2f3fe8b7b652c6f163feaf73d0eb07778a6b6 / 55d9165e2e623f0e29129c02681d967e87ba88fe
- backend/services/postgres_store.py 2403808657954299983aa582006da5e96b87677e / e9314661b86114fccbbd0cca751d48f47ef6b0f8
- backend/tests/test_scan_status_projection.py new / dd54de990c2a6b62fc907990dc07ffe038df948e
275 cumulative changed paths ledger SHA256 3a482ddab52cbf498054c10089f5d8aa5e7c88cb56d0cf10d7ceaaccb91b80d0. All 783 non-generated source files independently identical, manifest SHA256 ac1f84bd34e2f20faccb201b24222bc522190c5f9c9a908a1d234cb0cc75e134. Main e1912bf unchanged. Review artifacts only. Disk headroom, protection reconciliation, exact VPS runtime, Windows rerun and live read-only verification remain release gates. No orders, deployment, or restarts performed.
