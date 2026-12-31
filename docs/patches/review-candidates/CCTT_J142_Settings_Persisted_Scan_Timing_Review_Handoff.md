# J142 — Settings persisted scan timing (review only)

Parent: J141 handoff commit b8b7f84c43b62ed2994f6e4b57b7a2869a0801ad. Apply after J141, not directly to production; exact source digest J142 22fab23c0bab25e588872baee8046cf2434ca392a905f783093549d11b7b9365 (1019 source files).

Patch commit: 26f3b2b0b4a65ad10d93c68420bff51966849f69. Patch SHA-256 548a1102e1ec9fd5c2a703fd30d5f7e49c3fe84d821056cbe734311aab625f4d; Git blob 0f754eabba92fa5b08f676538190b7a86d9790f6. Fetched immutable commit and verified exact text.

## What changed
- Existing passive desktop diagnostics expose sanitized J141 status receipt through the existing status read. Settings presents the stored scan start, candidate-ready timestamp, elapsed duration, returned count, observation clock and bot-state mirror agreement.
- Unknown, failed, unavailable and clock-only scope are explicit. Receipt does not attest database save completion, provider freshness, order submission, broker fill, current protection or execution authorization.
- Before: Settings lacked independently validated persisted start/ready/duration. After: receipt becomes visible on the same response; same seven GETs, same existing status read; no additional network, database read, polling, POST or order authority. No measured live scan duration or page-population saving; synthetic evidence only.

## Gates (offline exact candidate)
- Focused backend 36/36, focused frontend 36/36. Baseline six intended backend regressions failed (two controls passed); frontend one intended regression failed/35 passed. Optimized CI build passed; 91-asset ledger SHA-256 b5946ddf22d5ffd4566399d51d347443acc4dfd9c5d3b829b39b988d44da2f9d.
- Full backend 5,872 passed, 16 skipped, 154 deselected, 128 subtests, no failures; pinned Python 3.13.5, no external/live/execution switches.
- Full frontend 1,624/1,624 passed in 79 disjoint suites, 16 shards; no pending or failed. Node v24.24.0, React Router 7.18.5, lock digest 4180f560f24ea18305e4fe9a56168684b999789f5a5c4db65888967fcab7fa6b.
- Fixed 51-fixture comparison retained normalized response and observer, 54 assets, 2,442,636 bytes vs J140 +3,711 bytes. No physical browser run or deployed endpoint check. Do not claim page speed/live recovery from fixture validation.

## Evidence digests
- Focused/build ZIP c46eef1d78bb90d9267c37f139eba45a2a605625b0f05737f131d5887b090074.
- Full backend ZIP ac9e27ee123f4fc9ff8c27b6f2b9c77a8986c1707f28ab8544c95b5fa46673e3.
- Full frontend ZIP e4bcee50c5cb636f83dfa1aca496c76121cb87a3f840cc01de478ab90f3e16fb.
- Fixed-fixture ZIP 13aa31d25a9a7053d087fa112e47c28ebcbde51ebf8185c70bdd637eda92645e.

Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged at pre-push check. Review artifacts only on T-Dot: not applied to runtime branch, no merge, deploy, order or production change. Physical browser and live database recovery remain unverified.
