# J143 — Scanner persisted timing and count integrity (review only)

Parent J142 immutable handoff 444106096f70b335025804456e17b5acf4ea3c63. Apply after J142. Exact candidate source SHA-256 372cd336af7cb1960e3ae37f8a82c217256241f6660005e49c8b14ad52722a5f, 1019 files. Only Dashboard.jsx, ScannerDisplay.test.jsx, SettingsPage.jsx and SystemDiagnosticReceipt.js changed. Backend source byte-identical (J142 full backend 5,872 passed).

Patch bfe245e47f4f0ecc199567758ec5057e67bb3fa2; SHA-256 3acf4783e7a8cf0e82286d0254fef9a6118b5f3f0870aade3c6a51ef93bc8c6f; blob cbb254896120177a45d3be21326d7b6184ccb6b4. Immutable fetch exact; git apply --check against parent passed.

## Before and after
- Before: Scanner footer counted results as scans, defaulted unavailable cache rate to zero, and lacked independently validated timing. After: persisted rows and cache rate explicitly sourced from existing passive /status receipt, valid measured zero distinct from unavailable, impossible counts or invalid timing withheld, failed reads explicit. The Scanner exposes stored start, candidate-ready, elapsed, observation and bot-state mirror. Receipt independent of currently displayed table; not DB save completion, provider freshness, order or fill timing.
- Shares J142 strict timing projection with Settings. Same 11 Scanner GET subscriptions and existing intervals; no extra POST, source read, scanner or policy changes.
- Fixed 51-response/24-route fixture bundle: 54 runtime assets, before 2,442,636 bytes, after 2,434,452 bytes, 8,184 bytes smaller (-0.335%). Identical normalized fixture payload, route registry, fixture server and observer. Physical browser first-use time, actual-provider scan/fill and VPS state remain unverified; no latency saving claimed.

## Offline gate
- Augmented parent: 3 intended regressions failed, 85 previous passed. Candidate focused 126/126 across three suites.
- Full frontend 1,627/1,627, 79 suites, 16 disjoint shards, no failures/pending. Node v24.24.0, Router 7.18.5, lock SHA 4180f560f24ea18305e4fe9a56168684b999789f5a5c4db65888967fcab7fa6b.
- Optimized CI build passed, 91-asset ledger SHA 958fbe6b461d55f5455788b33898ca7e420610b89d92365df08e4f91c62ee61d.
- Focused receipt SHA 697d857043085d54d8951cb8201966709fa1381de865dda17566563c00a901be; build receipt SHA 2d1c11a55d34cbe960fcd58bc8ded21ee822fb60f769a897d891eec136fc8503; full regression SHA c6df3d5ccdcf9ecd909da661a42ff75925338020fa605111dc6e112bf4c57b4e; fixed fixture SHA 3f35459c9d21d977eaa54fe0c3497fa9cd47e58f6b8876f7a53d37563b6c59a5.

Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged prepublication. T-Dot review artifact only, not runtime applied or deployed. No live order/protection/settings change.
