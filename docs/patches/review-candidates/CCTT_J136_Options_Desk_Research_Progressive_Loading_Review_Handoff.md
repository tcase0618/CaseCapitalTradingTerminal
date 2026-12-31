# J136 — Options Desk research progressive loading (REVIEW ONLY)

**Status:** Code-level regression verified, optimized build passed. Physical desktop/mobile browser gate pending. This is a review artifact, not an ordered release patch, main merge, production deployment, or trading change. Apply only after the exact J135 candidate on top of the independently verified J129 baseline and J130–J134 candidates; do not cherry-pick into production.

## Defect and repair

The existing LSE chain and flow requests were already parallel, but Promise.all withheld both results until the slower one settled. A fully settled previous-session research receipt could also appear on the first new-auth commit. Independent chain/flow publication is now ticker/session/view-scoped and begins only after a current-scope candidate receipt. Pending, unavailable/unverified, and returned rows remain distinct; returned rows have no inferred freshness or provider coverage. Exact issuer/provider/contract validation remains. The existing candidate execution gate, execution/risk/sync/Tail handlers, manual fire button, and exact contract authority validators have byte-identical extracted source hashes compared to J135.

## Controlled measurement (synthetic mounted test, not production)

| Measurement | Before | After |
|---|---:|---:|
| First chain evidence when flow is slow | 1,000 ms | 100 ms |
| First flow evidence when chain is slow | 1,000 ms | 100 ms |
| Final source settlement | 1,000 ms | 1,000 ms |
| LSE GET count / timeout per ticker | 2 / 12s | 2 / 12s |

90% lower imposed wait to the first available research receipt in both synthetic scenarios. No additional GETs or order POST calls. An existing mock manual candidate refresh remains unchanged. This does not measure actual network, browser paint, scan-to-fill, or VPS latency.

## Exact evidence

- Patch: `CCTT_J136_Options_Desk_Research_Progressive_Loading_REVIEW_ONLY.patch`, immutable commit `eb0699047f2f5aedee42e333c008a330fd2c10d9`, blob `0db3d047fcd3aa51f8ed23a8eeb90978206d2411`, SHA-256 `850c3381b539e1b82d76efe8474ce12e6ca7cf38b2c9a0a8f6dd6574010e7bd5`.
- Parent J135 exact source SHA-256 `e780e384d0faa53d791341ed6ccecfef4b0e74dc5ee2ec29614355fb39f579c0`.
- Candidate exact 1,019 source paths, SHA-256 `09830d36b12a2bbf18dd27e56a3f0b4a938fea5d47772d337c16f7f93cdcf3ec`. Only OptionsDeskPage.jsx and OptionsDeskOwnedAudit.test.jsx changed. Independent forward/reverse application verified.
- Augmented baseline: 7 expected regression failures, 62 passes; separate baseline controlled timings 2/2 pass. Candidate focused 88/88 in three suites; full independent exact regression **1,607/1,607 in 79 distinct suites**, 16 disjoint shards; zero failed/skipped. Raw receipt archive SHA-256 `b1a5d1933ef3f0c089ec068f3411fa2da5618f1d247feae33a0a743fc49ee18f`; actual optimized CI build exit 0 with 91 assets ledger SHA-256 `72d925119b0b20b366d07b116593599cc5079736570033762673bbd90c82184a`, Node 24.24.0, Router 7.18.5, test-only CJS mapper.
- Fixed 51-response synthetic browser fixture, 54 runtime assets / 2,430,167 bytes; +864 B vs J135. Fixture ZIP SHA-256 `f92740af56d4f4fc57d0bf32212bc2208b946da73f09d8e4a104d3805f961f3c`, same normalized fixture payload and observer. Physical latency is **not** measured.

## Required next gate

Sequential same-environment desktop/mobile physical browser comparison, all original route populated/error/empty states, required account-scope and option research checks, no overflow, no unauthorized upstream/provider/order calls. Preserve existing J129 accepted ordered release until this gate is verified. No live order behavior, broker permissions, settings, VPS or main change.