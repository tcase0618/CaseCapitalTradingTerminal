# J140 — PM Sandbox request scope integrity (REVIEW ONLY)

Exact code-level full regression and optimized build passed. Physical desktop/mobile verification pending. Not an ordered release, main merge, deployment, risk-policy or order change. Apply only after exact J139 review candidate.

## Defect and repair

Equity sandbox inputs could be changed while old results or late failures still displayed under the new settings. Absent summary data appeared as measured zero; backend accumulator zero with no matured outcomes was mislabeled average return. Bind displayed result and attempt status to actual normalized GET parameters and current session, guard generation, preserve same-scope last returned data only with explicit refreshing/failure labels. Input edits do not trigger automatic replays; initial eligible run once per session and explicit existing RUN retain cadence. New scope unknown until run. Exact finite counts/percentages/returns/monetary results, actual zero retained, no matured avg/win unknown. Historical saved-scan replay may include retained PM decisions and is not a guarantee every historical decision was recalculated. No backend strategy or order authority change.

| Reference | Before | After |
|---|---:|---:|
| Explicit request | 1 GET | 1 GET |
| Existing timeout | 20 seconds | 20 seconds |
| New mounted defect scenarios | 3 failed | 3 passed |

No actual speed, scan-to-fill, or live latency claim.

## Exact evidence
- Patch `CCTT_J140_PM_Sandbox_Request_Scope_REVIEW_ONLY.patch` immutable `49e2d2bedac20fdc0a329accb26cd0005cffad0d`, blob `b34717c31445c35cd7b2c42d28192a4ee0bd048b`, SHA256 `f8086ea86f87d61d53dd9e84d5f8ec7b293f7d577a233ce12399b67df398329b`.
- Parent J139 `ceaf6163fc6c303ddfcd0eb443b1c1e6491efe39939cb4a410f11ddbe1987905`, J140 exact 1,019 filtered source paths `efc18338468eb098418e356bf3e7e72c0e1e811bab1e8f4ec019320355eccb92`. Only PortfolioManagerPage.jsx and PortfolioManagerOwnedAudit.test.jsx changed; forward/reverse check.
- Baseline 3 expected failures /46 prior passes, candidate49/49, six related93/93. Optimized CI build exit0, 91 asset ledger SHA `74d6fb7d37c35e3923a28a97fc51550abe9ddca319586b9de3ef3036a490e898`; focus/build receipt SHA `a57994cdefc1b68c5eda480053d197c36096df7c63eb858305121cc1857f6a4d`. Independent full 1,623/1,623 across 79 suites, 16 disjoint shards zero failed/pending; source digest verified after tests. Full raw archive SHA `8ace12d919eb916bf5976aeb9f183824ecf3d32507478c23f8952911dd7a3d6e`. Node24.24.0, Router7.18.5, test-only CJS mapper.
- Fixed51 synthetic fixture SHA `a61930275576eb9f0a970265da92055dce23b4e2a5e67e9148acdd4f7609a34a`, 54 runtime assets/2,438,925 bytes (+1,154 B vs J139). Same responses and observer. Physical timing unmeasured.

Next gate: equivalent desktop/mobile physical routes, edit/retry/old auth and empty/failure cases, no overflow/unauthorized requests. J129 remains last physically accepted. No production change.