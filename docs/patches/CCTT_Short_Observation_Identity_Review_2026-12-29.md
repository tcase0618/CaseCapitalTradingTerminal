# J+57 — Real short-interest observation identity (review only)

**Base:** exact J+56 (272 cumulative blob hashes); main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. Apply only after J+56. No live requests, new orders, settings, deployment or strategy threshold changes.

While profiling the scanner's serial short-interest write/prune/read path, a more important correctness failure surfaced. The PostgreSQL collection adapter chooses the ticker as a generic document key when there is no explicit ID. The scanner wrote repeated short observations with the same ticker key; PostgreSQL's conflict-do-nothing caused later observations to be lost. This makes the historical change feature depend on an old retained observation rather than the latest eligible observation.

The fix supplies the normalized ticker plus exact observed UTC receipt timestamp as an explicit key. Exact repeated receipt remains idempotent; distinct receipts persist independently. No global document-key migration or legacy rekeying. Existing legacy rows remain readable, and normal 60-day pruning can still remove them using the original ticker key. The existing historical 30–60-day lookup, numeric validity rules, score formula, and report-date-unverified labels are unchanged. This repairs collection identity, not verification of reported short interest or a new buy edge.

Synthetic adapter/connection replay, 84 symbols × 4 observation days: old 84 of 336 retained; fixed 336 of 336 retained. Journal insert count rises 84→336. This is evidence of corrected writes, not a latency claim. It also means additional storage on a VPS with reported critically low disk headroom. Snapshot retention remains 60 days; audit events remain append-only. Do not deploy without verified capacity and receipt-volume review. No historical observations reconstructed, no assumption this explains any live trading loss. Parallelizing the write path was deferred until failure semantics and disk impact can be validated.

Before: 5 fail/1 pass. After: 124 focused pass; independent zero-fuzz replay **4,150 backend pass / 14 skipped / 154 deselected / 126 subtests**. All 273 cumulative path hashes match after testing. Frontend unchanged from J+56.

Patch: [CCTT_Short_Observation_Identity_after_FINRA_Integrity.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/422f250435a6aebd021d002011a2c13172cfaab8/docs/patches/CCTT_Short_Observation_Identity_after_FINRA_Integrity.patch)
SHA256 f30a9e998a7d2eb8e72cd470fc4b8b8b86bc7ee01f0d71df08c8ad72c168c59c
Blob 32dfb0e808dc5f6620410f8884e82407bb0f5dd2
Cumulative ledger 273 SHA256 9c57bc3bba9c053020c39bbc9925d6cd2eb86f148a4ea6039d72fa6fa721a8d4

| Path | Before | After |
|---|---|---|
| backend/services/squeeze.py | 9ae99454fae6167bbbd7cb1579aeeead4b889ed9 | 0c89dc9cb4bed814995d3e8fc81f3bed78a2d146 |
| backend/tests/test_short_observation_identity.py | new | dc356c2960449ef90df12efb40bf9ebe140b2034 |

Review-only. Exact running release, disk headroom, protection and live behavior remain unresolved.
