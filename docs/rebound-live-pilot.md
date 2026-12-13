# Rebound live attribution pilot

The initial attribution-only implementation is superseded by an explicit
`rebound-entry-v2` buying policy inside the existing PM/Public execution flow.
When separately enabled, it can approve a qualifying score-only WATCH/REJECT
as a $6 STARTER without increasing the recorded PM score or requiring the old
signal count. It is not a second executor. Existing strategy-quality checks,
cash checks, duplicate protection, regime controls, session legality,
fresh quotes, stop validation and ratchet remain.
No daily entry cap is added. Live equity orders now use the separately
authorized fixed-dollar policy described below instead of percentage sizing.

Four source strategies: Lottery Day-2, Serial Runner, Supernova and Signal
Confluence. A source qualifies only on its first retained strategy sighting,
with the previous five completed sessions down at least 10% and the current
mark at least 5% above the prior close. The research registry must have a
completed historical seed. Unknown inputs do not qualify. Source-specific
evidence is used rather than borrowing another strategy's merged features.
At submission, cohort membership is rechecked against the final execution
quote; a faded or expired rebound is not labeled a pilot trade. This metadata
never changes whether the underlying PM order can execute.

The operator-authorized pilot is enabled by a versioned bot_state record,
`rebound_live_pilot`, with explicit UTC start/end timestamps. Missing/malformed
configuration disables the policy, not normal orders. Buying also requires
`buying_policy_enabled: true` and `buying_policy_version: rebound-entry-v2`.
Day-2 participation additionally requires `day2_rebounds_enabled: true`.
The initial
Monday trading-day observation window includes Sunday evening overnight trading.
Expiry ends new pilot enrollment, never protection of an existing position.

Public sizing is currently normalized to $6 by the existing PM book path.
Regular hours use the existing fractional-notional path, minimum $5. Outside
regular hours the existing executor floors to whole shares within the $6
budget; it never increases the budget to buy a higher-priced share. Stocks
not eligible for the chosen session can be rejected by Public. Orders remain
limit orders. No market-order fallback is added. Fractional residual exits
may have to wait until regular hours; polling is not a guaranteed stop fill.

`rebound_live_opportunities` records qualified signals, including WATCH and
rejected orders; an order ID is a submission, not a fill. `tf_trades` persists
the frozen pilot evidence, order shape and routing session. Multiple qualifying
lanes on one stock remain one order under the existing duplicate controls.
GET `/api/portfolio_manager/rebound-pilot/status` reports opportunities and
actual trade outcomes, with realized P&L only for broker-verified closed trades.
Reporting is bounded and flags truncation. No candle downloads, score tuning,
automatic promotion or new learning-weight changes are introduced.

Extended/overnight entries are a distinct cohort from the historical
next-regular-open study. Neither their results nor live ratchet results can
be equated with the historical fifth-session closing-price returns.

## Buying policy, not tagging only

`rebound_entry_policy.candidates` loads the explicit operator enablement,
completed first-seen seed and current-cycle source evidence before PM evaluates
its portfolio. Public completed daily history must be verified and match the
last completed exchange session. Cached completed history is not rejected merely
because its retrieval timestamp is older than a live quote's freshness budget.
The observed source must qualify for the frozen first-rebound definition.

`portfolio_manager.evaluate_rows` can then replace a score-only WATCH/REJECT
with a $6 STARTER based on a qualifying source's own stop, target, risk and
signals. It never inflates PM scores or combines unrelated sources' evidence.
Finite source risk below 75, explicit stop below price and target above price
are required. Normal regime controls, actual Public holdings and cash
constraints remain. Under `EQUITY_SIZING_POLICY=FIXED_6_CASH_ONLY`, the live
position-size, single-name stop-risk, sector and gross deployment percentage
caps do not apply to equities. There is no daily count cap. The previous
percentage behavior remains available only when explicitly evaluating research
profiles; it is not a cap on this live fixed-dollar mode.
Version 2 permits qualifying Day-2 rebounds under a dedicated pilot-only
authorization. Only these explicitly approved rebound rows may replace the
ordinary Day-2 shadow switch, score and signal-count requirements with the
rebound definition. Ordinary Day-2 trading remains subject to its old controls.
A separately valid Serial/Supernova/Confluence source can also authorize the
rebound independently without borrowing Day-2 evidence.

Before claiming a buy intent, Public execution rechecks the policy's live
configuration, explicit version, exact $6 STARTER allocation, cycle identity,
twenty-minute approval age and the selected source's rebound at the final fresh
quote. Day-2 entries also require the separately enabled Day-2 pilot flag on
this final read; revoking it after PM approval prevents submission.
Policy authority failure rejects only that experimental entry. Existing
cash/permissions/reconciliation/halt/duplicate/order-shape and quote checks
are not bypassed. Order submission and ratchet/exit management are shared with
the ordinary executor, not copied into a separate unmonitored order path.

Trade records preserve both baseline source/merged PM verdicts and the actual
rebound approval version, alongside original source attribution. Experiment
fills cannot automatically train baseline entry/exit learning weights.
Status reports distinguish new-policy trade records from ordinary-PM tagged
trade records, and neither is counted as realized profit without verified
closed fills and cost-basis accounting.

## Fixed-dollar sizing across live equities

The operator removed percentage sizing caps across all equity strategies,
not just the pilot. The live PM and Public executor use a $6 budget for every
approved equity order, independent of equity percentage, sector mix and modeled
stop-risk percentage. This does not make every signal an approval: strategy
entry criteria, regime, quote/liquidity, stop and route checks still apply.
Options research and explicitly requested historical research retain their
existing percentage-profile calculations. PM ruleset edits to those percentage
fields cannot resize or restrict live orders while fixed-dollar mode is active.

Actual available Public cash and holdings are rechecked. A $58.37 cash book can
budget nine $6 entries before other broker requirements and fees, not unlimited
dollars or borrowing. Positions are not sold by this configuration change.
Stops, ratchets, fill reconciliation, exit availability and the operator kill
switch are unchanged. PM/API output identifies the effective sizing policy and
marks live percentage caps inactive instead of advertising obsolete limits.
