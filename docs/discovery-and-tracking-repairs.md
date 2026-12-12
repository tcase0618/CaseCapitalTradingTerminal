# Discovery and research tracking repair

## Boundary

PM thresholds, scoring formulas, allocations, portfolio constraints, execution
gates, broker routing and exit rules are unchanged. Supplying verified discovery
inputs can change candidate classifications and the docket presented to PM.
Research-only Earnings, SEC, dilution and Pharma/Core-overlap remain read-only.
No full scan or order is required for deployment verification.

## Discovery inputs

`discovery_evidence` collects Public-only completed daily bars and, when requested,
completed regular-session minute bars. Collection is bounded to 20 seconds per
batch, uses four workers, and reports missing/budget-expired input explicitly.
It caches one compact derived daily packet per ticker/session, not candle archives.

Twenty completed session highs can supply an existing `prior_high` target input
only above the recorded candidate mark. No arbitrary percentage uplift was added
for Confluence or Pharma. Missing/review-flagged structure remains unavailable.
Prior runner events carry dates and the explicit >=20% completed-close-move
definition. Relative-volume-only Serial labels remain identified as proxies.

Red-to-Green requires an observed red phase followed by a later completed-minute
close above the session open, plus the existing structure/momentum evidence.
Missing opening bars, minute gaps, duplicates, incomplete bars, stale marks and
failed current reclaims cannot certify the setup. This is a discovery correction,
not a change to the PM's entry threshold or an automatic buy authorization.

Pharma consumes this cycle's enriched result when provided, refreshes missing
marks from Public, and obtains the same completed-history target evidence.
Its Core-overlap reader can match actual calendar tickers instead of relying
only on a PHARMA/PDUFA word match; overlap remains evidence-only.

## Attribution

Execution-funnel identity prefers an explicitly approved independent entry
strategy. Funnel and Public trade metadata preserve secondary views, source
ids and per-strategy approvals. Secondary labels are not credited as separate
fills or permitted to override the existing entry authority.

## Grading

The daily ledger selects only due horizons and rotates last-attempt order across
the full due set, processing bounded batches. A pending 90-session observation
cannot consume the fixed front 2,000 repeatedly. Immutable observation grading
also rotates past failed/immature records. Both use Public-only exact-date closes.

Original entry marks are never replaced with a daily close. Compound identity
includes ticker, date and screener. Conditional updates avoid overwriting a
return already populated concurrently. Missing prices, duplicated history dates
and suspicious price bases remain unavailable/review-required, not zero returns.
These coarse continuity checks are not corporate-action adjustment certification.
Ledger horizon returns are gross underlying-stock returns. The opportunity study
applies its own explicit modeled cost haircut; neither is realized broker P&L.
Due-record selection streams compact projections and retains a bounded working
set rather than materializing tens of thousands of full raw-source packets.
The scheduler reads a direct `pnl_return_refresh` status packet. It no longer
uses an unsupported case-insensitive regex query over the full activity log.

New immutable records retain quote timestamps (including price_timestamp), zero
age readings, technical evidence and source provenance. Historical labels and
unrecorded execution reasons are not rewritten into new facts.

## Research ingestion health

An hourly weekday SEC research job restores a scheduled refresh of the filings
store with standalone Telegram disabled. Empty/error fetches do not claim
success. FDA calendar refresh distinguishes fallback sources and attempt/success
timestamps; an empty expired cache cannot be kept fresh just by reading it.
External provider failures remain reported; code cannot guarantee source availability.

## Historical opportunity study

`research.discovery_strategy_outcomes.analyze` measures first retained
ticker/strategy sightings, keeping recorded-mark and next-open baselines separate.
It reports 1/3/5/10-session close outcomes, missing maturity, and price-basis flags.
It does not replay ratchets or pretend that a historical close was a limit fill.
Aggregate raw scan-mark returns can be badly distorted by adjusted-price/raw-mark
discrepancies; unflagged sensitivity and same-series next-open results must be
read alongside coverage and individual dates. The inspected sample is not an
untouched holdout and does not authorize live retuning.
Each return horizon uses its own price-basis review window; a later discontinuity
cannot silently exclude an earlier holding-period result.

No historical minute archive is downloaded to or retained on the VPS.
