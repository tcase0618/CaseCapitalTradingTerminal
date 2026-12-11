# Equity shadow lab v1

## Authority boundary

This layer never changes the live PM formula, badges, approvals, allocation,
freshness rules, stops, holding rules, learning weights or broker orders.
Raw PM points remain raw PM points, not a win probability. Shadow overlap-adjusted
points and calibration estimates are separate fields. No automatic promotion
function or order endpoint exists in this layer.

## Forward collection

After live execution and the consolidated Telegram report, the full-cycle
orchestrator attempts a bounded three-second capture. Failure is contained.
First observation per ticker, strategy and UTC day wins via `$setOnInsert`.
Merged strategy views fan out into separate attributed research observations;
their PM score is labelled as merged-row evidence, not a native lane probability.
No historical account result is imported as prospective evidence.

Evidence labels are mapped conservatively into overlap families. Source/context
labels and unknown labels are retained but do not inflate the shadow family
count. Families are not asserted to be statistically independent. Bearish
contradictions are exposed, not made into a new veto. The shadow points replace
only the original signal component with the family-based component, where both
original score and component were recorded. Missing values stay unknown.

## Enrollment and outcomes

An hourly worker at minute 40 ET runs separately from protection, yields to
the protection lane and has a 90-second ceiling. It uses only Public read-only
daily candles, at most twelve tickers plus SPY per pass, with five-second fetch
ceilings. Provider failures back off six hours rather than monopolizing the
oldest queue entries. Observations not selected by a pass remain pending.

Feature enrollment occurs before the next hypothetical CORE open. The feature
is five completed sessions' stock return minus SPY return, using only daily
closes strictly before the original observation. The hypothetical entry is the
first CORE open after actual enrollment, not a retrospectively chosen old scan
time. Calendar holidays/early closes come from XNYS; gaps are never compressed
out of a holding window. Missing relative strength is unknown and retained.

Every strategy receives 1/3/5/10-session comparisons:

- Baseline time exit at the common horizon close.
- The current floor rule adapted to daily data, with prior completed session
  highs only and gaps below stops filled at the modeled opening price.
- Relative-strength challenger: reject nonpositive relative5 in shadow only;
  rejected opportunities receive zero return, not a fabricated replacement.
- Combined relative-strength plus daily-ratchet challenger.
- Matched SPY entry/horizon; 25/100/250-bps modeled round-trip costs.

Returns are scenarios, not actual fills. No cash portfolio, reinvestment,
tick ordering, executable bids, halt/nonfill behavior or full corporate-action
verification is claimed. This daily adaptation does not reproduce the live
intraday ratchet. Existing resolved horizons are never overwritten on later
refreshes. Overlap purging uses fully matured ten-session episodes per
ticker/strategy, so early 1/3/5-day evidence is retained but not prematurely
reported as an independent common-cohort sample.

## Calibration

Fixed ten-point bins are separate by strategy, approved/not-approved population,
and raw/overlap-adjusted points. The target is a positive modeled three-session
baseline return after 100 bps costs. Bin estimates use a Beta(1,1) shrinkage
estimate and a descriptive Wilson interval. They are not certified live
probabilities. At least 30 nonoverlapping episodes, ten distinct entry dates
and five tickers are needed even to display an estimate. These are research
availability requirements, not trading gates.

Predictions are frozen at observation from an already generated report; future
models cannot rewrite past predictions. Forward Brier scores use only those
saved estimates and matured outcomes. Correlated strategy/date clusters still
limit inference; Wilson intervals are explicitly not cluster-adjusted.

## Storage and display

Compact observations/outcomes live in `equity_shadow_observations`; no raw
candles are archived on the VPS. The current report is a snapshot-only
`bot_state.equity_shadow_lab` record. Reporting reads the latest 5,000 observations
and explicitly marks truncation. It does not claim an all-history sample when
the window truncates. There is no destructive retention policy in this patch.

Read-only endpoint: `GET /api/portfolio_manager/equity-shadow/status`.
PM > Learning > Equities displays an Equity Shadow Lab with strategy and horizon
selection, raw/adjusted points, overlap evidence, calibration sample counts,
and matched modeled outcomes. Empty evidence is not shown as a zero win rate.

The existing, unrelated learning engines are not promoted, retired, or disabled
by this patch. This layer has no authority over them.
