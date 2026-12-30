# CCTT J+96 — native Python options selection and broker outcome evidence

Review-only patch based on the exact reconstructed J+95 tree. Do not apply directly to bare main, cherry-pick over a diverged checkout, merge, deploy, restart, or submit orders. No provider or broker calls were made. J95 PM structure mandates and all current live order gates remain in place. Main was verified unchanged at e1912bf355d35ea90cb60c1aa492509fa64229f4 before review.

## Repairs and controlled 84-row checks

| Stage | Baseline | J96 | Interpretation |
| --- | ---: | ---: | --- |
| Options contract selection median | 23.178 ms | 6.221 ms | 73.2% lower on 84 contract chain, selected contract and all five alternatives unchanged; resident Python, not Blood |
| Selector p95 | 90.367 ms | 26.769 ms | controlled host tail only; contention affects p95 |
| Pharma fresh-price valid discovery / PM routing | 84 / 84 | 84 / 84 | all valid discovery preserved |
| Pharma mixed stale/ambiguous cases discovery / PM routing | 84 / 84 | 84 / 21 | all discovery retained, only matching event/date/clock evidence reaches PM |
| Options expectancy mixed verified/mid-only sample | 84 | 42 | invalid outcomes cannot train throttle; synthetic mean +67.5% to evidenced +60%, not actual trading results |
| Options expectancy valid sample | 84 | 84 | +60% identical artificial full-fill return |
| Historical Alpaca Trade Floor mixed sample | 84 | 42 | synthetic +5% mean becomes -20% from evidenced retained outcomes |
| Historical Alpaca Trade Floor valid sample | 84 | 84 | -20% unchanged synthetic fixture |

Options selection replaces DataFrame-wide apply/filter/sort churn with resident record normalization and ranking; retains narrow pandas operations for legacy dtype semantics and original selected-row rendering. Standard/scout full result oracle, threshold/dtype/quote and malformed cases: 3,324/3,324 final differential in available repository environment, 202/202 extended boundary cases, 208 golden outcomes across pandas 2.2.3 and 3.1.2. Requirements pin pandas 3.0.2, not available in the offline test environment; Windows/exact pinned integration still needed. No strategy changes or permission changes. No claim of end-to-end scanner or scan-to-fill improvement.

Pharma rechecks existing dated-event/identity and receipt timing at specialist discovery and PM handoff; no new scoring thresholds. Mixed synthetic medians 25.65→12.57 ms on one repeat; valid timings varied under shared-host contention, no definitive speed claim.

Options expectancy writer binds returned entry/exit order IDs, symbol, side, quantity, timestamps, fill prices and full-lot arithmetic. Legacy rows may qualify through one bounded saved-trade lookup only if independently matched; hypothetical mid-price, missing and contradictory receipts, duplicate rows/order IDs cannot influence operational learning. Saved lane throttle reader now checks receipts, stats and existing thresholds before use; passive historical display remains diagnostic. **Review caution:** invalid retained legacy .5 or 0 multipliers return to the existing neutral fallback, which can increase the *hypothetical* nominal budget relative to an unsupported old throttle. In a fixture 84/84 rows remained visible, $100→$200 versus an unverified .5; valid .5 unchanged. This is not new buying authority or a live allocation. Require ordinary PM, execution and risk gates and operator review before release. Benchmark 84 row valid expectancy 0.838→7.564 ms and mixed 0.851→4.493 ms; one bounded lookup cost is accepted for evidence integrity. Saved throttle candidate fixture 9.847→15.023 ms median, not speed improvement.

Historical Alpaca Trade Floor repair and outcome writeback use the selected broker namespace (paper/live base or explicit paper-only legacy missing field), not a bare client ID shared with Public. This blocks cross-broker closed-record rewrites. Alpaca equity execution is retired; this repair is to retained historical diagnostics/shadow learning, not live trading. Only recorded verified sell-fill status/source, explicit non-exclusion, finite numeric outcome participate; raw/missing/unverified records stay in history. One bounded cohort and reported total expose coverage; actual matched phase evidence requires unique linked broker/parent and matching reported return; unknown phase outcomes do not train proposals. Active weights/config unchanged. Mixed 84-row shadow median 2.397→1.370 ms; valid 2.036→2.132 ms. **Limitation:** legacy Alpaca sell attribution still needs independent full-lot identity/quantity and later-cycle review; a recorded verified status is not independently re-audited broker truth. No claim of actual account result.

## Patch and reconstruction
Patch: CCTT_Strategy_Native_Options_and_Broker_Learning_Proof.patch
SHA256 a4dde2a7c7993e3f0a2720bcdf4860d3885e267ea46a61edbaf1e62806dfa4dd
Git blob 1aa0411a03d64d1d02d9445165a6aa70f881116f
Exact 16 changed source/test paths; 423 cumulative paths SHA256 d1ab1ffb787c0b50d6636d81ba7d49ad4719da5dcc816a5a010f0e7240d00d9a; 883 filtered source SHA256 64ee63e98f1c7a5f0ad14c4e3d9ecb4ed4a9dab57bf2000b60a7de916f1af245. Independent rebuild from exact J95 passed git apply check and identical complete source manifest.

Focus: 255 options selector tests + 2 subtests, 251 options outcome/reader tests, 108 Pharma tests, 85 historical Trade Floor tests. Overlapping focused totals are not additive. Full integrated results below.

## Final integrated verification

- Backend 5,128 passed, 15 skipped, 154 deselected, 128 subtests passed (controlled offline session; existing dispatch/integration exclusions retained).
- Frontend 780 passed across 41 suites, production build compiled successfully.
- Exact 883 filtered source files and manifest independently matched after tests/build. Patch at immutable T-Dot commit 0c40c5c63d366679d961b7daf95190652f104e1a, blob verified exact.
- Main unchanged; no actual VPS deployment or release identity established.

## Newly reproduced spread binding defect — follow-up, not repaired by J96

Blood Phase4 independent J94 oracle exposed an existing SHORT leg selection bug; reproduced unchanged on exact J96 options_engine.py SHA256 392da9e42d3b523bd11fe5a5e82f29ee196017365dc467c2ae126f1cccf066db. In synthetic fixture the selected long call was ABC270203C00010000 (Feb 3, 2027), while build_spread selected ABC270330C00015000 (Mar 30, 2027), yet reported Feb 3 expiry and same-expiry risk/payoff arithmetic. The short leg came from an unbound raw chain. This is not an actual order or observed loss. J97 must bind short OCC root/right/expiry/strike and valid actual quote/debit, preserve valid spreads/discovery, reject malformed and mismatched evidence, and independently test downstream structure/receipt handling. Do not release spread construction based on J96 until this is reviewed. J96's selector optimization is an independent verified improvement, not a spread risk fix.

Local Windows storage work is separate; current cloud tests do not establish laptop or VPS runtime state. No trading/setting/deployment changes.
