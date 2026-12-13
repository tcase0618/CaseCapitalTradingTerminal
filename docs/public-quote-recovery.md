# Public quote recovery and rehearsal

## Evidence, December 12, 2026 Eastern

Read-only probes compared SDK 0.1.22, raw REST, normalized REST and no-cache
single-symbol REST requests. All returned identical old bid/ask timestamps,
including SPY and NVDA. HTTP responses were current and explicitly non-cacheable.
Most bid/ask times were December 11 at 04:00 Eastern. This locates the observed
staleness in Public's returned data, not the terminal's normalizer or local cache.
It does not establish whether the vendor cause is session coverage, entitlement
or a backend problem. The market was closed during the probe.

The documented quotes endpoint has no force-fresh or session/feed parameter.
Last trades, bars, HTTP Date and response-receipt timestamps are not substitutes
for fresh executable bid/ask data. Vendor recovery remains unverified.

## Terminal repairs

- Public-only bounded batch recovery retries unresolved symbols, at most three
  attempts, with per-request timeout and configurable bounded backoff.
- Pre-scan freshness and actual entry quote acquisition share this recovery.
- Removed retired Alpaca diagnostic requests from this recovery path.
- Preserve provider timestamps and record transport/receipt separately.
- Actual side timestamps override a derived timestamp; missing one side remains
  unverifiable. Explicit provider failure cannot authorize an order.
- Reports distinguish stale provider data, missing timestamps and invalid or
  wide markets. No freshness/spread threshold or ratchet rule was loosened.

### Follow-up verification

A newly minted token still returned the same old equity quotes. The configured
account matched an authorized CASH account with BUY_AND_SELL permissions.
A BTC control returned a current last-trade timestamp but missing side times;
that is evidence the entire API transport is not frozen, not equity NBBO proof.

Read-only hypothetical preflights (validateOrder=false, no placement) exposed
two real broker restrictions: code 145 rejects conditional stops under the
account's lit-exchange routing preference, and code 141 rejects overnight
STOP_LIMIT orders because extended sessions allow limit orders only. A limit
preflight also referenced a different market price from the stale quote.
Preflight price hints are not executable quotes and cannot bypass freshness.

Stop/ratchet logic remains enabled, but monitored floors must not be described
as broker-accepted resting stops. Resolving the routing preference requires
the account's supported settings flow or broker assistance. No undocumented
settings endpoint is used and no preference was changed by this work.

The final pre-submit quote check now uses the same bounded retry path as the
initial check. Both missing Public side timestamps cannot fall back to a fresh
last-trade timestamp. Scheduled scans now use the installed XNYS exchange
calendar rather than depend on retired Alpaca credentials or network access.
Weekend/holiday behavior is preserved; the calendar does not start new scans
or change the authorized pilot window. Stops, floors and ratchets are unchanged.

## Rehearsal boundaries

The offline lifecycle fixture uses the read-only account snapshot as initial
conditions: equity $64.03, cash $58.37, one SAIL holding, zero open orders.
No actual account identifier or secret is saved in the fixture report. The SAIL
valuation itself has an old timestamp; this does not validate its current price
or protection. Opening history entries inside the fake broker are synthetic
accounting controls, not reconstructed broker fills.

Four strategies: Day-2 Continuation, Serial Runner, Supernova and Signal
Confluence. Each is tested separately through source evidence, merge, PM,
execution adapter, reconciliation, ratchet and protective exit. Mock transport
cannot reach the real broker. Both CORE and TWENTY_FOUR_HOURS routes are tested.

The 56 complete roundtrips cover observed peaks/floors of 6/5, 11/10, 21/20,
41/35, 101/95, 201/195 and 0/-10 percent. Fills are simulated, with assumed
$0.01 fees each side. These are mechanics tests, not expected investment returns.
Additional cases cover stale-then-fresh recovery, persistent staleness, the last
observed downtrend, percentage versus fixed sizing, unaffordable overnight
whole shares, deferred fractional exits and unfilled gap-through sell limits.

At a $6 budget, four entries require $24 before fees, versus $58.37 snapshot
cash. This arithmetic is not a fill forecast or authorization to spend margin.
The individual scenario suite is not a simultaneous four-position replay.

Still required for live eligibility: fresh two-sided quotes, current valid
discovery/first-sighting evidence, qualifying PM/regime state, verified symbol
session eligibility, sufficient cash and all existing checks. A stale response
must remain a rejection. Fractional overnight exit limitations and gaps can
prevent a ratchet floor from becoming a realized fill.

Validation: 1,502 tests passed, 17 skipped, 153 deselected and 126 subtests passed
using the offline network-blocking runner and actual-account snapshot inputs.
This does not verify real broker order acceptance or a production PostgreSQL
concurrency scenario. No real test orders were placed.
