# CCTT J+72 — Stage 6 discovery-to-PM shadow observation lineage, 2026-12-29

Review-only, after exact J71. This is a research attribution repair, not a buy strategy, execution change, or speedup.

## Reproduction and correction

The discovery ledger hashes the original cycle, uppercased ticker and case-preserved nested screener/source/default CORE. The shadow contract instead hashes the full-terminal cycle, ticker and lowercased PM route. In Core, the first ledger write uses its original finished_at before the coordinator assigns the full cycle ID. In specialist scans, case and route may differ. Ticker-level PM merging further makes it unsafe to infer a single source from the prettiest lane. A legacy direct match can still be an incorrect join.

Preserve the existing contract ID and legacy observation_id for compatibility. Do not rewrite old history. At the existing immutable observation write, attach a transient source reference only for an acknowledged new upsert and unique natural ID within that input. Clear inherited references before the writes; failed writes and existing/malformed receipts are not assumed to be newly captured. Store an identity/selected-field SHA-256 fingerprint of the source observation, not a claim that it has been independently read back. PM passes the metadata from the actual single source evaluation, including selected independent alternatives and rebound source decisions. Merged or representative-only decisions remain ambiguous. Validate against the exact full-cycle or explicitly preserved Core cycle, ticker, case-preserved selected screener when available, and chronological decision time. Source route never changes the original PM route. Add explicit source_observation_id and source_observation_lineage to the existing shadow packet and retain Core original cycle ID. No new inline database reads/writes, provider calls, future price evidence, orders or allocation decisions.

The offline `python -m services.shadow_lineage OBSERVATIONS.json CONTRACTS.json` accepts two explicitly supplied JSON arrays and counts legacy direct unique IDs, exact source readbacks, unbound/missing/duplicate/conflicting rows and missing quote evidence. Validate unique explicit IDs, source fingerprint and actual retained identity/price/quote/time fields, chronology and scope. Duplicate contracts pointing to a source cannot both count as exact. Only selected immutable fields are fingerprinted (not mutable return/outcome fields). A matching observation is still not a verified executable quote or an actual fill. Keep unknowns and ambiguous rows visible; do not use a ticker-only or inferred legacy match for return comparisons.

No paired retained production observation+shadow export was located in the authorized offline Atlas files checked. Do not report a production join rate. The next actual selection-versus-timing study requires both verified retained inputs, with strategy/session, quote coverage and costs, not close marks masquerading as execution. This audit is offline only; no change to the current sequential ledger/shadow write ordering.

## Matched benchmark and comparison

Five paired controlled executions through actual record_scan_picks, PM merge/evaluate and shadow builder. 84 synthetic discovery rows, 80 PM contracts, 4 two-source overlaps, 341 identical fake database operations, zero broker requests. The same PM decisions, scores, allocations, legacy shadow identities and all prior persisted fields match exactly (excluding only new lineage metadata), normalized digest 56ad421fe66f1debf836f540ada7717a2de2c6603e41f78516c4efddfb08b9c2.

| Scope | Before median ms | After median ms |
|---|---:|---:|
| Discovery ledger writes (mock I/O) | 10.339 | 11.564 |
| PM merge/evaluate | 11.365 | 12.633 |
| Shadow build/write | 3.254 | 4.997 |
| Combined ledger+PM+shadow | 24.778 | 29.243 |

Combined samples before 29.562,23.233,22.947,24.972,24.778; after 33.187,24.418,28.571,33.233,29.243. Roughly 4.5 ms added to this synthetic CPU/fake I/O path; no added I/O. This is a correctness cost, not speed improvement or a full terminal cycle measure.

Legacy direct unique hash matches: 19/80 (23.75%) before and after. New explicit source links independently matched to fixture readback 76/80 (95%), 4 merged contracts unbound, 8 source observations unmatched (two per merged contract). Do not conflate the old 19 direct hashes with validated matches. In the separate small fixture: 6 contracts, 4 exact readbacks, 2 unbound, 1 of 4 missing quote evidence; 2 legacy direct hashes, including a duplicate-source case that must remain unbound. Mixed case, default Core cycle, independently selected Day2 alternative, existing row, ledger write failure, duplicate/missing/conflicting readback, scope/ticker/mark conflicts, offline unqualified display representative tested.

Actual current full-terminal scan elapsed/PM-to-submit/fill timing unverified. Prior saved scan 15:02 ET visible at 16:05 ET (display 5m as_of15:07, actual63m); no claim of live speed or strategy profits.

## Verification
13 new tests; 61 focused pass. Full controlled backend suite 4283 passed, 15 skipped, 154 deselected, 126 subtests passed. FE sources unchanged from prior 755 tests. Exact candidate/replay tree verified after independent patch apply; seven changed files, prior J71 291 paths/794 source. J72 294 path ledger SHA256 73b60fe18965c848e62765f07cae6e13eb2dbf8b64cc4bbdd74071673a695100, 796 filtered source SHA256 d51eab9a51db95324e0a5db25a50cfe6d5d7f9c2f12b9b8ccf397add4afe31cd. Patch SHA256 30cb591ce0b5b357be085b4d5db28d503b4d4f9b21fe06de92be9093bc236cb4. Apply only after J71. T-Dot review; main e1912bf355d35ea90cb60c1aa492509fa64229f4 and VPS unchanged.
