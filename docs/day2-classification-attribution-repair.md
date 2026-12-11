# Day-2 sequence and entry attribution repair

## Classification contract

The old classifier assigned DAY2_CONTINUATION to any momentum candidate with
volume or rotation. It never verified a prior-session run. New classifications
carry `day2-sequence-v1` and require:

1. Exact adjacent NYSE sessions, including weekends, holidays and early closes.
2. Completed Public daily bars for Day 1 and its preceding baseline session.
3. Day-1 close-to-close gain at least 10%, with its close at least 70% up the
   day's range. These are explicit setup definitions, not optimized parameters
   or a claim of validated profitability.
4. A provider-timestamped continuation-session mark at or above Day-1 close.
5. The existing current momentum plus volume-or-rotation evidence.

The continuation window begins at 20:00 ET on the calendar evening before the
target session. Known unadjusted corporate-action flags exclude confirmation;
this does not establish complete historical corporate-action coverage.
Incomplete, duplicate, invalid or unavailable bars cannot confirm Day-2.
Missing calendar/history marks only Day-2 unverified; other Lottery lanes are
still evaluated with their existing scores. Persisted old strategy-fit labels
are recomputed instead of trusted.

Public history is fetched for potential Day-2 candidates only, with three
concurrent requests and a five-second per-call deadline. A compact, per-ticker
cache keeps the exact two completed session bars, not raw historical archives.
It is not an execution-quote cache. Failed requests do not reuse another
session's history or substitute another provider.

## Entry authority versus overlapping evidence

PM merge preserves a private copy of each source's original entry inputs.
When Day-2 overlaps another strategy, PM evaluates those inputs separately
using the existing mode, thresholds, regime and sizing code. It does not use
the merged maximum score, union of signals or another lane's target to justify
the alternative.

An independently approved, PM-routable Core/Lottery/Pharma equity thesis can
be selected as the entry strategy. Its own stop, target, score, signals, sizing
and lifecycle replace the merged contract; the normal final book/account caps
still apply. Read-only sources, failed PM decisions and Options-only routes
cannot authorize a Public equity buy. A selected Core thesis stays Core for
execution attribution and PM sleeve prioritization.

All overlapping strategy views remain visible for research. Execution applies
the Day-2-specific gate to the validated selected thesis, not every incidental
lane label. Legacy recommendations without an independently approved contract
retain the old fail-closed behavior. Day-2-only entries still require the
existing `LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED` flag and existing confirmation
checks. No flag is enabled by this repair.

The frozen entry packet records the selected strategy, independent approvals
and Day-2 sequence evidence. Candidate episode records preserve the sequence
version/evidence too. Historical performance rows are not rewritten as if
they had used this definition.

## Tests and verification boundary

- Backend: 1,204 passed, 17 skipped, 153 deselected; 126 subtests passed.
- New tests exercise real source-row construction, merge, PM evaluation and
  stubbed execution, including successful independent strategy routing.
- Stale quote, halt, insufficient cash, reconciliation and kill-switch cases
  still submit no order. Source order, Core overlap, weak alternatives,
  read-only labels, options routing, invalid metadata, missing history,
  exact-session cache reuse and provider/calendar failures are covered.
- Compilation and diff checks passed. No real broker test orders are used
  for deployment verification.

Unchanged: broker routing, options research-only settings, quote freshness,
cash checks, halt checks, stop/ratchet algorithms and global execution gates.
An independent non-Day-2 authorization is not a guarantee of a fill.

## Historical Day-2 performance read on December 11, 2026

These records used the old broad classification; they are not results for the
corrected classifier.

| Population | Wins | Losses | Unmeasured | Win rate |
| --- | ---: | ---: | ---: | ---: |
| Daily signal ledger, 7-day return | 30 | 57 | 1,322 | 34.48% |
| Daily signal ledger, 30-day return | 11 | 42 | 1,356 | 20.75% |
| Daily signal ledger, 90-day return | 0 | 0 | 1,409 | unavailable |
| Public filled-trade reconstruction | 3 | 6 | 1 cancelled/unpriced record | 33.33% |

Daily signals comprise 1,409 ticker/date rows across 510 tickers from September
9 through December 11. Repeated overlapping ticker episodes are not independent
trades. The 7/30-day return series has extreme positive outliers, making the
unvalidated mean unsuitable as an alpha estimate. New shadow-lab Day-2 records
numbered 39 with zero matured outcomes at the time of the read.

The stored Public trade ledger reports 1 win and 8 losses with one unmeasured
record, but at least two whole-share trades used requested notional rather
than actual filled cost. For example, SDEV filled one share at $4.50 and net
sell proceeds were $4.97; comparing against a requested $6 wrongly records a
$1.03 loss instead of a $0.47 gain. BKYI has the same cost-basis problem.

Reconstruction uses stored filled average price times filled quantity as entry
cost, and recorded net proceeds when available, otherwise recorded exit price
times quantity. This produces 3 wins/6 losses and approximately -$2.96, before
any entry fees absent from the stored evidence. It is not an independently
re-fetched broker-account reconciliation. Several records also have suspect
near-zero holding timestamps, and the Lottery ticket ledger disagrees with
the trade ledger. Do not claim a clean realized strategy win rate or silently
repair historical accounting from these incomplete records. That accounting
repair remains separate from the requested classifier/attribution change.
