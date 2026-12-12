# WATCH opportunity review

Historical PM records are not trades. This review counts raw WATCH decisions, unique symbols, and first ticker/primary-strategy episodes purged across ten exchange sessions. It reports identical 1/3/5/10-session windows from the next regular-session open after the recorded PM generation timestamp. Never use that day's earlier open as an achievable entry. Repeated labels and incidental strategy views are not separate approvals.

Prices are Public-only, read via historical endpoints and stored locally, not as historical archives on the VPS. Missing/unmatured bars remain unknown. Potential corporate-action or price-basis discontinuities are reported; large moves are not automatically called profitable signals. Suspicious observations remain in descriptive totals but cannot select threshold proposals. Independently verified split adjustment is still required before live inference.

Every opportunity uses a hypothetical $6 budget with 25/100/250-bp cost scenarios. Dollar totals are not actual P&L, available account capital or guaranteed missed profit. Portfolio cash contention, simultaneous cross-strategy positions and true limit-order fills are not simulated. Later known buys and already-held names are identified rather than called wholly missed positions. Returns on options-origin rows are for the underlying equities, not option contracts.

The optional daily prior-high ratchet scenario checks only previously established stops and gaps. It does not reproduce an intraday ratchet or prove actual sell fills. Plain horizon returns and this scenario must not be mislabeled as the live strategy's realized performance.

## Retuning protocol

Training ends before November 1, 2026; later entries are the test cohort. Ten-session windows crossing the boundary are purged. Candidate selection uses only training results. WATCH additions test 5/10-point score relaxation, with/without known positive five-session relative strength, at 1/3/5/10-session holds. They cannot bypass held-position, cash, portfolio, regime, risk or event restrictions. Support requires at least 20 profitable training observations; keeping WATCH is the zero-incremental-P&L alternative. Do not choose the least-bad losing change.

Approved-entry reductions separately test relative strength and 5%/10% chase sensitivity, accounting for missed winners as well as avoided losers. Unknown features retain the original approval in this research comparison. Historical profile thresholds may differ from actual custom rules; legacy PM WATCH text does not establish exactly which admission condition failed.

Later evaluation includes 100/250-bp stress, entry-day/ticker clustered confidence intervals and sample/diversity checks. No retrospective result can automatically mutate live rules: snapshot provenance, corporate actions, execution realism, capital contention and independent forward evidence remain prerequisites. Historical Day-2 labels predate sequence validation and are not evidence of the corrected classifier's edge.

## Runtime boundaries

The PM change corrects explanation text only: score, risk/reward and signal insufficiency are named separately. It does not change action, allocation, target, stop or thresholds. A differential replay of 24,803 stored rows confirmed identical non-explanation output.

An account-scoped research review is exposed through authenticated GET `/api/portfolio_manager/watch-review/status`. Research-only selected policies can be frozen on new shadow observations; decisions use already-available features before the hypothetical entry. No policy is applied retroactively or imported by execution. Unknown inputs remain explicitly unverifiable, never a live gate. Existing all-signal shadow enrollment and its hourly worker carry these virtual comparisons; no broker fills are required. The fill-only Core/Day-2 study remains separate and unchanged.

Forward scorecards use per-opportunity returns, keeping rejected opportunities as cash rather than inflating the win rate by reporting only survivors. No automatic promotion or learning-weight change exists in this path.
