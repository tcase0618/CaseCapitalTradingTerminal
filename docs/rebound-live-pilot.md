# Rebound live attribution pilot

This is a real-order attribution cohort inside the existing Public execution
flow, not a second executor or a WATCH-to-buy override. PM must still approve
the trade. Existing limits, cash checks, duplicate protection, regime/Day-2
controls, session legality, fresh quotes, stop validation and ratchet remain.
No daily entry cap is added. Existing PM portfolio constraints remain.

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
configuration disables pilot attribution, not normal orders. The initial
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
