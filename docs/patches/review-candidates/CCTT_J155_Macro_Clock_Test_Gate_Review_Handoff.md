# J155 — deterministic macro calendar test gate

Review only; **test code only**, no production behavior, scoring, API, trading, performance, or deployment change.

Base: J154 exact source 1d659024820d8132b9e22c936b73efad31c8d12ddbc171dfc1478f61710e866f; independently replayed J153–J154 manifest ea09c64273f0aa75e53235806656d49d40f8ae1e.
Candidate: 1028 paths, c3a1c968b6141be447e0dca014703ba012584aff154f08cc54226b47fbcdf761; sole changed path backend/tests/test_macro_evidence.py. Patch SHA-256 b51032c072e0445afba8e11b193425798d869e7a4bfdb60c174f3bdc55e267eb.

The J153 full regression gate had six failures when module collection and actual producer clock crossed midnight UTC; unchanged rerun passed. Independent simulated boundary probe reproduced two failures in four selected tests: valid zero/negative freshness and direct score. Freeze only the test module's clock to its fixture instant; no weakened assertions. Add explicit Dec 31/Jan 1 UTC tests, including same-day vs future daily and annual rows in mocked FRED and World Bank and prior-year freshness.

Focused 35/35; simulated rollover 35/35; full backend 5937 passed, 16 skipped, 157 deselected, 128 subtests passed in 132.82s. Frontend 1654 prior J154 checks and build inherited; exact frontend bytes unchanged, not rerun. No speed claim. Real PostgreSQL, physical browser, current VPS remain separate gates.

Evidence SHA-256:
- baseline 404907d6556f07dbb8a26055c4060578fea81c7db70eb0d19e2c4be001447d1d
- focused 471ab4edeac92c2331bc21ca54b115680c39d2eb818be2447e97b7108e5c1414
- rollover 3a4c25d574fd3a80b4dd6a3de768ef99825e7eda7baaf4be681ec1db2a4df4c1
- full backend e6bcbc37e98f92f79e845d93aeab30ecf94d8019400019abe5fc9481e94e5d38
