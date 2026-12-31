# CCTT J+129 — Restored startup and desktop GET transport integrity
Exact J128 review-only frontend repair, no backend/order/provider/settings/deployment changes. Router dependency upgrade is deliberately separate.

## Restored-session startup
Physical Chrome on fixed51 synthetic read-only fixture, exact J128: representative Command Center first useful content 1428.2 ms and settled 2055.1 ms. Navigation response starts 6.8 ms, ends 7.8 ms; DOM interactive 49.9 ms. The cosmetic overlay was visible 156.2–1356.9 ms (1200.7 ms); transient workspace body already mounted at 133.2 ms before the overlay. This demonstrates a source-imposed delay, not a measured live network bottleneck. Baseline full-page repeat is in progress and host variability/viewport mismatches are grounds to exclude mismatched runs.
Root source StartupGate: gate the restored workspace on the existing exact online status and configured session/auth interceptor; immediately mount after acceptance without cosmetic delay. Fresh operator login and preview retain their existing animation; unverified, malformed, deferred, offline and 403 outcomes do not become authorization. No new requests or new authority.
Mounted regressions: 8/17 baseline failures → 17/17 candidate passes; fake transport child's display GET 2→1 across original 1200ms deadline. Deferred/malformed offline premature child mount and fresh login/preview premature mount 1→0; one proper child mount following acceptance/animation. This is not a global API call-count claim. No live latency saving yet; exact candidate and same fixture/observer needed.
Source patch SHA256 dcfaf52129d1ec2f260e1f9c560be09c868f9c9839489a8bec3b3e933bd3091e.

## Desktop GET bridge
# Desktop native GET bridge correctness
Exact J127 original real Axios1.18.1 custom bridge with mocked Tauri invoke: baseline 4/5 failures, one same-scope valid pass. Candidate 10/10 focused. Logs J128-desktop-bridge-baseline.log and J128-desktop-bridge-candidate.log.
- A→B same path original one invoke, both received old-A, A not canceled; candidate two intended auth-generation reads, old A canceled, B receives new-B.
- Canceled A and same-scope retry original one invoke, cancellation not settled before native completion, B received old result; candidate A settles before native completion, new B invokes separately and receives new marker. Native command physically continues; no native abort claim.
- Same-scope two clients one native read, original custom HTTP503 accept policy contaminated ordinary client (both resolved503); candidate one raw read, A accepts503, B separately rejects503 with own config.
- Already joined valid consumer retains its own signal after another cancels; A→B→A observed generations cannot resurrect earlier transport or clear newer key, storage-only transition enforced, distinct request body/effective auth no unsafe coalescing. Mocked non-GET calls remain separate with exact original method/path/body; no routine new request routes or real action.
- Auth generation checked on GET entry/settlement; changes never observed by adapter between calls cannot be inferred. No claim of actual native backend auth verification: existing Rust command shape unchanged. No POST cancellation/per-caller changes beyond preserving original conversion path.
- No production/native/provider calls; all test data synthetic; no timing claim.

Source patch SHA256 db6d551f26cdc2b47d20ddb106dce898bbce47ce9e8a9a4bffbe35a208225289.

## Independent integration
4 changed frontend paths: StartupGate.jsx, FrontendTransportAudit.test.jsx, desktopAxiosBridge.js and desktopAxiosBridge.test.js. Exact consolidated patch SHA256 bba2611268f8e2a502fd3cc8b48eef2b41a6329d043828ef9115640f7f9b7c4f; Git blob a23d61590e78cde195577ace6e729965ebe35902. Cumulative583 paths ledger SHA256 6d76f0f753c75c55eacea8534889358839da026787e8b741ce7d8c5787ae02c6; filtered1019 source SHA256 817e142623aa52d6e8eeb3973c9887e3910ba76ea8653e05a01eedefa4f889d3. All530 backend source paths exactly identical to the prior verified 5855-test backend, not rerun unnecessarily.

Full independent frontend 1566/1566 across 79 suites and optimized CI build passed; exact post-run hashes match 1019 source paths and cumulative 583 changed blobs. Patch immutable commit b202efa775c0cbe9bb2eb59b3a604dedd80f3702. Comparison bundle exact J129 54 assets, 2,419,126 runtime bytes; same fixed51 synthetic responses SHA256 9f9e33b077730ee29db8808ea0473645d3a30cb9a368a728a71ff89a32147eac and additive observer SHA256 4cb4500d43cd229199519851e91a342d28a960f6c4a6826397d58caa31d6d76c. Physical comparison pending. No live timing, scan-to-fill or deployment claim.
