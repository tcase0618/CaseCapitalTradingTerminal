# CCTT release candidate A — portfolio reporting and protection visibility

**Status:** Independently replayed review candidate, not merged or deployed. No buy/sell authorization, rules, sizing, order routing, stop placement, scheduling cadence, or live configuration changed. This is reporting and evidence capture, not an exit-protection/trading fix. The saved snapshot producer gains additive reporting metadata only. 

- Exact base: `e1912bf355d35ea90cb60c1aa492509fa64229f4` (Daily P&L V4 already included).
- Immutable patch source: `95cda85ad4f0625e1f3326af612a370282a86ecd`.
- Canonical 73-artifact manifest: [immutable manifest](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/dc0fb3ad3cc191cb4cd0d921703bfcb5ed38e6f4/docs/patches/CCTT_Exact_e1912bf_Combined_Review_2026-12-24_v2.md). Its ledger is unchanged.
- Reported prior deployment checkpoint `2f1d7981c367a119184c48b1330cdd2105232189` is NOT verified current VPS identity. Do not apply this candidate to it directly.
- Four included artifacts in this order: #13 account receipt identity, #26 saved protection account evidence, #27 received membership evidence, #29 broker-specific Command Center risk/position binding.
- All other 69 artifacts excluded, notably #25 analytics, #28 entry enforcement, exit behavior, PM/scoring, broker session routing, all Options sync/process changes, configuration lifecycle, native bridge, and frontend-wide connectivity changes. No overlapping consolidated patch should be reapplied.

## What it changes

Account response identity is distinct from a URL-scoped request. Received positions and orders are checked against the raw response and malformed/duplicate/missing evidence remains unknown. Daily P&L boundaries cannot certify mismatched accounts; historical rows without receipt evidence remain provisional. Native versus monitored protection is shown separately, not inferred from a saved order ID. Public holdings cannot borrow another broker's same-ticker risk. The Quality display suppresses totals for unverified received membership without changing its QC status calculation. No additional provider calls. The adapter's incumbent order-facing normalized book, scheduling, and order actions are not changed.

## Reproduce in a clean, non-production checkout only

```bash
set -euo pipefail
BASE=e1912bf355d35ea90cb60c1aa492509fa64229f4
REVIEW=95cda85ad4f0625e1f3326af612a370282a86ecd
test "$(git rev-parse HEAD)" = "$BASE"
test -z "$(git status --porcelain)"
P=$(mktemp -d)
trap 'rm -rf "$P"' EXIT
while read -r sha blob name; do
  git show "$REVIEW:docs/patches/$name" > "$P/$name"
  test "$(git hash-object "$P/$name")" = "$blob"
  printf '%s  %s\n' "$sha" "$P/$name" | sha256sum -c -
  git apply --check "$P/$name"
  git apply "$P/$name"
done <<'PATCHES'
d4246e47386b9810f9b7efb72506ff2a29915f075b527d3d1e78592b4d73ec68 0761345c54ca78a557357fb4dbdd34ac418f5912 CCTT_Daily_PnL_Account_Identity_exact_e1912bf_review.patch
b81fdc1515e6df9c43f90a76c5f55973d085901c469db51f0b9c011d5c423c3f cbe49fd1eb3d54cec2bf4aae58f78ef814192d72 CCTT_Saved_Protection_Account_Evidence_after_exact_e1912bf.patch
0deadbe398fd25db3bf6e9253dca643343e68ce6a6157ed4a586077adc490873 49c8f88933f9d5af5a894c6141b482c417c8fc7b CCTT_Public_Portfolio_Membership_after_exact_e1912bf.patch
1db61e33a1615e866629e4bf53f1f690ee9f67e303c1eb9a726de0b8bbc8f852 f13603540c3f7d6aafe796f199835323f0e7bf72 CCTT_CommandCenter_Public_Risk_Identity_after_exact_e1912bf.patch
PATCHES
git diff --check
git status --short
```

Verify the resulting 17 file blobs against this table. For the 13 pre-existing files the preserved archive's starting blob matched the actual immutable GitHub base; four new files returned GitHub 404 at the base. The four patch blobs also matched the immutable remote source. A separate clean replay using patch with fuzz=0 yielded identical bytes for all 17 paths. No unrelated paths were patched.

| Path | Base Git blob | Candidate Git blob |
|---|---|---|
| `backend/server.py` | `c3e272f9a4eee81aa8d33a992c7b4626ee4fc4af` | `ee534701fd8153eb5d3ebc7ddd68864c5c53d0b4` |
| `backend/services/daily_pnl.py` | `0825de65173a09d5ca03d62106c9bf7ad76dc94e` | `badfa32ec783d3561d44a4de86491914a4eb24c6` |
| `backend/services/data_quality.py` | `ef3eeff6ccc0c64303a9570e270c3cc1fd4940f9` | `1feb13e37bef65a3cedf33b2b7e1b6daac9aeef4` |
| `backend/services/public_execution.py` | `f5c478ed6e8d50eecf57b97b83e723ab844da6bb` | `01df99812f4dbd3f7abd0f2f748739db570d3e91` |
| `backend/services/public_membership.py` | `ABSENT` | `c7c74b4654e309d978784502e62af15bea8bfb55` |
| `backend/services/saved_protection.py` | `f3d472ad54af9217a6ca44d4cdd473ebbbf12a53` | `2731c2d26b562af12e7bb19ce90351331e3278fa` |
| `backend/services/scheduler.py` | `b29ed2e253785b4aa5d90ba2634e4a9ab8ae34fc` | `f77607421e75985fb2a3dc1de3417f97fb53681c` |
| `backend/tests/test_daily_pnl.py` | `b3c33a21dbe6d9ceef9b80665726122b0ada672c` | `c0493e392a40bfd93c41b90faa9433eec2d40044` |
| `backend/tests/test_public_account_receipt_scope.py` | `ABSENT` | `43f5f758a087a593aea22beb70d85723bb1c0169` |
| `backend/tests/test_public_membership_evidence.py` | `ABSENT` | `1891718cb1c752eb825a097add75658f44829e54` |
| `backend/tests/test_saved_protection.py` | `f28f9e993d60dc1b25accbcfc6b71a22be0dc48d` | `4ecbc7d2a7e77a5cf540708aa0d64a5a02865476` |
| `backend/tests/test_saved_protection_account_evidence.py` | `ABSENT` | `6f9769a2a0efa9588fd8f597c806f12d70e4e2f9` |
| `frontend/src/components/CommandCenterLayout.test.jsx` | `f3225166b2d766997e1bbcf42282b022a3060ba9` | `f6dd4f9f5e69d0c43dd5cee49319a1d627d3f74c` |
| `frontend/src/components/CommandCenterPage.jsx` | `9fdf8d213f5a10070a21dd46bd40a264836ec459` | `9110515b7a64b5f435e93991a6dce052c71b8215` |
| `frontend/src/components/PublicProtection.jsx` | `bffe1386a7d6460286de06a7cb3678b65f88e367` | `83afefb0ddc9bb6204b38554943a49dbe2587763` |
| `frontend/src/components/PublicProtection.test.jsx` | `c5c02f2ae75e93afddd9f2000370330adc136666` | `1c0a7a3591d8e09a626f126ecfda9f970c451403` |
| `frontend/src/components/Workbench.test.jsx` | `d8c562d62c08714361b2950b99eb42306b2d66bd` | `3aeaaac8d489fa0ff4e1bf3b51436fa728a8fa23` |

## Offline verification

- 1,785 backend passed; 14 skipped, 153 deselected, 126 subtests passed. Execution disabled, controlled normal-session clock used only for ordinary dispatch fixtures.
- 267 frontend passed across 30 suites.
- Optimized frontend production build compiled successfully; all three test/build process exit codes were zero.
- Full 24-workspace/144-mount fixture test belongs to the broader 73-artifact stack, not this isolated candidate. Native desktop Rust build, actual broker shape and served UI still unverified.

## Required preflight before a deployment decision

1. Identify actual running VPS commit/image, configuration provenance and active frontend build via authorized read-only operator verification. Compare to exact base; if different, build and retest a candidate from that exact runtime ancestry. Do not infer runtime from a branch name.
2. Review API consumers of `/api/public/accounting/daily-pnl`, saved position monitor, shared saved protection, and QC totals; ensure older clients tolerate null/provisional fields and backend and frontend are deployed as a coordinated pair. Preserve existing API consumers and operational thresholds; do not enable further artifacts incidentally.
3. In a non-production fixture or authorized read-only existing retained data, confirm exact same-account receipt, received list completeness, native vs monitored fractional protection, stale and conflicting responses, and broker-specific rows. A request-scoped account is not a verified returned account. Legacy snapshots may remain provisional until the normal scheduled writer records newer evidence. No fabricated historical upgrade.
4. No production navigation to unclassified or effectful endpoints. Current signed-in Zenbook is unavailable; real data/visual verification pending. Use default-deny read-only interception when available.
5. Check real configuration and deployment ownership, prepare coordinated rollback to the verified current backend/frontend artifact pair and back up required retained data per existing operator procedure. Additive fields require no migration in this candidate; confirm consumers before rollback. In disposable review, simply discard checkout or reverse the four verified patches in reverse order. No emergency order handling, global freeze, restart, or deployment authorized by this document.

**Decision:** candidate A is a narrow reviewable reporting release, not a live release clearance or evidence that the portfolio is protected. Keep the 73-artifact research/engineering ledger intact. Candidate B should isolate frontend/connectivity in dependency-aware groups before testing coordinated release requirements.
