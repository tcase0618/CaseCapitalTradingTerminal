# Forward holding study v1

Research only. Neither this worker nor its reports are imported by execution, sizing, gate, stop, or weight code. No automatic promotion.

## Fixed experiments

- Core: same filled opportunity and entry cash budget; hypothetical entry at the next regular-session open after the actual fill; exit at the tenth regular-session close.
- Historical Day-2 continuation identity: actual filled quantity and fee-inclusive entry cash; hypothetical exit at the first regular-session close after that fill. After-hours fills therefore use the following session close. This is not a fixed 24-hour hold.
- Current-rules comparator: actual Public cash result for that same buy lot, once fully closed and posted in verified accounting. The current rule implementation is not replayed from daily bars. Its exit date may differ from the challenger/SPY window. Future operational rule changes must be reviewed before drawing conclusions.
- SPY: identical challenger window and dollar budget. Core uses the same regular-session open and tenth close. Day-2 uses the containing one-minute bar open at actual entry, explicitly a proxy up to 60 seconds earlier; unavailable entries remain unpaired, never replaced with an old close.

## Registration and evidence

The immutable account-scoped registration timestamp precedes all included fills. No historical trade is backfilled as forward evidence. Existing broad all-signal shadow collection continues separately. This new study conditions on real, attributed Public equity fills and therefore cannot establish returns for the unfilled/rejected discovery universe. Strategy identity and available entry decision/ratchet/lifecycle snapshots are frozen separately from execution records.

An hourly off-execution worker at minute 50 ET reads verified accounting lots and Public history. It yields to the protection lane and is bounded to 75 seconds. Incomplete source accounting or missing bars do not alter live execution. Completed modeled outcomes freeze; incomplete provider coverage retries. No broker orders are created. No existing monitoring frequency is changed.

Read-only authenticated status: `/api/portfolio_manager/forward-holds/status`. Progress appears in the Equity Shadow Lab. Stale reports are flagged after two hours. Registration and progress records live in PostgreSQL through the existing document-store interface.

First evidence review requires, separately for each policy:

- At least 30 fully paired, nonoverlapping completed observations, across at least 10 entry sessions and 10 tickers.
- Ticker windows cannot overlap the longer of actual and challenger holding periods; repeated partial fills cannot inflate the count.
- Candidate net profit positive under both 100-bp and 250-bp total-cost haircuts on entry cash. Day-2 retains actual entry fees in the starting cash basis; all model assumptions remain explicit.
- Cluster-bootstrap lower bounds above zero for candidate advantage over actual results and SPY, clustering separately by entry day and ticker at both cost levels. These descriptive intervals are not multiple-testing-adjusted guarantees.

Reaching the sample minimum is not passing the experiment. Ready means manual evidence review, never a live toggle. Corporate actions, price adjustment consistency, Day-2 minute-entry uncertainty, execution realism, rule changes and portfolio cash contention remain explicit manual checks. Entry snapshots may be incomplete; lack of evidence is not inferred execution quality.

First Day-2 candidates can mature after their first eligible close; Core candidates after ten full exchange sessions. Full pairing also waits for actual exits and posted broker fees. There is no honest fixed date at which 30 independent trades will exist, and no forced orders to create them.
