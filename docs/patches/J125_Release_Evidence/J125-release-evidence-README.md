# Case Capital Trading Terminal — J125 release evidence inventory

**Review evidence only. No main merge, deployment, restart, settings change, order, or live balance claim.** The starting application commit is the exact main e1912bf355d35ea90cb60c1aa492509fa64229f4. Existing V4 is part of that base; do not apply the separate historical V4 deployment artifact again.

## What is verified
- 60 canonical ordered patch files represent 62 selected original review artifacts (of 73); 125 numbered successor patch files, J+1 through J+125. Total **185 distinct patch files** in this review dependency sequence, not every historical conversation or speculative experiment.
- All 185 file contents matched the expected SHA-256 and Git blob identities in the existing locally retained review artifacts. Separately read the exact repository path from each immutable GitHub commit: 185/185 returned the matching Git blob SHA, no missing paths or mismatches.
- No duplicate patch names, SHA-256s, or Git blobs. The J87 final manifest is selected, not the earlier superseded draft; the canonical J semantic adaptations are selected instead of applying the replaced original files twice.
- Explicit order checked against the [canonical J handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/c0923c49115e7e465d2c5f9a267a449ecc2bfc86/docs/patches/CCTT_Consolidated_Release_Handoff_J_2026-12-27.md), the immutable J+15/20/25/32/37/45/53/57 handoff chain, J+58–125 stage-labelled immutable commit and its exact changed patch path, and surviving exact incremental manifest records (35 numbered stages; J87 final). No unnumbered stage inferred from filename. No current artifact identity or order blocker.
- Independently rehashed the existing exact J125 candidate: **1,006/1,006 filtered source file SHA-256s and 566/566 cumulative changed-path Git blobs**, no missing, extra or mismatched paths. Source filter excludes generated build, node_modules, .git, __pycache__, .pytest_cache. This pass checked bytes, not Git file modes or a newly rebuilt full dependency chain.
- J125 existing independent offline verification: 5,812 backend tests passed (16 skipped, 154 deselected, 128 subtests); 1,225 frontend tests across 73 suites; optimized CI build passed. Those prior recorded results are separate from this hash-only pass.
- No fresh complete replay from main, physical PostgreSQL concurrency, actual signed-in production browser, real broker stop/order state or running VPS SHA is established by this inventory. Actual official PG17.12 disposable test bootstrap succeeded but the environment prevented Unix socket creation; real transaction tests remain blocked.

## Files and immutable bundle hashes
| File | SHA-256 |
|---|---|
| J125-release-evidence-inventory.csv | be1f6239dec087d22a4bb19048f4a643f4d4bb3e8cba661393fc85d5b9f377cf |
| J125-release-source-sha256.txt | ffa01d51e22599ddf26db5f57401dfc81d74dd9950974dd154967abe23dc3ce9 |
| J125-release-changed-blobs.txt | 20ecf952f7824f5b66d42e279b677c26100bb0f28df7a0424eab7d1648fdb652 |
| J125-release-verify.py | 46bc83cc6c3759faaaef8c82579b41eb9a25ccd1aaa970ea42320860eaf6c1a5 |

CSV is ordered by apply_index, includes immutable repository paths, commit refs, exact patch hashes, order evidence and verification status. Canonical labels J-base-1 through J-base-60 are order positions, not original artifact numbers. Blank incremental counts mean unavailable in surviving local manifest evidence, not zero. Each remote commit is an artifact/document commit, not the deployed application commit. Latest [J125 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/fcfa91e032cfacb777a48179b71f99ee493151c0/docs/patches/CCTT_Atomic_Notification_Guard_and_Protection_Consistency.patch) hash 50cb0df9f2ddfbcf1a8f2c875e65eed98df5d4148c0e8bc75afc5fa605b82f50, Git blob b98920321a2f2cfb1e5804dcdfd96def29d90ab5.

## Codex reconciliation instructions
1. Inspect exact repository HEAD/main and actual proposed review source. If base differs from pinned main, stop and review delta. Do not reapply old V4, force patch context, use optional variants or blindly merge T-Dot's artifact branch. The latter contains review artifacts rather than a single verified production application tree.
2. Obtain only the CSV-listed exact artifact paths from their immutable commits (save into one flat dedicated scratch patch folder). Do not substitute a similarly named standalone or draft. Verify first:
   python J125-release-verify.py --patch-dir <dedicated-patch-folder>
3. On an isolated review checkout of the exact base only, apply CSV order once with git apply --check --binary then git apply --binary per artifact. Stop on any conflict. Never apply to a working/deployed tree; no automatic commit, merge or deploy. Do not apply the superseded originals for canonical J semantic adaptations in addition to their consolidated replacements.
4. After independent reconstruction run:
   python J125-release-verify.py --checkout <isolated-J125-source>
   Script is read-only, no downloads, Git application, or deployment. Exact checked-in file filter must match both ledgers.
5. Independently rerun controlled backend/frontend suites, optimized build, route/browser tests, report file modes and compare candidate source identities. Obtain actual isolated database transaction/concurrency proof where supported before relying on atomic guard behavior. Do not use user database, live broker, Telegram or provider requests to test. Record physical tests not run.
6. Before separately authorized deployment, verify actual running version, runtime/config/DB migration and backup/rollback conditions, broker capability/protection by supported holding type and current provider evidence using approved read-only scope. No order actions or blanket unrelated-buy halt caused by unsupported fractional broker stops. No profitability or universal speed claims inferred from offline tests.

## Excluded research and variants
The 11 deliberately excluded original canonical artifacts (#2 strict source integrity, #3 direction evaluator, #6 independent Options lane, #7 Day2 sequence evidence, #14 shadow signal integrity, #18 contract comparability, #20 regime anchor, #21 target basis, #22 learning score, #23 trade score, #24 case confidence) remain archived as described in the [original review manifest](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/dc0fb3ad3cc191cb4cd0d921703bfcb5ed38e6f4/docs/patches/CCTT_Exact_e1912bf_Combined_Review_2026-12-24_v2.md). Do not apply them to make a count look complete; later numbered repairs are only the exact selected artifacts. Blood language comparative labs, unmounted synthetic accounting-generation research, earlier rejected strategy/Atlas experiments, design documents and optional proof scripts are not additional dependencies. If a selected patch incorporates a research-only/display-only feature, its documented scope and authority boundary remain unchanged. No unlisted artifact is claimed applied or deployable.
