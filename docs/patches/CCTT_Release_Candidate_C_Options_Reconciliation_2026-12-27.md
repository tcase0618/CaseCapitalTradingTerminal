# CCTT release candidate C — Options reconciliation integrity

**Status: staged behavior-repair candidate, not deployed.** Prerequisite [B1](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/60c0d9fb0759907f717c4ffc771381b464e0bfc2/docs/patches/CCTT_Release_Candidate_B1_Frontend_Connectivity_2026-12-27.md), which itself requires [A](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/54b6dbca4ee9da4529961a8456cd67ff370af786/docs/patches/CCTT_Release_Candidate_A_Portfolio_Reporting_2026-12-27.md). Exact main base e1912bf355d35ea90cb60c1aa492509fa64229f4, immutable patch source 95cda85ad4f0625e1f3326af612a370282a86ecd. Canonical 73-artifact ledger remains unchanged.

## Scope and release decision

| Artifact | Why included | Behavior |
|---|---|---|
| #48 Options fill/risk receipt | Requires B1's #45/#46 positions/orders receipts | Defer reconciliation when returned position/order coverage is unverified; distinguish genuine empty and unavailable; independent readable unique long positions can still be monitored; invalid, duplicate and short positions are not certified. Changes actual reconciliation and monitor participation, not stop thresholds. |
| #50 Ratchet continuity shadow | Necessary dependency of #51 and #52 canonical UI and regression hunks | Preserve a review-only candidate continuity record where exact retained order/lot evidence permits; execution authority remains false. No new ratchet exits. |
| #51 Actual fill receipt | Requires #48 scope/identity and #50 test/display context | Require actual filled quantity, price and identity instead of substituting requested limit or order size; unverified associated fills deferred, unrelated valid receipts retained. |
| #52 Fill replay integrity | Requires #51 actual fill data and #50 continuity context | Existing lot matching, sell replay, partial and residual checks, lot compare-and-set and transaction-scoped lock on existing option trade rows prevent duplicated or fabricated ledger outcomes; changes reconciliation persistence and learning eligibility. |

Trying only #48/#51/#52 failed at #51: the ratchet continuity test file did not exist, and two Options Desk hunks required #50's UI and regression context. Applying #50 before #51/#52 resolved all three exact apply checks. **#49 was not required for this tested source stack** and is intentionally excluded; however, #49 corrects Quality/Scheduler/Command Center consumers of the new risk receipts. Do not claim those status displays are fixed in C. Coordinate with the separately verified #49 companion before production use of those indicators.

This package changes actual behavior in Options fill synchronization, monitor coverage and PostgreSQL existing-lot persistence. It is not a purely visual release. No new trading strategy, price/stop threshold, broker route, budget, schedule cadence, or autonomous order authority is added. No actual broker calls, order submission, cancellation, or position changes in verification. Only the paper Options path is targeted by the logic; no claims for live account behavior, Public fractional protections, or realized profit improvement. Masked routes are consistency evidence, not confirmed account identity. A returned scope is not necessarily complete broker history. Growing cumulative or ambiguous partial fills may remain deferred by design rather than fabricate outcomes.

## Reproduce in a disposable review checkout

Reconstruct exact B1 per its ledger (A then #36–47). Verify every A/B1 result blob, treating B1 overlaps as final for that stage. Do not apply in production or reapply base patches.

```bash
set -euo pipefail
test "$(git rev-parse HEAD)" = e1912bf355d35ea90cb60c1aa492509fa64229f4
# B1 with A must already be applied and result blobs verified.
REVIEW=95cda85ad4f0625e1f3326af612a370282a86ecd
P=$(mktemp -d)
trap 'rm -rf "$P"' EXIT
while read -r sha blob name; do
  git show "$REVIEW:docs/patches/$name" > "$P/$name"
  test "$(git hash-object "$P/$name")" = "$blob"
  printf '%s  %s\n' "$sha" "$P/$name" | sha256sum -c -
  git apply --check "$P/$name"
  git apply "$P/$name"
done <<'PATCHES'
80b372ed6c1bcea57df4485882b77f189d2229e625c2d0f9831311eb8d924297 5714a57ec062ae8ae2b7e29815f008385e79a0db CCTT_Options_Fill_Risk_Receipt_Integrity.patch
22d3d8e2e0937610084a10e6b48cac9747f929aefeb602ab06cc0fb55a6e512c 269a449e08bc2d94cef0073aace8623a711d8d31 CCTT_Options_Ratchet_Continuity_Shadow.patch
d2d0617c1e96d28365c675713396660e741053a043550755af8e91d86ea713c7 61b70f9c9af2b01b8d8a19456ab6de9503c1b194 CCTT_Options_Actual_Fill_Receipt_Integrity.patch
25aba945266fd66b13b89c301af69bccfb1daf1bdd9e0031bb9a82e34d26c230 28469902bce170d5af53ce9ba2cc8f0d89c6f4fe CCTT_Options_Fill_Replay_Integrity.patch
PATCHES
git diff --check
git status --short
```

Four immutable patch blobs and local SHA-256 verified, all A/B1 changed-path blobs checked before applying. Eight C paths, four already B1 paths and four new absent-at-main test files; all exact immutable main path checks match. Independent replay using a separate B1 copy and zero fuzz reproduced every C changed-path byte.

| Path | Exact main Git blob | B1 Git blob | C Git blob |
|---|---|---|---|
| `backend/services/options_desk.py` | `e83572dd7b86fc8f7958a83e6100cc6636d4dac2` | `0872a22f70a6dfd68bca1aaa343f168d5eebf220` | `5720893a12def13fb4f754d606c01de0446be914` |
| `backend/services/postgres_store.py` | `d03c4cb5e96ff81bb2c66fa750b4e68c687bec74` | `4a81f1093ed56cdf6870727892caed98e637535a` | `7e63653c1f04c3991a108eb68ea478cfbfcf1574` |
| `backend/tests/test_options_actual_fill_receipts.py` | `ABSENT` | `ABSENT` | `a7823a8ca29b6dd0bafe0dcdef5fa7747c818504` |
| `backend/tests/test_options_fill_replay_integrity.py` | `ABSENT` | `ABSENT` | `d02c52654a00a70d7c1c5d30a49449292f4c4f4c` |
| `backend/tests/test_options_ratchet_continuity.py` | `ABSENT` | `ABSENT` | `ed30d6a5e0c96712044d9c8c921fb7c8ee70fea5` |
| `backend/tests/test_options_sync_coverage.py` | `ABSENT` | `ABSENT` | `093b5eb7784b2434fe267fa99f93a5817f1cda33` |
| `frontend/src/components/OptionsDeskOwnedAudit.test.jsx` | `0482d7a417a7df4fcd8d92d394da89bc15dd3959` | `8daecae5d641a895e8d80cffb264f2de23a41403` | `dccbb2773114ec4992cc884682e4737e931a0c4a` |
| `frontend/src/components/OptionsDeskPage.jsx` | `5fa27b2eeb06c50386e420f36a87f4dc20c77c25` | `7243e89a2b98ac4ae4fc824e935c489ea614ad8d` | `6f5e9874e308307788aec17da6f24784c6fc7c8a` |

## Offline validation

- Selected B1 baseline tests deliberately copied from final C: 10 failures reproduced (seven unverified/invalid position book cases returned success, unknown sell returned success, complete sell replay reported a second close, partial replay lacked receipt count).
- Focused C suite: 72 tests pass, including failed/foreign/duplicate/malformed books, verified empty versus unknown, independent uncovered holding checks, actual fill price/quantity, unknown sell, partial replay, old closed lot, oversized or ambiguous sell, stale/cumulative buy, CAS under mocked PostgreSQL lock, shadow continuity without order authority. Actual database contention is not verified.
- Full C backend: 1,950 passed, 14 skipped, 153 deselected, 126 subtests passed; execution disabled with controlled normal-session clock only for ordinary dispatch tests.
- 518 frontend tests passed across 34 suites.
- 144 mock DOM mount scenarios, 24 workspaces, 90 tab interactions, 2,298 simulated GETs over 115 paths; zero unexpected mutations, crashes, missing routes/tabs or failed mounts.
- Optimized frontend production build compiled successfully; focused/full/backend/frontend/build exit codes zero; baseline exit 1 as expected.

## Risks and required preflight

- Current running VPS backend/frontend SHA, process configuration, paper route ownership and source account scope are not verified. Reported 2f1d798 checkpoint is not the verified runtime; this candidate uses exact main V4. Rebase/retest from actual runtime ancestry if different. Check the native desktop and real session separately. No deployment authorization.
- Keep #49 as companion candidate: the incumbent QC and Scheduler may interpret recent failed risk attempts as healthy. C changes producer result semantics. Confirm all downstream readers, job retries/alerts and any automation consuming sync/risk `ok`, null counts and incomplete receipts. Do not let missing receipt become a global freeze or an incorrect green indicator. Independent valid long position path must remain available; unsupported short positions are explicitly uncovered.
- Test real PostgreSQL transaction/multi-worker semantics only on isolated non-production fixtures, including competing writers, natural keys, row locks, timeout/retry and duplicate notification/learning receipts. Mock lock tests do not prove actual database locks, schema state or live data. Preserve existing lot evidence and never backfill absent historical fills from limits or default price. Check rollback compatibility of retained partial/deferred receipts before reverting a release; older logic may reprocess previously ambiguous data.
- Validate fresh broker position/order returned scope in authorized existing saved read-only evidence; exact account identity, retained order/fill IDs, partials and scope boundaries, actual broker receipts and unmatched cases. No active requests, new orders, restarts, or provider probes as part of live read-only audit. Paper route credentials/config untouched.
- Coordinate backend/frontend release, inspect all existing open option holdings, protection and outstanding reconciliation separately before any rollout decision. Native/monitored protection and unknown remain distinct. No automatic liquidation or new execution authority. No claim C fixes equity entries.
- Rehearse rollback to recorded verified running backend/frontend pair with retained data snapshot/restore plan. In disposable review discard or reverse four C patches in reverse order; avoid reverting A/B1 unless their rollback is independently intended. Any production action requires separate approval.

**Excluded:** #49 and #53–73, all other artifacts not in A/B1/C, native auth bridge, #50 execution authority (none), configuration/PM/equity/learning strategy changes outside reconciliation eligibility. The next package should cover the remaining frontend/QC evidence and passive-source changes using this exact C result where required. Do not combine all 73 silently.
