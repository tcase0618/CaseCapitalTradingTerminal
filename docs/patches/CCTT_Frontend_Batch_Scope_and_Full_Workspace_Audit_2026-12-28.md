# Frontend full-workspace regression audit — 2026-12-28

Review-only increment 26 after [J+25](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/a7973f1991bd87a3d17164fd9256933ab2f5aa12/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_25_2026-12-28.md), exact main e1912bf355d35ea90cb60c1aa492509fa64229f4. No deployment or live action.

## Reproduced and repaired
A mounted multi-endpoint workspace could still display the previous session's rows after the shared resource cache was disposed; its subscription effect did not rebind on auth scope change, and null data did not clear local values. A changed endpoint base could similarly leave old data visible while the new endpoint loaded. Three new tests failed before the fix and pass now, including delayed prior-session transport completing after the scope changed. The shared display batch rebinds on scope changes, clears old values before paint, ignores callbacks from cleaned-up subscriptions, and retains the last successful value only for failures within the same scope. Dashboard and Options Desk null states handled; no changes to API routes, scoring, order handling, or authority.

- [Exact patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/a813fe1cc4bd0d33f6a24b741445d64f8e7f4bf8/docs/patches/CCTT_Frontend_Batch_Session_Scope_after_J_plus_25.patch)
- SHA256 3d899a7fce5344fb4a817f9b356e390aef8c666145b68a7d57a5e50e350924ba
- Git blob 2a53d24bb4f1695d9899f15e33f2221b14b61e55
- Independent zero-fuzz replay verified 220 paths (217 prior J+25 changed paths plus touched previously unchanged hooks/new helper).
- Full frontend **606/606** tests, 35 suites, production build compiled. Backend unchanged from J+25 (3,596 passed, not rerun for this frontend-only increment).

## Every registered workspace — offline DOM/API-contract coverage

Six scenarios per workspace: desktop/mobiles × populated, HTTP outage, soft provider failure. Tab interactions only in populated cases. Unique routes include shared shell endpoints; counts are not distinct broker data feeds. GET route calls resolved against retained backend route registry; responses are synthetic fixtures, not a live server.

| Workspace | Render scenarios passed | Tab interactions | Unique registered GET paths |
|---|---:|---:|---:|
| Command Center | 6/6 | 0 | 22 |
| Scanner | 6/6 | 0 | 20 |
| Early Finding | 6/6 | 0 | 10 |
| Lottery | 6/6 | 10 | 10 |
| Pharma | 6/6 | 6 | 14 |
| Portfolio Manager | 6/6 | 36 | 28 |
| Trade Floor | 6/6 | 10 | 13 |
| Options Desk | 6/6 | 6 | 18 |
| Performance | 6/6 | 0 | 18 |
| Learning | 6/6 | 0 | 15 |
| Trade Engine | 6/6 | 0 | 11 |
| Intelligence | 6/6 | 0 | 19 |
| Contracts | 6/6 | 0 | 10 |
| SEC Filings | 6/6 | 0 | 10 |
| Earnings | 6/6 | 0 | 11 |
| Geopolitical Risk | 6/6 | 0 | 10 |
| Macro | 6/6 | 2 | 10 |
| Kronos | 6/6 | 10 | 29 |
| Case Court | 6/6 | 6 | 12 |
| Audit Logs | 6/6 | 0 | 10 |
| Data Quality | 6/6 | 4 | 12 |
| Truth Review | 6/6 | 0 | 12 |
| Settings | 6/6 | 0 | 17 |
| Company Profile | 6/6 | 0 | 16 |

Totals: 24 workspaces, 144/144 scenarios, 90 tab interactions, 2,286 GETs across 115 registered paths, zero missing/ambiguous tab controls, zero unexpected mutation calls, zero render crashes in this fixture sweep. Other suites exercise read-only presentation and specific mocked command actions. This does not certify every possible command, browser interaction, real provider, or actual API response. No real order was submitted.

## Still unverified
Fresh headless-browser replay attempted but Chromium wrapper's executable is missing from the cloud environment; no new browser-level pass is claimed. Zenbook offline; previously authorized actual read-only verification on signed-in terminal remains pending. No navigation to production, no credential/certificate bypass, no VPS deployment/restart, no main push. Treat actual live provider data and running release as unverified. Native desktop bridge build remains separately unverified.

## Next
Continue alternating frontend functional review and backend integrity fixes. Next backend: spread-watch/queued approval timing and stale state. Next frontend: controls and detailed route data shape/receipt validation, with native and live verification when connected. Use mocked safe commands for side-effect controls, not real orders or settings changes.
