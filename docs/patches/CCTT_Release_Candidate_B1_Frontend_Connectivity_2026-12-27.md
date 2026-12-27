# CCTT release candidate B1 — frontend connectivity and source receipts

**Review status:** Isolated staged candidate, not a deployed release. Candidate A is the prerequisite: [portfolio reporting release A](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/54b6dbca4ee9da4529961a8456cd67ff370af786/docs/patches/CCTT_Release_Candidate_A_Portfolio_Reporting_2026-12-27.md). Exact base e1912bf355d35ea90cb60c1aa492509fa64229f4 plus A (#13/#26/#27/#29), then #36–47 in order. Immutable patch source 95cda85ad4f0625e1f3326af612a370282a86ecd. Canonical 73-artifact ledger remains unchanged.

This is **not a pure display-only release**: shared company source validation and SEC lookup recovery change provider acceptance/cache behavior, chart history has a request-scoped persistent cache, existing Options reporting producers gain metadata, and web routing changes. It does not modify broker order submission/exit decisions, PM thresholds, hard-stop evaluation, active provider probe configuration, or strategy scoring. Existing manual action requests are still guarded and receipt validation is stricter; test confirmation/error behavior without sending real orders. Incidental active GETs remain in production and in this subset.

## Included staged dependencies

The order below is the tested application order, not a claim that each preceding change is strictly indispensable in isolation.

| Artifact | Dependency / overlap | Scope |
|---|---|---|
| 36 | A #29 (Command Center), shared transport and route fixtures | same-origin web routing, guarded manual receipt validation; no native bridge |
| 37 | 36 | Intel WATCH and failed refresh receipt continuity |
| 38 | 36 (shell), A #29 (server) | server-backed Public calendar session status; not broker entry routing |
| 39 | 36 (shared display/Options) | ticker/chart identity and additive options-flow evidence; legacy numeric strategy outputs retained |
| 40 | 39 | Kronos date/time and observed versus forecast basis |
| 41 | 40, A #29 and 38 (server) | request-scoped chart cache and API; provider/cache reads and writes remain active |
| 42 | 39 | company source identity and shared provider validation; source behavior changes |
| 43 | 39–42 | selected ticker and exact context; no execution authority |
| 44 | 42 | SEC mapping recovery and ingestion CLI; shared provider behavior changes |
| 45 | 43 | saved forecast status and additive option positions receipt |
| 46 | 45, 36 (Options UI) | orders/risk-check receipt and existing producer metadata; hard-stop decision unchanged |
| 47 | 46 | selected exact OCC identity and spread-leg separation |

Explicit exclusions: #48 failed book reconciliation, #49 scheduler/QC, #50 shadow ratchet, #51 fill receipt, #52 fill CAS, #53–73 including #62 environment/probe lifecycle, passive route migration and later producers. All other canonical artifacts except A are excluded. Native desktop authorization bridge is a separate review patch, not applied here; do not suggest desktop security is fixed. No new artifact number.

## Reproduce in disposable review only

Reconstruct exact candidate A from its immutable ordered ledger. Ensure its 17 touched path blobs match that ledger before applying B1. Do not use a working production checkout or reapply A to an already patched base. With the immutable review commit present in the local object store:

```bash
set -euo pipefail
test "$(git rev-parse HEAD)" = e1912bf355d35ea90cb60c1aa492509fa64229f4
# A must already be applied and its 17 result blobs verified.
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
bab50e33839ee094838b51c4bb0fe4f493b6bfe34adcb6e9db1e7e7213d09873 9ba052f8d0f1a0c7e4e5bc7f2953e1a9d3beecd1 CCTT_Frontend_Connectivity_Review_after_exact_e1912bf.patch
c60bed6fd37b9af0c572311bc41e112962228e51a83a72296db6a461b460de97 f755e695006af3168a16a6a6116f162217b1fe05 CCTT_Frontend_Evidence_Receipt_Continuity.patch
ccb54bb22d32802dd569a14987955d4c238d0d4b8bee11520b4d220c22b6e1af 8ccb255958f3c1ca7ed197163c23045ccc5fd0ab CCTT_Frontend_Public_Session_Window_Receipt.patch
98a6d92c1c5c31863225b3fb584bf761052b4896df0c2011287862314062acd1 124124a8631b8df322911671f40b7fc6b5da9397 CCTT_Frontend_Chart_Company_Identity.patch
3d279c94dabb42b376d5bc60c9ade948d17fa59c225ade565df097160f9507c6 42a2b670bc9ba77f0f873d6f965a9b287e152daf CCTT_Kronos_Historical_Chart_Time_Basis.patch
f310af14f0ba23b896e8c1b73f7b8f6100e574962ee5a2c610c53dcaf55afe8c 92633c2d2a3a253d76966ac89a5354eda2418606 CCTT_Frontend_Chart_History_Receipt.patch
ddc69cc91879c799a15aadb9dba22ae556e037f2604837d5673d77117c891bae e2cb8c36eb4dc7550e3faf87e1eec06c6a9aed13 CCTT_Frontend_Company_Source_Receipt.patch
9b1c64869bfca98c84d9bee6c30f726d378d0200f6ded83471994784aedf513f 1ed5236c0b1b1912765c9e883b3aea4c0b079b06 CCTT_Frontend_Kronos_Context_Receipt.patch
8e357a1a7c26a1c8ef9d0e2e6f06131613ff329bc0c616362c3594d49e8538ab b234f1f6aa0c7c7e72368fdfca071bbc9101a179 CCTT_Frontend_SEC_Ticker_Map_Recovery.patch
acd6f004a037f6268b5f10a7d9fe2362c5f3c3701401b1c8be0ff4b7a9b8e4ac 625e789e9dcb656594b40177e633c20984ba1802 CCTT_Frontend_Kronos_Status_Receipt.patch
097871d3e7c86d489ebf58037b623029b935ff71adefc8eaec7d01de31fb4fcf b401da37ee815e7585b41d34fe8b879366742d70 CCTT_Frontend_Options_Desk_Receipt.patch
a8886a896060cc78ecd5cf1e099848d2db3819071ad915d1ef00c76c965a6d30 715a02fd26d1da3a551a4753dc60af5655e56c2b CCTT_Frontend_Options_Contract_Identity.patch
PATCHES
git diff --check
git status --short
```

Every B1 patch SHA-256 and remote Git blob matches the canonical source. Reconstructed A from pristine preserved e1912bf archive; all A result blobs match. B1 changes 54 paths, 41 existing and 13 absent at exact main; all 54 checked via immutable GitHub path lookup. Only two A overlaps (server and Command Center). Independent patch-with-zero-fuzz replay from verified A matched all 54 resulting bytes.

| Path | Exact main Git blob | Candidate A Git blob | B1 Git blob |
|---|---|---|---|
| `backend/data_ingest_cli.py` | `037bf93c47b0b6f8473e53fb250aee5260aa29d8` | `037bf93c47b0b6f8473e53fb250aee5260aa29d8` | `fb3bce89d7f90ad4c117dcdc95e3a6ca48ef6f2b` |
| `backend/server.py` | `c3e272f9a4eee81aa8d33a992c7b4626ee4fc4af` | `ee534701fd8153eb5d3ebc7ddd68864c5c53d0b4` | `69d7a20278eca5998fb22ff6f98fe8f2aace24ee` |
| `backend/services/free_data.py` | `cf0c0d2f4beb4408c49f84569f9b12dba845ac8d` | `cf0c0d2f4beb4408c49f84569f9b12dba845ac8d` | `3cafaf0041d8c9f924b5c0a2519e2a3515fdd3a3` |
| `backend/services/kronos.py` | `64f4e5b986ba10e20f86c23be5f80f30e7ff287a` | `64f4e5b986ba10e20f86c23be5f80f30e7ff287a` | `5c84ef2e719e45bdaa34b053bf5f6484a44aefef` |
| `backend/services/options_desk.py` | `e83572dd7b86fc8f7958a83e6100cc6636d4dac2` | `e83572dd7b86fc8f7958a83e6100cc6636d4dac2` | `0872a22f70a6dfd68bca1aaa343f168d5eebf220` |
| `backend/services/options_engine.py` | `3e2f36706aee90fd35d512fe20e4f25bf6b74d37` | `3e2f36706aee90fd35d512fe20e4f25bf6b74d37` | `590aeb9b810fe401d08200ced74f2c1c3a7b3188` |
| `backend/services/postgres_store.py` | `d03c4cb5e96ff81bb2c66fa750b4e68c687bec74` | `d03c4cb5e96ff81bb2c66fa750b4e68c687bec74` | `4a81f1093ed56cdf6870727892caed98e637535a` |
| `backend/services/pricer.py` | `a0b689bde8d120bf71a31422681131cd979deea0` | `a0b689bde8d120bf71a31422681131cd979deea0` | `81dc15152446c70ed1f687b203143edc26d2228b` |
| `backend/tests/test_frontend_history_receipt.py` | `ABSENT` | `ABSENT` | `a5459ccb6183a1f45672801c60391f3c0410e2f4` |
| `backend/tests/test_frontend_kronos_status_receipt.py` | `ABSENT` | `ABSENT` | `4bb115d2d505ded545d3f6e9bc739be6714db706` |
| `backend/tests/test_frontend_options_desk_receipt.py` | `ABSENT` | `ABSENT` | `ae46bb80059a85c3b0b0f52a7287b538d7943759` |
| `backend/tests/test_frontend_provider_identity.py` | `ABSENT` | `ABSENT` | `ab7a857fc8107a3853701abdd732f27f9ad6de6c` |
| `backend/tests/test_frontend_sec_map_receipt.py` | `ABSENT` | `ABSENT` | `25d4362752bf9977a661cf267caddd79359bb6d4` |
| `backend/tests/test_frontend_session_receipt.py` | `ABSENT` | `ABSENT` | `d9d21a799a50e36c7d9b1098c2b9e35bb291551e` |
| `backend/tests/test_option_flow_display_evidence.py` | `ABSENT` | `ABSENT` | `7484afd7d092e48fc05b70c4978e00f44f2c6858` |
| `frontend/scripts/fixture-ui-audit.cjs` | `6e6c5e159f76dd39d6fe326c5574d0962b9d28d5` | `6e6c5e159f76dd39d6fe326c5574d0962b9d28d5` | `5bff1fb4cb82afd4a4ea4029c53d2b091aa4b0b0` |
| `frontend/src/components/ChartIdentity.test.jsx` | `ABSENT` | `ABSENT` | `70ccab9062a094a2c41a737e9bde9a7b69348957` |
| `frontend/src/components/CommandCenterPage.jsx` | `9fdf8d213f5a10070a21dd46bd40a264836ec459` | `9110515b7a64b5f435e93991a6dce052c71b8215` | `c8c232b11322c11389129c9aaac329dc92c3be1b` |
| `frontend/src/components/CrtShell.jsx` | `1efbdd94d55c71b5d1f6189a8ceea34bf958da52` | `1efbdd94d55c71b5d1f6189a8ceea34bf958da52` | `dd1bdd0a34447f83667edb7929b90f19c2e72023` |
| `frontend/src/components/Dashboard.jsx` | `10dc9306613b7b086b3a27e8867daac7e869ada2` | `10dc9306613b7b086b3a27e8867daac7e869ada2` | `52060015fb87f61ec601a63289d06c7cdd8d6618` |
| `frontend/src/components/DisplayReadStatus.jsx` | `cb5320928c5efadde101ba7be2af757d2339885b` | `cb5320928c5efadde101ba7be2af757d2339885b` | `3771cf214de5f03551f7afa362b948eba6963153` |
| `frontend/src/components/FrontendConnectivityAudit.test.jsx` | `ABSENT` | `ABSENT` | `3e85c18205ae956d8dcd6522d3332ea522c39417` |
| `frontend/src/components/FrontendEvidenceReceipts.test.jsx` | `ABSENT` | `ABSENT` | `c6cce329dddfd925c22aea9e9bd69533152ab3e9` |
| `frontend/src/components/FrontendTransportAudit.test.jsx` | `ABSENT` | `ABSENT` | `74d0df7c7ae7934ced31787663a88b477cbee4b8` |
| `frontend/src/components/IntelPage.jsx` | `088518f592f4e16a78285d2966c384770cfaa17f` | `088518f592f4e16a78285d2966c384770cfaa17f` | `0235f84132e2c0f68ca73cd94c2d0203cb70ef42` |
| `frontend/src/components/IntelTabDisplayAudit.test.jsx` | `d23f98f217b4ddfedad2a5a48fea3d088769176d` | `d23f98f217b4ddfedad2a5a48fea3d088769176d` | `4c1186446ea857142f440e8d75ab47bb3c0ba1a1` |
| `frontend/src/components/KronosPage.jsx` | `e60cc23444fc55b2c47bf234010a5ac1120b5f32` | `e60cc23444fc55b2c47bf234010a5ac1120b5f32` | `b804f5e7dd3f09b516ac1dc578fa4323276dc96b` |
| `frontend/src/components/LearningPage.jsx` | `dea840d95646f68644928c9dafc0afa1833b3080` | `dea840d95646f68644928c9dafc0afa1833b3080` | `b2001e2c3105453c260637184cb4ef559f035a2a` |
| `frontend/src/components/LotteryPage.jsx` | `744f29ae08b5ce3175ca41e11a0cdb809825c81e` | `744f29ae08b5ce3175ca41e11a0cdb809825c81e` | `3cfcc9dc8909d0f7867de29212eb11fd3418053e` |
| `frontend/src/components/OptionsDeskOwnedAudit.test.jsx` | `0482d7a417a7df4fcd8d92d394da89bc15dd3959` | `0482d7a417a7df4fcd8d92d394da89bc15dd3959` | `8daecae5d641a895e8d80cffb264f2de23a41403` |
| `frontend/src/components/OptionsDeskPage.jsx` | `5fa27b2eeb06c50386e420f36a87f4dc20c77c25` | `5fa27b2eeb06c50386e420f36a87f4dc20c77c25` | `7243e89a2b98ac4ae4fc824e935c489ea614ad8d` |
| `frontend/src/components/PageAuditOct12.test.jsx` | `e577802e879ccc5ea04781ff01ee2991630c8a14` | `e577802e879ccc5ea04781ff01ee2991630c8a14` | `db36dbad51a19c6012b2df5fe9f4624974b638ba` |
| `frontend/src/components/PerformanceDisplay.test.jsx` | `549d2ee007326890f0da4faed981ad22fdc954b3` | `549d2ee007326890f0da4faed981ad22fdc954b3` | `28b85fec5f6d7ba82be9c985f1e13726cc8756b1` |
| `frontend/src/components/PerformancePage.jsx` | `0f11160878871fe25978e0a16c5577d1ac1a6818` | `0f11160878871fe25978e0a16c5577d1ac1a6818` | `58e85a15a82566dd2873e081d754f0833ab48e92` |
| `frontend/src/components/PharmaPage.jsx` | `b2422581455fb50dbd1d459699cc36cd16103d1c` | `b2422581455fb50dbd1d459699cc36cd16103d1c` | `1ca2f994419bccecf3050003fc9d60efcd8e86de` |
| `frontend/src/components/PortfolioManagerPage.jsx` | `de5bc95bfbdd57ee9f2287bc722778857b25a5e8` | `de5bc95bfbdd57ee9f2287bc722778857b25a5e8` | `9f701bba7627b26100a68ce190c88c4e10fbec56` |
| `frontend/src/components/QualityPage.jsx` | `a1c1b5eca721545609e8493d42fb8d6bdd1a2bee` | `a1c1b5eca721545609e8493d42fb8d6bdd1a2bee` | `05d50885f47cde51ac574e6807934574c965dd6a` |
| `frontend/src/components/ResearchTabsDisplayAudit.test.jsx` | `edf0347d261eb003b7c1dc1f3dac07dc4b0afdd7` | `edf0347d261eb003b7c1dc1f3dac07dc4b0afdd7` | `76c9ebf088e73d364ceb2a233ee2033b705ac3e6` |
| `frontend/src/components/ScannerDisplay.test.jsx` | `0d726adb1c0ccf3efbff68b295a2a34a53ff268e` | `0d726adb1c0ccf3efbff68b295a2a34a53ff268e` | `dc6dd358ad6afa8165cb8949413cfa842e63fcba` |
| `frontend/src/components/SettingsPage.jsx` | `75f0e20f77ea60bf2e021afd7ee97a2ffb59603d` | `75f0e20f77ea60bf2e021afd7ee97a2ffb59603d` | `715e3d374ae03f87807745d5c3256d0ffd698789` |
| `frontend/src/components/ShellAuditOct12.test.jsx` | `4cb1bddaacf02d38536db70a5eba582ac9f1904c` | `4cb1bddaacf02d38536db70a5eba582ac9f1904c` | `b5ce8d9285b3e448d2bf87f29eccf9de03d24d52` |
| `frontend/src/components/StartupGate.jsx` | `03b444200c45c54c36ff57ebaef4ada5f514fd22` | `03b444200c45c54c36ff57ebaef4ada5f514fd22` | `41590ee00316ccbca56b34a89fb67112a704b5e2` |
| `frontend/src/components/TickerDisplay.test.jsx` | `8e46d6ed8bb15562a19962e635b056e55c4ee3bd` | `8e46d6ed8bb15562a19962e635b056e55c4ee3bd` | `0a253ab60e8b04051a0fb16a58ac5743a29599f8` |
| `frontend/src/components/TickerPage.jsx` | `53ccb08df704ac1f1750a6184015a76103065c05` | `53ccb08df704ac1f1750a6184015a76103065c05` | `8e6a5973b36814df374f75c2ad2f4ec09e6a0e8f` |
| `frontend/src/components/TradeFloorPage.jsx` | `c1319dfa5b4825d9403faeba5cbe46fa72e4e70a` | `c1319dfa5b4825d9403faeba5cbe46fa72e4e70a` | `0dbe1bbcb152b96e6b2c77ce7d2b4a071aeed70f` |
| `frontend/src/components/TradingLegacyLotteryDisplay.test.jsx` | `e05855de6f2647c6acd14e36e8081473a0cda3be` | `e05855de6f2647c6acd14e36e8081473a0cda3be` | `5e51c83fde9f67391dfae4b414193bdd83dc360b` |
| `frontend/src/components/TradingViewMiniChart.jsx` | `65364a1da92786bbcfd39ed5262addd057e153e7` | `65364a1da92786bbcfd39ed5262addd057e153e7` | `35a138468089888608e659a639df43407fe77ea8` |
| `frontend/src/components/TruthReviewPage.jsx` | `a044fcc8a481709e9b23b5db35c5e841c8715889` | `a044fcc8a481709e9b23b5db35c5e841c8715889` | `34e118f0c51eb56be6d874a57c229d47806900d2` |
| `frontend/src/components/guardedPost.js` | `d72172e36b9d847351ecc539a61fb73f23ed342b` | `d72172e36b9d847351ecc539a61fb73f23ed342b` | `b846df636e5852612e684c2432ebc74a7be1becd` |
| `frontend/src/config.js` | `67ccd174977b829ef2052083cab256c72f7ec888` | `67ccd174977b829ef2052083cab256c72f7ec888` | `256974bca37b5f8fcfc1a5140aeb8ccb4ce8c697` |
| `frontend/src/hooks/useDisplayResource.js` | `379a3b3f816c403b77f9e5e48b8ba03e72c94e68` | `379a3b3f816c403b77f9e5e48b8ba03e72c94e68` | `5e326a7734f56787240980d31225eebd1f4bf69a` |
| `frontend/src/hooks/useDisplayResource.test.js` | `17c21ec37a6fe4eb9f32ccb07c5c43835753053f` | `17c21ec37a6fe4eb9f32ccb07c5c43835753053f` | `288c2816eaadc7bdaee125b2a851564451ca1634` |
| `frontend/src/testFixtures/terminalApiRoutes.json` | `ABSENT` | `ABSENT` | `0aca70992737e8c1fdc6bec66e8176c3f4d2d5ea` |
| `frontend/src/testFixtures/terminalAuditFixtures.json` | `ABSENT` | `ABSENT` | `27ea2d7252ffaaf733c97e05efeca1c6cad877ec` |

## Offline results

- 1,878 backend tests passed, 14 skipped, 153 deselected, 126 subtests passed. Execution disabled; controlled normal-session clock for ordinary dispatch mock tests only.
- 511 frontend tests passed across 34 suites.
- 144 mock DOM mount scenarios across all 24 workspaces, desktop/mobile dimensions, 90 tab interactions, 2,298 simulated GETs across 115 distinct paths; zero unexpected mutations, exceptions, missing routes/tabs or failed mounts.
- Optimized production frontend build compiled successfully; all three test/build exit codes zero.

No actual broker/market data HTTP, real trades, or native desktop build involved in these tests. Mock route existence and receipt fixtures do not establish the deployed API's actual content, freshness, layout or permission checks. The broader 73-artifact stack's 2,760 backend / 603 frontend results remain separate.

## Required release preflight

1. Verify running backend/front-end artifact identity and configuration through authorized read-only operator session. Reported 2f1d798 checkpoint is not independently verified, and this base already contains main Daily P&L V4. A prerequisite must be included exactly once; if runtime differs, rebase and retest against actual ancestry. No main/VPS changes authorized here.
2. Confirm same-origin nginx /api proxy and HTTPS/auth binding in a nonproduction browser preview or permitted readonly live session. Check explicit desktop/dev backend override and default desktop host separately; native Rust bridge is uncompiled/unverified. Never bypass TLS or authentication. Don't navigate live tabs whose GETs fan out, write, probe or change process state.
3. Coordinate backend+frontend artifacts. Verify status/calendar receipt, chart scope and cache collection/key/retention (including storage pressure and cache clear scope), actual provider response identity and SEC mapping, fallback/missing evidence, and all consumers of option positions/orders/risk-check and retained forecast status fields. Older API clients must tolerate missing/null receipts; assert shared data-provider consumers don't depend on rejected invalid data; review the ingestion CLI change separately if that job runs on VPS.
4. In isolated nonproduction fixtures verify confirm/cancel/error responses for manual commands, no accidental duplicate submission, no changed exit/PM behavior. Do not use production POST or side-effectful GET for verification. Full live audit remains pending offline Zenbook.
5. Record coordinated rollback target for backend/front-end pair and retained-data backup according to current release procedure. New chart cache is additive and should not be assumed migration-free at the actual store; do not clear it or re-run active producers without separate approval. In disposable review simply discard or reverse B1 patches in reverse order; do not reverse A unless rolling back its coordinated package. No restart or deployment.

Next stage must isolate #48/#51/#52 actual reconciliation behavior and #62 probe lifecycle from later source/producer/display changes or document the exact dependency requiring combined rollout. No broad 73-artifact merge.
