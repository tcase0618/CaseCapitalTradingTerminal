# Public cash accounting and strategy review

## Broker authority

The accounting book consumes every page of Public account history at a fixed
end timestamp, deduplicates transaction IDs, and rejects cycles, conflicting
IDs, unknown schemas and truncated pagination. Net BUY cash is the entry cost;
net SELL cash is proceeds. Fees already included in those amounts are not
subtracted again. Requested allocation/notional is never filled cost.

FIFO allocations preserve quantities and cash through partial fills, multiple
entries and partial exits. Reports distinguish fully closed buy lots, fully
closed position episodes, open cost/value, dividends and non-trading fees.
Unsupported position adjustments and non-equity trades explicitly degrade
verification rather than manufacturing a complete result.

Account verification requires history cash plus current broker position value
to match broker equity within two cents and remaining quantities to match
within 0.00001 shares. The book is economic FIFO accounting, not certification
of the broker's tax-lot selection or wash-sale-adjusted basis.

## Terminal reconciliation

Terminal joins use mutually unique posted transactions, known order fill
signatures, or symbol/quantity/price/submission-window evidence. Gross fill
price and legacy fee-inclusive unit cost are distinguished. A unique, saved
sell transaction can recover older entries with corrupt timestamps/marks.
Known duplicate imported snapshots cannot consume a native order's fill.
Ambiguities are reported and excluded, never silently assigned to a strategy.

Before changing P/L, the original fields are archived idempotently in
`public_accounting_repairs`. Corrections update cash cost, verified broker
times and gross filled price, plus realized P/L for matched, fully closed
entries. They never change operational status, share quantities, stops,
ratchet rules, broker orders or execution switches. Open entries receive only
verified entry accounting fields, not invented realized returns.

The old one-page exact-sell repair and duplicate operational-history importer
are retired. Canonical broker lots/episodes include unattributed activity
without creating fake operational positions. Unfilled requests, duplicate
imports and unmatched rows are not verified outcomes for metrics or learning.

The monitor reuses a successful report for 15 minutes and limits accounting
work to 20 seconds, after protection/reconciliation work. Accounting failure
is separately observable and does not introduce a new entry gate or suppress
exits. Force reconciliation is an explicit maintenance action. Reports expose
age/staleness; reads never fetch or mutate broker orders.

Read-only endpoints:

- `/api/public/accounting`: account-scoped cash proof, outcomes and match counts.
- `/api/public/strategy-review`: account-scoped shadow proposals and limitations.

## December 11 verification baseline

A fresh read returned 201 history transactions over two pages: 95 posted buys,
95 posted sells and 11 money movements. Economic accounting reconciled exactly
to $58.37 cash plus $5.55 held value = $63.92 broker equity. There were 94 closed
episodes, 42 wins/52 losses (44.68%) and -$15.87 realized P/L. One open lot had
$6.01 cash cost and -$0.46 unrealized P/L at that captured mark. Trading P/L
including open value was -$16.33. Non-trading subscription/account fees are
separate, not strategy losses; reported execution fees are already in net cash.

All 95 posted buys had mutually unique terminal matches. Of 108 terminal
records, the remainder were ten expired requests without posted buys, two
duplicate imports and one broker-position snapshot rather than a new buy.
These figures describe the captured broker snapshot, not future marks.

## Strategy experiments

The earlier backtest already used broker net cash rather than the broken
requested-notional P/L fields. Re-running it does not transform the strategy
into a profitable one. The follow-up joins all 95 historical episodes to the
reconciled broker book, retaining the original candle-data cutoff to avoid
using partially captured daily bars as subsequently completed bars.

Policy review selects on training only, uses a common mature cohort, purges
overlapping same-ticker holding windows, stresses modeled costs at 100/250bp,
and reports exact-window SPY comparisons only for next-session-open entries.
Day- and ticker-cluster uncertainty, missing-feature preservation and small
per-strategy sample sizes remain explicit. Previously inspected holdouts and
daily candles cannot establish live intraday ratchet execution or an optimal
strategy. No live strategy modification is authorized automatically.

The corrected review's best training-selected Core candidate was next-open
ten-session time exit: 17 training episodes and eight later test episodes.
Training P/L after 100bp stress was -$0.49; later test P/L was +$2.01, but the
clustered advantage intervals cross zero. Day-2's one-session exit showed
training gains on eight independent episodes with no later test cohort.
Neither supports a live promotion. Registry entries are SHADOW_ONLY research
proposals, not live timing, sizing, score or exit changes.

## Source contracts

- https://public.com/api/docs/resources/account-details/get-history
- https://public.com/api/docs/additional-info/order-lifecycle
- https://public.com/api/docs/resources/order-placement/search-orders

History lacks order IDs, order/search availability is limited, and transaction
posting can lag fills. Retained provenance and unmatched classifications are
therefore essential; an HTTP success alone is not reconciliation proof.
