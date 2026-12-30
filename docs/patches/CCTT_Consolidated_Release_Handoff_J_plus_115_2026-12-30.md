# CCTT J+115 — Truthful criteria, session isolation and visible map layout
Review-only exact J114 integration. No active strategy, scoring, settings or order authority changes, no provider/live calls, main merge or VPS deployment.
# Settings Core pipeline criteria passive descriptor — J114 exact baseline

Patch J115-criteria.patch, SHA-256 b8e69ed4e5206e0c1e849ac89e3f76d95205dd741ebb034409f3b0c3583c44c9. Exact J114 reference path J114-verified-dir.txt; git apply --check passed.

## Actual source audit and reproduced baseline
- Mocked original server.pipeline_criteria with learning_engine.get_weights isolated to three synthetic entries. Original endpoint returned formula claiming UNUSUAL_FLOW +2, CALL_SWEEP +3, NARRATIVE_LOCK +20; zero weight-source fields, no diagnostic receipt. No DB/provider access.
- scanner._aggregate_market_signals and _finalize_signals_and_filter: ≥2 distinct labels final; provisional concentration can fetch fundamentals before final filter; one-character symbol without identity skipped.
- scrapers.fetch_openinsider_cluster_buys: distinct insider threshold 2, 90-day grouped reported purchases; previous conflicting description 3+ / $500k inaccurate. Finviz high-short filter >10% membership distinguished from measured numeric value; earnings source is Finviz nextweek/thismonth plus Yahoo 14-day, not uniform exact 14-day.
- usaspending.research_award_context: removes all positive labels and records research context / unverified obligation, publication, issuer binding. congress.detect_congress_signals: empty active by_ticker map with separate research fixtures. Existing descriptors incorrectly claim active positive admission.
- scanner.run_scan Core independent scores: analyst/model or deterministic fallback signal_score, conditional fiscal-year overlay; separate learning_score additive eligible labels plus committee match and squeeze>=65. option_flow_policy.without_unverified_flow_labels removes unsigned flow labels. conviction._flow_evidence returns flow_score None; Narrative Lock requires verified >75; conditional +20 code remains but cannot qualify from current producer. Policy remains unchanged.
- Original GET calls learning_engine.get_weights without initialization guard; returns retained/filled-default weights indistinguishably. It can invoke a cold database read and potentially initialize schema. New passive endpoint checks system_health.display_database_initialized; one bounded existing-pool read warm, zero cold, one attempted read if failure. 101 row cap explicit partial. Reference defaults distinguished from saved and complete-no-row default; duplicate invalid keys are unknown (reference default displayed, not asserted actual); malformed/unknown rows counted and omitted, cap invalidates absence/duplicate inference. Complete reads preserve independently valid known keys even if another key invalid. No current configuration or strategy change.
- Settings rejects legacy/no-current Core descriptor receipt, displays retained/default/reference provenance; scope and timestamp explicitly passive. Existing GET path, 7 Settings resources and shared queue unchanged. Not a complete strategy manual or a runtime source-health indicator.

## Verification
Original mocked endpoint evidence: J115-criteria-baseline.log.
Backend: `cd J115-criteria/backend; PYTHONPATH=.:../../native-exit-review-input ENABLE_TRADE_EXECUTION=false /workspace/scratch/ecf640692ad3/atlas-review/.venv/bin/python -m pytest -q tests/test_pipeline_criteria_display.py` — 3 passed, 6 existing warnings, 3.83s. Actual code fixtures (Congress active map empty, government labels stripped, flow label stripping, no verified flow score); missing database, healthy complete, failed, duplicate/malformed, capped receipts. No live DB initialization or provider calls.
Frontend: `cd J115-criteria/frontend; CI=true npm test -- --watchAll=false --runInBand --runTestsByPath src/components/SettingsDisplay.test.jsx` — 29 passed, 1 suite, 8.239s. Existing request count/manual control tests preserved, current reference defaults labeled, obsolete formula withheld.
No timing benchmark or live scan-time claim. Only passive descriptor and display/test changes; no actual thresholds/scoring/order behavior/settings or deployment.
# J115 — auth-transition display subscriber notification

Review-only candidate; exact latest J114 applies cleanly. Source changes limited to shared `useDisplayResource.js`, plus two regressions. No new dependency, provider calls, production or order changes.

## Reproduction and repair
`syncSession` can run while CaseCourtPage renders. It synchronously disposed old resources, notifying other still-mounted components during that render. React emitted `Cannot update a component (Probe) while rendering a different component (CaseCourtPage)`. Auth scope/cache swap, snapshot clearing, in-flight abort, polling cleanup and stale-response generation guard remain synchronous. Only callbacks for old subscribers are deferred by one Promise microtask; unsubscribe cancels its pending callback, repeated disposal stays idempotent, and explicit ordinary disposal still notifies synchronously. Existing batch layout-effect scope clearing is unchanged. This is not a global rendering policy or warning suppression.

## Verified regression
| Measure | Exact prepatch J114 | J115 candidate |
|---|---:|---:|
| Cross-component render warning in mounted actual Case Court transition | 1 | 0 |
| New scope GET count | 4 | 4 |
| Old signal aborted | true | true |
| Old resource snapshot after switch | null | null |
| Old account data observed on new-auth renders | 0 | 0 |
| New focused regressions | 0/3 | 3/3 |

Candidate full focused suite: 99/99 tests, 8/8 suites: actual CaseCourtOwnedAudit, ResearchTabsDisplayAudit, useDisplayResource, useDisplayBatch, DisplaySessionNotify, DisplaySessionNotifyQueue, DisplayAdmissionMounted, DisplayAdmissionQueue. Baseline and candidate logs included. Mocked local transport with deferred old receipt; no provider calls, live claims, measured human latency or authority changes. Other existing mock-SVG casing warnings are unrelated and not suppressed.

Patch SHA256: `36e06c8c8319af10172e8890d89da882b76290c540f242ca9d5abe157ea0420c`.
# GeoRisk post-clamp collision and crowded-group accessibility — actual J115 candidate
Exact J114 source manifest 45af78a40ce5d5f9f28feed806294a067a3d55beab89b3cb0a704900a12f28; GeoRiskPage.jsx SHA256 b586390c0eaa911f519d0af651192dc49952e6074346b8c61267bce46ad8fdc9. Separate Phase8 Blood lab comparison deliberately preserves frozen J94 incumbent. This patch repairs current J114 actual frontend only.

## Defect and correction
Old layout tested overlap at a candidate's unclamped point, then clamped to visual map bounds [2,98] horizontal/[3,97] vertical. Two legitimate saved-headline groups could therefore overlap despite the check. Preserve existing severity/stable group ordering, Mercator source coordinates, group representative/related headline identity, strict existing visual separation thresholds (4.2 horizontal, 5.2 vertical), deterministic spiral offsets and 20-attempt cap. Clamp every actual base and attempted point before overlap detection. Only nonoverlapping placements enter drawn pin layer. If bounded search cannot place a group, retain exact original coordinates/source identity/related records, explicitly mark CROWDED and no visual pin coordinates; list all crowded groups in bounded-scroll accessible buttons opening actual existing source drawer. Pinned headline count now accurately represents drawn groups; separate note/count shows crowded location matches not drawn. General note distinguishes visual placement offsets from original source locations. Layout and count projection share one memoized actual parent computation. No scoring, geolocation inference, route/source fetching, task scheduling or trade changes.

## Verified
Exact old baseline 6 new mounted tests fail (four true boundary overlaps, dense hidden-overlap problem, and new honest display-note assertion on otherwise intact interior placement); 11 existing pass. Candidate 68/68 across GeoRiskScope, ResearchDisplay, PageAuditOct12. New actual mounted tests prove four boundaries have no intersection by existing normalized geometric threshold, original source URL/location selected exactly, source coordinates input unchanged, noncollision interior positions identical, dense crowded group remains selectable with actual source link even absent from map pin layer. No added Axios GET beyond normal fixture read; no live map tiles or provider calls in JSDOM.

Independent exact helper comparison J115-geo-layout-FE-geometry.mjs / .jsonl: 100 interior nonoverlapping batches / 2,000 groups exact old/new coordinates and raw event identity; no drawn overlaps. Four boundary pairs reproduced and repaired:
- left old (5.55,50),(2,50) -> new (5.55,50),(2,56)
- right old (94.45,50),(98,50) -> new (94.45,50),(98,56)
- top old (50,6),(50,3) -> new (50,6),(54.8,3)
- bottom old (50,94),(50,97) -> new (50,94),(54.8,97)

Dense stress 414 legitimate distinct location groups, old drew all 414 with 116 pair overlaps; new drew 343 with zero pair overlaps according to the existing map-coordinate threshold, retained 71 via explicitly crowded list. This is not a promise every headline fits simultaneously, nor physical-browser CSS pixel overlap proof. Mount tested actual rendered coordinates and clickable retained source; physical browser unavailable at previous attempt. No timing claim; correctness repair.

Patch J115-geo-layout-FE.patch SHA256 fb9fc835dde7a1f898f53ca9579ba35e301a2da733e156fd8b4c72d4afd1223b, exact J114 git apply --check passes, two files (GeoRiskPage and mounted scope tests). Logs J115-geo-layout-FE-baseline.log, J115-geo-layout-FE-focused.log. No live changes, orders, production or external data access.

## Integration
10 changed files, patch SHA256 da47554689411c70b31d7d7c92f99da9359c16e849ae94ebf46c710a68c14bfa, Git blob b23da3f17cb394fd5bdd030c319f80e055a4d47b. Cumulative523 blob manifest SHA256 f7dea34e62802624258458c250d69ecb9d3ddfc67acf243afb9a2673fc60f737;967 filtered source SHA256 fa7c3ad2c3c1df6ce780ce42118be0b4da7f230903520bf157eec4538af9115a. Clean exact reconstruction, full tests/build final check pending. No live browser layout, provider, order or latency claim.

Full independent integrated regression suite: 5,667 backend passed, 15 skipped, 154 deselected, 128 subtests; 1,117 frontend passed across66 suites; optimized build passed. Exact 967-file filtered source unchanged post-tests/build. No actual browser layout or deployment claim.

Immutable review patch commit `3a35de86a6d476ae45254aa15b1403c273829423`. [Review patch](./CCTT_Criteria_Session_and_Map_Layout_Integrity.patch). No live deployment authorized or attempted.
