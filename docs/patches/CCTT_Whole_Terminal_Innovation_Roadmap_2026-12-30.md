# Case Capital Trading Terminal — innovation roadmap (J114 review)

**Goal:** fast, transparent decision review while preserving discovery volume. This is a product-design backlog against exact J114, not implemented features or verified VPS performance. No new trading strategy, scoring threshold, buy authority, order policy, provider calls, or promise of returns. Evidence scope and valid candidate volume must survive every change.

## Priority sequence

| Priority / feature | Why it matters | Effort / risk |
|---|---|---|
| P0 — Decision Journey | Trace each approved, held or rejected candidate through exact saved PM and per-route receipts. Identify where opportunity was lost without claiming a fill from a submission. | M / read-only |
| P0 — Loss-leak scoreboard | Explain actual net losses by selection/entry/exit/fees and unknown reconciliation gaps, with hypothetical WATCH returns separately. | L / financial-truth dependent |
| P0 — Review queue and decision diff | Make changed evidence and reasons for WATCH, STARTER and ACCUMULATE inspectable while keeping discovery broad. | S–M / read-only |
| P0 — Protection and freshness worklists | Separate supported whole-share broker protection, fractional limitations, deferred/unknown exits and unobserved source stages. No blanket shutdown. | M / exact broker evidence |
| P1 — Fast by default, detail on demand | Keep charts optional, simplify unchanged-data updates, bound large display projections without dropping valid research rows. | S–M / low |
| P1 — Cross-tab source dossiers | Align exact event, issuer, filing, release and source clock; show disagreements and unknowns. | M / read-only |
| P2 — Retained research archive and optional visual polish | Preserve legacy diagnostics without implying authority; graceful optional media failures and comparable snapshots. | S–M / low |

Effort S = 1–2 focused engineering sessions, M = 3–6, L = multi-workstream/reconciliation; not a calendar guarantee. Value 1–5 below is product judgment, not an edge or legitimacy score. Acceptance criteria are proposed, not observed results.

## Existing measurable improvements (not new proposals)

| Exact review evidence | Before → after | Scope and limitation |
|---|---|---|
| J102 Options Desk 84-row mounted selection p50/p95 | 45.07/204.64 → 29.97/46.01 ms; pure join p50 0.539→0.088ms | Same valid retained output, no extra GET; controlled JSDOM, not market or browser latency. |
| J105 Scanner 84-row unchanged metadata p50/p95 | 104.373/179.628 →78.675/109.476ms; duplicate rank passes 10→0 | Same rendered text/11 sources; cold mount p50 400.813→438.558ms was slower. No cold or live speed claim. |
| J110 PM integrated initial route gzip5 | 146,249→31,965 bytes (−78.1%) | Chart-free default; complete-chart bytes +2,010 including governance. Isolated chart-only route 30,747 bytes. Not elapsed browser time. |
| J112 Performance / Kronos initial route gzip5 | 132,854→13,276 (−90.01%); 150,201→27,418 (−81.75%) bytes | Independent useful content before chart code; complete chart transfer +0.62%/+0.53%. |
| J113 foreground request admission | First usable Performance data 800→400ms; all9 foreground 1400→800ms | Controlled fake-clock transport; all19 requests still complete, background last +600ms. No real browser/VPS timing. |
| J113 Macro stale identical fallback | 121→113 synthetic GETs; complete-valid 94→94 | Same valid legacy output; invalid evidence may legitimately trigger extra fallback. |
| J114 Audit Logs scanner filter | 7→1 local reads; 1→0 mocked provider probe | Passive retained evidence, not actual uptime or milliseconds. |
| J114 Settings | 8→7 retained GETs; after one poll 16→14 | Same concurrency, independent receipt preserved. Not scanner-to-fill time. |

Earlier stage fixtures: healthy handoff 2.355s→0.201s, same three calls; static prequote filter 8 rows / 7 symbols 1.680s→0.094s, 5→3 quote requests, same two mock submissions. Separate controlled tests, **not cumulative live seconds saved**. J114 Public pacing protects local dispatch timing (not a shortcut; can add required waiting). No verified current VPS order latency or profitability.

## Shared architecture innovations

- **Evidence scope vocabulary:** common source/time/version/observed-subset/stale/unknown labels, without replacing producer-specific proof. No fake zero, no green from configuration alone. Existing per-tab receipts remain authoritative.
- **Session-safe evidence links:** exact event/cycle/candidate and source identity only; privacy-safe links, no raw broker/account or credential payload in URLs. Test duplicate, mismatch, stale auth, A→B→A. Known resource disposal warning on auth transition reproduced; separate J115 isolated candidate removes warning with immediate invalidation preserved, full integration pending. Avoid broad setter dedup outside proven pure projections.
- **Performance discipline:** actual browser cold navigation, warm filtering, 84/200/500 rows, partial/outage, chart-complete time and interaction p50/p95/p99. Maintain exact valid outputs and request counts; target p95 warm selection ≤100ms where feasible, benchmark first. Keep keyboard/focus, pagination/windowing and stable chart fallback. No 10× promise.
- **Stage telemetry:** existing full_cycle_stage_times, core_stage_times and equity_handoff_timing are coarse cycle records. Show wall elapsed versus per-decision clocks only if recorded; overlapping stage duration sums are not total. Separate provider request, queue, local scoring, PM, final quote, submission, broker acknowledgement and independently verified fill. Report missing count, source and session; no invented timestamp.
- **Review continuity:** local watchlist notes and pinned exact evidence identities; session scoped, no server/trade action. Never restore obsolete or foreign evidence.
- **Loss attribution:** exact original decision and order IDs, broker namespace, confirmed quantity/price/fees/cash. Separate unmatched outcomes, paper and hypothetical retained observations. Reconcile dollars or an explicit gap; holdout and costs before calling a strategy effective.
- **Hybrid Blood:** frozen source reference and selected kernel comparisons are already done; most live-sized raw adapter/IPC paths lose to Python/JS. Keep incumbent languages; only pursue an offline high-volume numeric kernel if full adapter/IPC vs optimized incumbent has exact decision/threshold parity and reproducible p95 benefit. No sensitive order/provider/control migration.

## Safe priority prototype: Decision Journey

**Why:** Command Center already has a daily retained funnel, but those counts are independent day observations, not linked conversion. Backend already creates immutable per-decision v2 events with separate EQUITY/OPTION route outcomes. The new UX is a selectable per-decision trace; not a duplicate aggregate chart or new trading rule.

1. Place a collapsible “Why this decision?” drawer inside existing Command Center funnel panel (future links from Scanner/PM). No new sidebar tab, design overhaul or order controls.
2. Fixture-only prototype: exact event_id, cycle_id, ticker, strategy, PM action/score, intended route, terminal reason and separate equity/option source submission state. Require current v2, source_receipt_bound_to_cycle_route_not_fill basis and execution_effect none. Allowlisted typed fields only; no nested raw broker/account payload. 
3. Duplicate PM ticker, conflicting route/order identity, unknown placement and absent timestamps remain unverified. BOTH may have one submitted route and another blocked. Missing independently observed fill remains unknown; no “you would have earned” number.
4. Production prerequisite: compact, scoped read-only saved projection. Existing GET /api/execution/funnel/latest returns raw event objects up to 1,000; don't subscribe blindly at page mount. On-demand saved read only when opening drawer; no provider or scan call. Exact binding before joining stage/history/fill data. Existing daily funnel stays unchanged.
5. Acceptance: 84/500 same mixed synthetic events, exact per-desk state and valid row parity; malformed/duplicate/cross-cycle/future-clock/wrong-session/partial/unavailable; old selection clears; keyboard/focus; zero POST/provider call, no default extra GET; never infer fill. Compare payload bytes and local render/selection p50/p95/p99 after correctness (proposed p95 ≤100ms at 84 with bounded preview, not a measured claim). No release until integrated tests and separate read-only live verification.

## 24-tab roadmap

The companion CSV records all 24 actual routes (23 sidebar + conditional Company Profile), current fixes, distinct innovations, evidence dependencies and measurable acceptance. Each feature preserves current design and valid evidence; no speculative trading strategies.

### Command Center — P0 · value 5/5 · M · Low/read-only
- Existing: J103/J105 retained scan and position scope; daily retained funnel already.
- New: Decision Journey per exact PM event; separately show route, blockage, source clocks and next evidence.
- Evidence: execution/funnel/latest v2 event_id+cycle_id+route outcomes; independent daily funnel; recorded stage timing.
- Acceptance: 84/500 valid rows preserved; foreign/duplicate clocks unknown; no fill inferred; no default extra GET; p95 local selection target ≤100ms after baseline.

### Scanner — P0 · value 5/5 · M · Low/read-only
- Existing: J105 eight subtabs, retained shape and keyboard; prior novelty already exists.
- New: Setup evolution compare earliest observed vs selected later saved scan, changed evidence and quote source, delay and exact PM reason.
- Evidence: scan/latest, scan/replay_calendar, scan/early_finding, exact candidate and cycle identity.
- Acceptance: 84/200/500 same rows; no opportunity loss; show old/current score and clock; p95 filter/expand target ≤100ms after baseline; no extra provider read.

### Early Finding — P0 · value 5/5 · S · Low/read-only
- Existing: Browser-local watchlist and 24 saved scans; strict receipt clocks J105.
- New: Local review queue with evidence changed/new/persisted labels, review note and link to original setup; not a buy list.
- Evidence: scan/early_finding identity and clock; existing browser-local watchlist.
- Acceptance: Valid hits unchanged; expired context below current; no cross-auth notes; zero POST/provider calls; keyboard review.

### Lottery — P1 · value 4/5 · M · Moderate/evidence
- Existing: J111 paper-only settlement; broker and unknown read-only; shadow receipt.
- New: Separate confirmed broker and operator-paper outcome scorecards by variant; sample, G:L, costs and drawdown.
- Evidence: ll_tickets manual/broker origin and actual confirmed entry/exit lineage; grade receipts; manual settlement V1.
- Acceptance: Exact cohort separation and return math; all valid records visible; unknown legacy separate; no paper or broker writes.

### Pharma — P1 · value 4/5 · M · Low/read-only
- Existing: J110 multi-drug/date/issuer and nested receipt repairs.
- New: Catalyst change register for prior vs current exact ticker/date/drug, date revisions and evidence availability; verified calendar review.
- Evidence: pharma/fda_calendar and pdufa event identity; previous-version retention needed.
- Acceptance: Distinct same-day drugs independent; added/moved/missing events explicit; no approval-odds/PM authority inference; no provider read when opening saved history.

### Portfolio Manager — P0 · value 5/5 · M · Moderate/advisory
- Existing: J108/J110 selected plan/ruleset/governance; chart-free default; existing WATCH and strategy research.
- New: Decision diff: original/current plan and rule version, why WATCH vs STARTER vs ACCUMULATE and approved entry/risk; no control change.
- Evidence: portfolio_manager/latest and rulesets exact active ID, watch/strategy cohort research, funnel IDs.
- Acceptance: All controls/candidate volume unchanged; exact plan versions; missing reason unknown; chart-free default; p95 selection target ≤100ms after baseline; no mutation.

### Trade Floor — P0 · value 5/5 · M · Moderate/protection truth
- Existing: J105 legacy Alpaca received-list separate from actual Public protection.
- New: Protection coverage worklist: whole-share native stop vs unsupported fractional, monitored, deferred, unknown, exact age and quantity evidence.
- Evidence: position_monitor/public_protection exact broker/qty/instrument/order; verified supported capability; legacy not proof.
- Acceptance: No fake stop or blanket freeze; valid unrelated holdings visible; exact quantity coverage or unknown; zero order/setting actions.

### Options Desk — P1 · value 4/5 · M · Low/read-only
- Existing: J102 linear exact risk join; J94 contract/quote gate; Tail/LEAPS research exists.
- New: Local contract compare tray, exact OCC/expiry/strike, executable spread/age and missing IV/OI/source notes; no staging.
- Evidence: options_desk candidates/positions/risk and exact source quote/contract receipt.
- Acceptance: 84/250/500 equal contracts; no cross-instrument evidence; no fabricated midpoint; p95 compare target ≤100ms after baseline; no POST.

### Performance — P0 · value 5/5 · L · Moderate/financial truth
- Existing: J102 retained outcome proof, J112 conditional charts; actual vs research basis exists.
- New: Loss-leak scoreboard: actual reconciled P&L separately from hypothetical WATCH, selection/entry delay/exit giveback/fees and explicit unexplained gaps; G:L and coverage.
- Evidence: trade truth/journal exact broker fills and original PM IDs, source quote clocks, account cash/fees; same horizons.
- Acceptance: Every accounted dollar reconciles or explicit gap; no WATCH/actual mix; same denominators/horizons; preserve charts; no unproved profit claim.

### Learning — P1 · value 4/5 · M · Moderate/shadow boundary
- Existing: J87/J88 coherent generation, J105 memo, J109 lazy chart.
- New: Shadow version comparison: before vs proposed vs current exact generation and held-out sample/coverage; proposals vs applied.
- Evidence: learning/status, previews, combo/weight histories, generation IDs, strategy evidence; holdout version.
- Acceptance: Exact generation sample and metrics; old/foreign mix rejected; no reset/promotion; p95 84/2k history navigation target ≤100ms after baseline.

### Trade Engine — P2 · value 2/5 · S · Low/read-only
- Existing: J112 mixed or invalid generation withheld; legacy engine retired equity path.
- New: Legacy-to-current comparison catalog: retained archived hypotheses/version/source and links to current review, no reactivation.
- Evidence: trade_floor/engine/status and combos exact generation; current route context only.
- Acceptance: No old evidence labeled active or validated; valid archive rows accessible; no recalibration or broker authority.

### Intelligence — P1 · value 4/5 · M · Low/read-only
- Existing: J104 typed ticker and partial aggregates; issuer attribution repairs.
- New: Cross-source event dossier with exact issuer/source dates, SEC/IR/news/award context and conflicting observations; grouped syndication not silently erased.
- Evidence: news_intel/latest, SEC/accession, contracts and issuer-bound source receipts.
- Acceptance: Valid distinct same-day events retained, duplicate syndication grouped with links; no invented catalyst/price effect; explicit coverage.

### Contracts — P1 · value 3/5 · M · Low/read-only
- Existing: J106 exact public mapped subaward receipt, partial/duplicate aggregate unknown.
- New: Award change timeline: dated obligations/amendments separate from cumulative award and subaward context, only when provider actually supplied evidence.
- Evidence: GOV_SUBAWARD_DISPLAY_V2, actual dated source transaction fields not yet proven.
- Acceptance: No double count duplicate prime/sub ID; valid mapped amount unchanged; missing transaction unknown; no inferred revenue; no new provider pulls on view.

### SEC Filings — P1 · value 3/5 · M · Low/read-only
- Existing: J109 wrong issuer/late visit/malformed and poll receipt; acceptance distinct from feed update.
- New: Exact filing timeline accession/CIK, verified acceptance vs Atom update, amendment chain, reviewed body evidence where observed.
- Evidence: sec/filings, battle_card and archive accession/issuer, primary acceptance or body evidence.
- Acceptance: No merger of distinct amendments/transactions; missing intent or reaction unknown; no automatic poll; valid neighboring rows preserved.

### Earnings — P1 · value 4/5 · M · Moderate/evidence
- Existing: J108 requested week, exact PM/Telegram research receipt, late visit guard.
- New: Release comparison strip: scheduled vs actually published timestamp, prior estimate vs actual and historical post-release horizon; not a buy probability.
- Evidence: v32/earnings_week, issuer-specific release and actual reaction, exact forecast/option source; price-return basis.
- Acceptance: Wrong week/release never attached; zero preserved; horizon and n visible; no PM/Telegram POST on view.

### Geopolitical Risk — P2 · value 3/5 · S · Low/read-only
- Existing: J114 exact pin/cluster/source URL, local age expiry, optional tile failure.
- New: Snapshot-change review grouped new/removed headline IDs and source participation; list-first alternative with keyboard focus.
- Evidence: georisk/live saved feed receipt, exact ID/URL; retained older snapshot required for comparison.
- Acceptance: No invented route status or unrelated source link; failed tiles retain all list access; no new tiles/provider call; local expiry no network.

### Macro — P1 · value 3/5 · M · Low/read-only
- Existing: J113 exact month/source and selected FRED/WB receipt; LSE NOT_REQUESTED.
- New: Regime explanation across two retained snapshots by exact indicator/country/series; changed available inputs and stale share, score unchanged.
- Evidence: macro/overview MACRO_OBSERVATION_SCOPE_V1 and provider receipt; history retention/version needed.
- Acceptance: Exact dated series/unit matches; missing prior reference no trend; model score unchanged; rows not uptime; zero reload on filtering.

### Kronos — P1 · value 4/5 · M · Moderate/model evidence
- Existing: J100 clock/direction, J107 calendar receipt, J112 conditional charts.
- New: Calibration review over held-out issued forecasts by horizon/regime; observed direction/cone error and sample/coverage; no probability certainty.
- Evidence: kronos/calendar/accuracy/forecast memory exact issue and outcome IDs, retained calendar V1; no future leakage.
- Acceptance: Resolved/pending/unverified separate; no future/missing bars; exact valid score/sample; failed chart keeps evidence; no buy recommendation.

### Case Court — P1 · value 4/5 · M · Moderate/attribution
- Existing: J112 exact session/case identity; ticker-only performance is contextual not outcome.
- New: Exact-case review links original PM/cycle/exhibits; outcome only when exact decision and fill/market observation lineage reconciles.
- Evidence: case_court/latest case/session and candidate_id/cycle/decision outcome receipt; existing ticker-only join is not proof.
- Acceptance: Different cases same ticker never share donor; valid exhibits preserved; unknown missing lineage; no context labeled case win/loss or PM authority.

### Audit Logs — P1 · value 4/5 · S · Low/privacy-sensitive
- Existing: J114 passive bounded redacted collector and exact event selection.
- New: Safe filtered evidence export and trace jump using exact event IDs, clock, scope and cap metadata; no raw secret data.
- Evidence: AUDIT_LOG_DISPLAY_V1 and AUDIT_EVENT_DISPLAY_V1 exact filters and redaction/truncation receipts.
- Acceptance: Synthetic secrets masked while financial IDs preserved; no duplicate donor; cap/partial visible; deterministic export; no provider probe or POST.

### Data Quality — P0 · value 5/5 · M · Low/read-only
- Existing: J107 exact scheduler/repair receipts; J103 activity not completion.
- New: Evidence SLA worklist: configured next scan vs observed completion, source clocks, missing reason and affected panels; no auto repairs.
- Evidence: scheduler/overview, data_quality/overview/events, recorded scan receipt and configured schedule.
- Acceptance: Holiday/outage/missing clock/partial/true empty distinguished; no green from last activity; no new probe/repair call; before/after retained read counts.

### Truth Review — P1 · value 4/5 · M · Low/read-only
- Existing: J103 retained activity scope, existing ledger and weekly packet.
- New: Immutable release/evidence diff across exact packet versions with changed scopes/tests/unreconciled observations and review-status manifest.
- Evidence: truth_review/ledger/packets exact immutable IDs, release manifest; older packet availability.
- Acceptance: Only exact changed fields; duplicate/missing packet unavailable; no release/deploy claim from test; deterministic export, no POST on compare.

### Settings — P1 · value 3/5 · S · Low/read-only
- Existing: J114 passive diagnostics 8→7 reads, safe manifest/clipboard; outdated criteria separate.
- New: Versioned capability matrix: configured vs observed feature/broker session/source status, version and supported capabilities; no current uptime inference.
- Evidence: desktop/diagnostics, admin/integration_status,data_truth; verified Public capability/entitlement independent of subscription.
- Acceptance: No credentials/paths in clipboard; version and clock unknown explicit; no live setting/restart; ≤existing seven retained GETs.

### Company Profile — P1 · value 4/5 · M · Low/read-only
- Existing: J104 original discovery and typed price receipt; J93 fabricated targets withheld.
- New: Issuer research dossier and local verification checklist: first-seen evidence, company facts, exact catalyst/filing/date and current vs prior quote basis; cross-links.
- Evidence: ticker/data free/pm company/research accountant exact issuer/CIK/clock; chart/flow receipts optional.
- Acceptance: A→B→A current identity exact; contradictory issuer unknown; no fabricated target; scope local notes; no extra automatic GET.

## Release gate
Use exact latest review source. Reproduce actual entry point, run same-workload valid/output parity and malformed/partial/auth cases, keep current design and controls. Report before and after with p50/p95/p99, count/coverage and clock basis as applicable; distinguish static bytes, request count, controlled local elapsed, and actual VPS scan-to-fill. No live action from this design. Actual broker/provider/browser/VPS usability and profitability must be verified separately.
