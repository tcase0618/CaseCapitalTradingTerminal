# J+50: X-Factor observed history and passive attention integrity

Review-only on T-Dot. Exact base J+49 (document commit 76377a134a2de1700d2b064d340fa9024c316123). Apply only after J+49, not to main or the current VPS checkout.

## Reproduction
The previous per-universe pre-seed pass fabricated a four-day-old sample by halving current sentiment mentions. The rolling baseline accepted it, so a synthetic prior count of 2 compared with a real current 6 generated a 3x spike, and the synthetic bullish reading could generate a flip. On a true cold start, a passive baseline-seeding observation could become an alert, +3 conviction, narrative lock (+20 scan score in that path), lottery attention credit, and a candidate-ledger tag. These are synthetic/offline reproductions, not evidence that any particular trade or loss came from this code.

## Repair
Retire seed I/O (compatibility no-op), remove it from the scanner's serial prelude, and retain genuine current history. Exclude marked synthetic history without deleting any record. Validate ticker, zoned timestamp and observation window, finite real numeric counts/ranges; old ambiguous Reddit zero and skipped fast Reddit are not measured values. Preserve observed genuine StockTwits comparisons and genuine news/list/options triggers. A cold-start passive observation is written to history, not an alert; explicitly passive-only archived alert rows cannot add conviction/narrative/lottery or candidate-ledger credit and are excluded from the recent alerts return. Absolute Reddit surge remains an absolute criterion rather than a fictitious infinite ratio. No new providers, no changes to thresholds, no orders or live settings, no archival rewrites. Core candidates remain present.

## Verification
- Baseline regression suite: 20 failed, 5 passed. Candidate and independent zero-fuzz replay: 25 passed each. Includes 84-candidate simulated pipeline, real triggers, wrong ticker, malformed timestamps, stale and recent timestamps, invalid numbers, legacy passive, mixed real/passive, ledger and recent alerts.
- 262 cumulative changed-path hashes match candidate and independent replay; all 274 frontend files unchanged relative to J+49 (716 previous frontend tests).
- Mock fresh 84-symbol seed pass, 10 ms per operation: 84 counts + 84 providers + 84 synthetic inserts / 2,648.96 ms reduced to zero / 0.02 ms. This is the eliminated redundant preparatory phase, not a measured live scan or execution improvement.
- Full backend: 3983 passed, 14 skipped, 154 deselected, 126 subtests passed.

## Limits and follow-up
Legacy summary-only alerts without explicit passive evidence remain compatible. System diagnostic count and retained snapshot/derived flags can still show old passive rows; audit them separately without deleting history. Reddit provider failure and partial-source handling, StockTwits message identity/time validity, and stale trending caches require further evidence audit. No production changes, no verified live performance gain. Release remains held pending real VPS/runtime/disk/protection and Windows reconciliation.

Patch SHA256: 8ec32e30fb29e546cf89506ed58aa4b1e6b210d8427a6b92dc6d38f0bdd353cd
Patch blob: 7c637b316dc54ef944da52a002463614af238d91
Patch commit: 790e35f08d5f297d9d063f30f935b3e9698be3df

Exact path hashes (before after path):
2575d8d41297df5f5f27a7056712c088046a0fc8 f1cc2c3460632ca1e049a7a79f20dc2e977ad820 backend/services/x_factor.py
8479b6ea92caa06457888ddd8f339b54224966d5 208de9270d6c2ad85bf13f83649cb8fceea7b552 backend/services/scanner.py
7c8e194a248ba37177c76b4952017e675f22802e 69c1a49bf9a61bb025f935e8b41b519ee5e94354 backend/services/conviction.py
47e8153846f3f2f0d0123f4267ca9760aac48328 e74f237b8e80176dd700362555f5ed8e74b16a74 backend/services/lottery.py
c450f9a6fcf4527f0aad1ead70e1495aa0adc781 554c7e9652d4a4d0d690a720b790ff3b3d23406e backend/services/candidate_ledger.py
0000000000000000000000000000000000000000 92e7ffda695cd56d6735d1060b7b4c2d8d8fab1a backend/tests/test_x_factor_observation_evidence.py
