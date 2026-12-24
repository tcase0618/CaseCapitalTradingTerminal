# Exact-main integration review — December 24, 2026

**Review only; not a production release candidate.**

GitHub main is now `e1912bf355d35ea90cb60c1aa492509fa64229f4` (Daily P&L V4 already applied). The remote deployment branch `codex/desktop-checkpoint` was last verified at `2f1d7981c367a119184c48b1330cdd2105232189`; running VPS SHA and current broker protection are unverified.

The preceding [v6 manifest](CCTT_Exact_2f1d798_Combined_Review_2026-12-24_v6.md) defines the ordered artifacts and hashes. **For a review checkout of the new exact main, skip artifact 1; apply artifacts 2–13 in their listed order only.** All twelve passed `git apply --check` and applied without conflict on a reconstructed clean archive whose eleven changed blobs matched the exact GitHub main individually. No live settings or orders were accessed or modified.

Full offline suite: **1,967 passed, 14 skipped, 154 deselected, 3 strict expected failures, 126 subtests passed.** The prior identical frontend source had 243 test passes and a successful production build; no additional frontend source changes. The combined database concurrency and production broker behavior are not verified.

The three direct protective reconciliation failures are unresolved:
- missing authoritative average fill price must not fall back to order limit or credit estimated realized proceeds;
- an earlier portfolio snapshot must not overwrite a later confirmed partial fill;
- impossible cumulative fills beyond the requested quantity must not close the ledger or credit proceeds.

Receipt replay checks using anonymized shapes independently confirmed that actual cumulative-average fields and requested limits can differ and repeated terminal receipts must be idempotent. Intermediate cumulative partial states are hypothetical test inputs, not observed polling sessions. No raw account or trade data is included here. Retained snapshots did not prove account binding, post-poll completeness or actual intermediate ordering, so no direct protective update was enabled; the offline candidate emits no write or order authority. The open issues remain strict expected failures, not passing regressions.

**Next review gate:** durable account/lot/order identity from the original intent and receipt, complete account-bound post-receipt position and order evidence, atomic update and same-position import/retry integration; retain posted cash as financial authority. Validate partial, cancel, duplicate, overfill, missing average and restart cases. Keep whole-share native protection separate from valid fractional/terminal-monitored protection. No blanket entry shutdown, no live order submission, and no deployment instruction.