# Public execution quote identity review — 2026-12-27

**Review-only incremental patch**: exact J → Claude → catalyst timing → BUY receipt → retry receipt → this patch. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No production deployment, broker calls, live orders, settings or strategy thresholds changed. Actual VPS SHA and live frontend still unverified.

## Reproduced in offline actual order entry points
- In-memory REST broker: two conflicting price rows for the same ticker, stable last row. In both initial quote and final pre-submit quote scenarios, baseline called mock submit and returned one order (limit $2). Corrected both: zero mock orders; per-ticker identity conflict reported.
- Rebalance sell: requested ABC, broker returned OTHER only. Baseline used its first returned quote and submitted an ABC mock sell (one submission); corrected zero. Valid exact ABC receipt still submits one mock sell.
- Protective exit refresh and REST ratchet monitor used last-row-wins duplicate marks and could use an unrequested symbol. Corrected conflicting observations cannot price the affected exit or raise its ratchet; unrelated clean holding remains usable. Existing bounded recovery, separately timestamped last-trade protective limit and genuine validated marks remain intact.
- Normalization could hide contradictory aliases before execution or SDK stream validation. Preserve original symbol conflict marker/names, bind callback identity/type to the same quote index, and propagate conflict to research quote index. Explicit non-equity, malformed identity and failed response envelopes are not accepted as equity quotes. Identical duplicates remain valid; a new unambiguous observation can recover through the existing retry count.
- Explicit malformed per-quote outcomes False/0/empty are no longer silently successful, including protective last-trade branch. No extra quote attempts or new spread, price or strategy thresholds. Normal preflight and original final-price checks retained.

## Verification
30 new regressions; baseline 27 failed/3 passed, corrected all pass. 181 focused tests across execution, amount fallback, ratchet, rebalance, stream and scanner. Full offline 2,738 passed, 14 skipped, 154 deselected, 126 subtests, exit 0. Prior J 185 source hashes and four subsequent immutable patches reconstructed and verified. Nine changed paths independently applied at zero fuzz and matched byte-identically. Prior frontend 603/build unchanged, not rerun. These are synthetic order-path reproductions, not a claim of historical incorrect fills, actual savings or profitable edge. Live release preflight still required; no broad freeze of unrelated buys or exits.

[Patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/610748ebce22c1b6310a0304b2fba337b2cf3901/docs/patches/CCTT_Public_Execution_Quote_Identity_after_J_Claude_Timing_Buy_Retry.patch) SHA256 87d8f4652a016eaa1528aee59371c872bfa6e8f3bd8b53feb287d25fd8c43e32; Git blob ca10a11954f5f9b0ed40f53183566b3342217470, exact remote verified.

| Path | Pre-patch blob | Post-patch blob |
|---|---|---|
| backend/services/public_quote_identity.py | ABSENT | ff75b2514227c9b5caf7dc488c5210b97837929d |
| backend/services/public_api.py | 53d3d3d0f08a8fb091a67c81aefde1389400deb2 | 31c669e5f3fe9fef71d3e75b21a979a134766049 |
| backend/services/public_quote_refresh.py | d4728901a568f9070dc44f3bbce57955e86ec092 | b6cad4ad2fab0fa3c22d15f07a2aba306b7807c4 |
| backend/services/public_execution.py | bce7ec25faede15dd8befa49c5dd09d955aa356c | 3236f38db9bd600926dcd05a640c74e6eb40c397 |
| backend/services/pm_ratchet.py | b0450ff85dbd51efa44b65712c5a2e57a1723be4 | a99cfc7674727eb91bcdc72134f1f9e9d9e4c858 |
| backend/services/pm_rebalance.py | b483c0942aa3a692de1f3f4ec5c3511e69b876e6 | a2d35700680c70c17ff32ae0ba5c228a27530e81 |
| backend/services/public_price_stream.py | 0fda4442a912cd48fef4ab3ce57a797206a9f02a | 4b52f3144af82d28140739183e9816e5f98d28a4 |
| backend/services/pricer.py | 81dc15152446c70ed1f687b203143edc26d2228b | e8d6a3d6d64e1c12d74c5f938cbdc907f3ace51c |
| backend/tests/test_public_execution_quote_identity.py | ABSENT | d8965bf5018b1a70e89730ce948104ab6682d8ea |
