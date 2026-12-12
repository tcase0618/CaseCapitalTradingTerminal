# Equity strategy case studies and forward research

All registered non-options equity discovery lanes receive separate case-study
metrics, including zero-sample lanes. Core is included; Earnings, SEC, dilution
and overlap remain research-only. No live promotion or execution rule changes.

Historical study: first retained ticker/strategy sighting, hypothetical next
regular open, 1/3/5/10-session closing exits, fixed $6 independent budgets,
25/100/250-bp cost scenarios and exactly matched SPY windows. This population is
not the prior pooled 105 first-PM-alert rebound cohort. Cross-strategy overlap
means dollars cannot be added into a funded portfolio return.

Each lane includes wins/losses, median/mean, net dollars, matched benchmark,
biggest-winner removal, earlier/later partitions and first-rebound diagnostics.
The fixed rebound recipe uses strategy-first sighting, prior five completed
sessions <=-10%, and recorded mark >=5% above prior close. Unknown inputs do
not qualify. Native strategy labels are not rewritten as rebound labels.
Historical Day-2 labels are retained observations, not retrospectively certified
Day-2 continuation sequences. Daily close exits do not replay live exit rules.

Holding-period candidates can be selected on earlier training only with explicit
support and cost stress. None is automatically adopted. Reused historical
exploration and incomplete corporate-action certification remain limitations.
The 95%-of-final-peak dollar scenario is hindsight-only, not a ratchet or 5%
trailing-stop replay. Missing minute histories are not synthesized from daily highs.

Runtime implementation:

- Immutable strategy observations receive the versioned cohort protocol.
- A seeded research first-sighting registry prevents calling already-known
  stocks new merely because the protocol was installed today. Seed coverage is
  retained Core/specialist history, not a delisting-inclusive market census.
- Daily research evidence includes prior close and five/twenty-session returns.
- The existing post-execution shadow lab also captures discovery candidates
  omitted from PM, including read-only sources, while excluding options-origin
  discovery from this new capture. It never grants order authority.
- Forward features are frozen at enrollment before the hypothetical next-open
  entry. Historical features reconstructed after a scan are not asserted to
  have been available earlier than that enrollment.
- Forward first-rebound and full-cohort scorecards are separate by strategy and
  horizon; they use the existing common ten-session maturity/overlap policy.
- Failed, absent or truncated capture is explicitly reported. Three-second
  post-execution capture budgets and existing bounded off-path provider work
  protect the trading/position-monitor path.
- `GET /api/portfolio_manager/strategy-cohorts/status` reads the persisted
  historical review and forward scorecards without running providers on a read.

No PM action/sizing/score threshold, portfolio constraint, broker routing, entry
gate, limit-order policy, stop, ratchet or learning weight changes. Existing
forward experiments and their modes are not promoted by this module.
