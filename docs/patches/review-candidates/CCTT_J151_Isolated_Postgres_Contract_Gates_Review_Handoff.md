# J151 — isolated PostgreSQL retained-read verification (test only)

Parent: exact J150 source 75710bb13ae11d89fca40bae17fe776be3377180f9dc7e866948e3dd1891f52e (1022 files). Ordered chain at a8d31476a32a9dab47aec3d31d0780578621d9e2. Patch 36fea380c738dbcec8779176d6caac9f4b6e8124, blob 34b3ed239f5d53181da49e9be536c0f59b8685d3, SHA256 e2c7c0ce913b2c47311fa955f5f3f9f4ecaee23eb42cfeae9ff10aa5bac63fac.

Exact J151 candidate 07a1947cccc02e7adfa801b52146e8ac54b6debe7442a2abbc8956f3599e2b0e (1023 files). Only adds backend/tests/test_postgres_retained_review_j151.py. No runtime or frontend changes.

- 14 safety guard cases passed, two actual PostgreSQL cases skipped without an explicit isolated DSN.
- Full offline backend: 5909 passed, 16 skipped, 156 deselected, 128 subtests passed. Frontend unchanged from J150 (1647 passing, optimized build compiled).
- Actual database tests require a disposable database named *_pytest on numeric loopback (127.0.0.1 or ::1), explicit port and username, no DSN query/fragment. They create only a connection-local temporary table with synthetic rows. Application initialization is disabled for the fixture. No production DB, broker, or market-data request.
- J147: actual SQL adapter bounded exact join (25 synthetic ticker decisions, 2 chunks, zero measurement, duplicate, missing, strategy/date collisions) against independent exact reads; J144B: actual union read against separate retained windows, missing scope and two-row ambiguity caps.
- Actual PG execution remains UNVERIFIED; no speed or real database claim. Cloud lacks a database server; do not use VPS credentials. Existing CI does not explicitly run these marked tests. On an authorized disposable runner, configure CCTT_ISOLATED_PG_TEST_DSN appropriately then: python -m pytest -o addopts='' -m postgres_integration backend/tests/test_postgres_retained_review_j151.py -q -rs. Require both cases passed, not skipped. No workflow change/run authorized or performed.
- Browser/live timing still pending. Review only; main/VPS unchanged. 
