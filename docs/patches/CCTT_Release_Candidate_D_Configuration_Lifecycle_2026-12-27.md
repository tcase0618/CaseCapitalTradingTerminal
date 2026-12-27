# CCTT release candidate D — runtime probe configuration lifecycle

**Status: independently staged operational behavior repair; not deployed.** Requires [B2](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/bf8a7603ccd472b670bcbfc525ef39d599ec8413/docs/patches/CCTT_Release_Candidate_B2_Passive_Frontend_QC_2026-12-27.md), itself exact main `e1912bf355d35ea90cb60c1aa492509fa64229f4` + A + B1 + C. Only #62 is added. Immutable patch source `95cda85ad4f0625e1f3326af612a370282a86ecd`. Canonical 73-artifact ledger unchanged. #63–73 and all other artifacts outside prerequisite chain excluded.

## Confirmed defect and scope

The active integration-status service called `load_dotenv(..., override=True)` on every provider probe. This could alter the process's safety, credential and runtime routing settings during a QC probe or remediation. Modules with import-time constants could then disagree with dynamic environment readers. B2 made dashboard status passive but left this active reload present.

The exact B2 synthetic test, with every external probe mocked and a fake dotenv loader (no actual file read), demonstrated that a probe could flip the fixture global execution kill from true to false, set the simulated options enable flag while its module constant remained false, and enable the simulated monitored-exit override. These are controlled fixture conditions, **not** evidence of a live incident or existing account setting.

D removes the runtime dotenv reload from the integration service, retaining active integration probes, QC persistence, truth aggregation, explicit refresh and remediation paths. Startup and standalone CLI environment loading remain unchanged. The explicit backend refresh returns a configuration receipt identifying the running process, no reload, and approved deployment/restart for changes. Settings and Command Center describe the distinction; old responses without that receipt remain unverified. This is an actual configuration lifecycle change. No new execution authority, stop thresholds, strategy score, broker route, provider credential, persisted setting or scheduler cadence change. No new reload interface. Active diagnostics still probe providers, and are not read-only. An approved deployment/restart is not authorized by this document.

## Exact replay in disposable review only

Reconstruct B2 and earlier A/B1/C exactly from their immutable ledgers. Verify all 99 unique prior changed paths with precedence B2 > C > B1 > A, then apply only this patch:

```bash
set -euo pipefail
test "$(git rev-parse HEAD)" = e1912bf355d35ea90cb60c1aa492509fa64229f4
# All prerequisites already applied and 99 prior result blobs verified.
REVIEW=95cda85ad4f0625e1f3326af612a370282a86ecd
P=$(mktemp -d)
trap 'rm -rf "$P"' EXIT
git show "$REVIEW:docs/patches/CCTT_Probe_Configuration_Lifecycle_Review.patch" > "$P/62.patch"
test "$(git hash-object "$P/62.patch")" = '91c744291e74c9c40a6fdb988ce59af72eb4e94b'
printf '%s  %s\n' '7bf2f5379660e1af9bbaab947311188adde2f752e8cce61806afa2577af45c67' "$P/62.patch" | sha256sum -c -
git apply --check "$P/62.patch"
git apply "$P/62.patch"
git diff --check
git status --short
```

Exact immutable remote patch blob and local SHA-256 match. Verified all 99 prior result paths in two independent B2 copies. D changes nine paths: eight touched by existing prerequisites, one new test file; six existed at exact main, three absent. All nine immutable main path checks match. Independent zero-fuzz replay produced byte-identical results on all nine paths.

| Path | Exact main blob | B2 blob | D blob |
|---|---|---|---|
| `backend/server.py` | `c3e272f9a4eee81aa8d33a992c7b4626ee4fc4af` | `afdc598dd5e51b5c38046602f9d5f6924a5af404` | `273f55ef412b30ec657240204d19b2119d530a62` |
| `backend/services/integration_status.py` | `9093b302089f654e9ac38208b24492940edc5cef` | `44281c2af7a3abe42fa42aaf95b2e14c3045c6bd` | `5bdeaacabbb5ba141c2d1f5bb6b77756f0f100ea` |
| `backend/tests/test_integration_passive_display.py` | `ABSENT` | `340de881a61a04d457b49c350d63fa9495ce26f7` | `c536602d03b418a9ab6b13613c7bda022ce42e86` |
| `backend/tests/test_probe_configuration_lifecycle.py` | `ABSENT` | `ABSENT` | `055e4f15c7accb0246f30cbda01645af7c9686a7` |
| `frontend/src/components/CommandCenterPage.jsx` | `9fdf8d213f5a10070a21dd46bd40a264836ec459` | `d10071eb89ff16132475b4f887c0276d0612b10a` | `995132a36dbc82ad51e41aad5dc3199161dcf94f` |
| `frontend/src/components/IntegrationReceipt.jsx` | `ABSENT` | `5af6955a41882dc65329edc6db59c86a7da3a73b` | `efcca0a5d5f71952e4885d2ab40ba389b87a1173` |
| `frontend/src/components/SettingsDisplay.test.jsx` | `66135442043a3e1ec2fb8119c1ee1eeabc9cc08e` | `b2c01d146c8bf8cd29c07050396f5b9e972d860a` | `0a3cdb604a2aa44fac7183fe5a70e0a24a4e0c7f` |
| `frontend/src/components/SettingsPage.jsx` | `75f0e20f77ea60bf2e021afd7ee97a2ffb59603d` | `15aa854cbf54f3a37c626a5f88d6267fb3ff327a` | `97eb812dabe5fe5345e8e9f380c236f9ab7d5ef7` |
| `frontend/src/components/guardedPost.js` | `d72172e36b9d847351ecc539a61fb73f23ed342b` | `b846df636e5852612e684c2432ebc74a7be1becd` | `56ff2143bc05f48a7d27cb4130e4b02e9515aad2` |

## Offline verification

- Seven targeted B2 baseline regressions failed as expected (active integration, forced and ordinary QC probes, two remediation paths, explicit backend refresh, truth aggregation).
- Separate baseline synthetic mutation test passed, directly verifying the mocked global kill flip, differing module/runtime option flags and monitored-exit override. Only fixture variables were changed inside the test and reset by monkeypatch; no actual credentials, real dotenv, orders or external calls.
- D focused suite: 17 tests pass (seven lifecycle and ten passive integration receipt cases); existing probes still invoked under mocks, retained QC/truth receipts persist, simulated configuration remains unchanged.
- 2,070 backend passed, 14 skipped, 153 deselected, 126 subtests passed; execution disabled, controlled ordinary-session clock only for dispatch mocks.
- 577 frontend tests passed across 34 suites.
- 144 simulated DOM mounts across 24 workspaces, 90 tab interactions, 2,298 fixture GETs across 115 paths; zero unexpected mutations, exceptions, missing routes/tabs or failed mounts.
- Optimized frontend build compiled; focused/full/backend/frontend/build and baseline mutation exit codes zero, baseline regression exit 1 as expected.

## Operational preflight and rollback requirements

1. Identify actual running backend/frontend artifact and process configuration provenance via authorized read-only operator verification. Reported checkpoint 2f1d798 is not verified current runtime; D is based on main V4 plus staged prerequisites. Rebase/retest against verified runtime ancestry before considering a release. Never assume branch is runtime.
2. Establish which configuration sources are authoritative at startup (service environment, approved dotenv, container or supervisor). Check running process flags against operator-approved state without exposing secrets. Do not assume removing runtime reload corrects settings already mutated by an old process; no silent reload, restart or edit. Confirm process flag consistency and code's import-time/dynamic readers in isolated nonproduction tests.
3. Confirm every consumer of explicit `/api/admin/backend_refresh` tolerates the new receipt; pair UI/backend. Verify existing diagnostics and periodic provider checks still return expected mocked results, scheduled/explicit producer ownership is intact and UI does not certify stale or unknown receipt. Configuration-only and missing provider states must remain distinct. Test actual deployment configuration and readiness only through operator-approved procedure.
4. Read-only live verification must never invoke active integration refresh, remediation, gate checks, provider probes or other effectful requests; running code is unchanged. Native desktop build and actual live session unavailable. Any live verification must use safe read-only interception and verified source.
5. Prepare rollback to verified current artifact pair with retained data/config preservation; rolling back D reintroduces runtime override risk, so it should not be treated as innocuous. In disposable review reverse this verified patch only or discard checkout. No VPS push, deployment, settings changes or trading actions.

**Decision:** Candidate D isolates the configuration safety repair; subsequent #63–73 need a separate dependency-aware B3 ledger. It does not establish live safety, performance, or present broker connection. 
