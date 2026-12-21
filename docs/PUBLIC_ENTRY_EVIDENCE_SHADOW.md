# Public entry evidence and shadow revalidation (T-Dot review candidate)

This is an observability-only patch. It changes **no** approval, allocation,
broker quote call, order payload, route, sizing, stop/ratchet, execution threshold, learning
weight, schedule or provider integration. It is not a strategy promotion or a
deployment. No live data or orders were used in the tests. The packet contains
only authorized decision/intent/order linkage and whitelisted observed fields,
not account IDs, account financial totals, credentials, or raw broker payloads.
Quote-limit comparisons and cumulative broker receipts are observations, not
an executable backtest or a proof of attainable alternate fills.

## Evidence lineage

- Existing immutable `pm_company_observations` and `pm_decision_ledger` records
  carry the original label, scoring/screener version (distinct from a ruleset
  version, which is unknown unless explicitly supplied), frozen lane/thesis ID,
  PM-mark source/time, optional timestamped reclaim packet, and available raw
  scanner-reported metrics (explicit field/source and missing status). Numeric
  float proxy/shares outstanding are not relabeled public float, and quote or
  download time is not relabeled field-level metric time. Existing rows
  are never rewritten. The observation ID is a reference in the retained
  decision document, not a separate proof of an extant observation.
- At the Public final-quote stage, the already existing decision ledger is
  queried for the exact cycle/ticker ID and the earliest retained decision at
  or before it. The whole lookup has a 250 ms budget and is before the existing
  final quote fetch. Unavailable, malformed, conflicting earliest timestamps,
  absent cycle and future decisions are explicitly unknown. The first
  **retained** action is not a claim about first market discovery or first
  decision ever. Original and executed labels are separate.
- The same observational packet captures initial and refreshed Public bid/ask,
  timestamps, quote ages, spread, existing executable limits and retained PM
  mark. It is carried in the already-existing execution intent metadata before
  submission, and the trade's `entry_evidence` alongside the existing
  submission receipt. The derived intent key is not itself a claim proof.
  `entry_submission_evidence` records the returned broker order ID but not a
  fill. The exact actual broker submission arguments are unchanged.
- The normal existing order reconciliation writes the cumulative broker
  reported quantity/average price/update timestamp to `entry_fill_evidence`
  in the existing trade update (including partial and terminal receipts).
  Repeated receipt snapshots preserve their observation time; sequential
  reconciliation preserves a previously seen higher cumulative quantity.
  Existing business-update history retains earlier snapshots; this patch does
  not add a new cross-worker concurrency protocol to entry reconciliation.
  Legacy or imported records are not retroactively assigned a decision.
  Individual fill allocations/timestamps and fees are explicitly unknown
  because the existing cumulative order receipt does not establish them.
- `execution_funnel_events.entry_shadow_check` records the result for
  candidates reaching the final quote stage, even when the original gate
  rejects them. Other candidates are labeled final-quote stage not observed.
  Capture exceptions are marked UNKNOWN, never a new approval/rejection.

## Shadow metrics

1. `final_vs_pm_mark_pct` compares the existing final quote limit with the
   exact retained PM mark only when the received mark matches and there's no
   known thesis-ID mismatch. The PM mark may not be executable and may lack
   provider timestamp; that status is separate. The 1% adverse move indicator
   is retrospective research, not a live rule. It is distinct from the
   existing absolute 1% initial-to-final quote change gate. Actual cumulative
   average fill drift is separately captured later, not imputed from the limit.
2. The timing cohort has separate shadow-only observables from the exact retained
   decision timestamp to the final provider quote and to the local capture just
   before submission. `hypothetical_decision_age_over_60_seconds` uses the
   latter as its strictly-greater-than-60-second comparison. Both ages and the
   indicator are unknown unless the quote is valid and fresh, the three
   timestamps are timezone-aware and in nonnegative chronological order, and
   the decision has no known thesis conflict. Neither age measures the actual
   fill time, and neither is an execution gate.
3. RED_GREEN setup status requires a persisted qualified, versioned,
   session-keyed Public regular-hours minute-path packet with valid
   opening level, reclaimed timestamp and completed minute known by the exact
   decision. The existing final Public quote must be fresh and regular-session
   on the same date, with valid two-sided prices and reliable chronology.
   Entire spread above opening price, at-or-below opening price, and
   straddling the opening price are distinct **price-only** classifications;
   none proves continuous reclaim, refreshed volume or causal edge. Current
   T-Dot does not have main's opening-reclaim provider module, so absent a
   genuine timestamped packet these statuses are UNKNOWN. The patch deliberately
   does not port main's classifier, make provider requests, or infer a setup
   from a legacy RED_GREEN label.

## Validation and limits

Synthetic tests exercise the actual Public entry route with unchanged quote and
broker payload/call counts despite a shadow warning or lookup/capture failure;
the existing quote-change rejection still rejects. Other tests exercise frozen
first-label lineage, ambiguous/stale/missing evidence, PM insertion-only
persistence, partial reconciliation retaining the existing stop behavior,
replayed receipts and imported-trade nonattribution. No production DB or
broker was contacted. The patch targets T-Dot's reviewed V4 content, not the
currently deployed release; actual validation requires a later independently
authorized, review-ready rollout and a subsequent untouched forward cohort.
