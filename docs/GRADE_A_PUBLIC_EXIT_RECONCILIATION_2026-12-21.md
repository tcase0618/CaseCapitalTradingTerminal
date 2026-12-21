# Grade A: Public emergency exit reconciliation
Approved for review December 21, 2026. **No deployment, live orders or broker credentials used.**

Main baseline: `2f1d7981c367a119184c48b1330cdd2105232189`. That exact checkout has an independently prepared and tested main-specific patch. T-Dot baseline: `9e4815e9cde8628902a8c25e0155ed49ffc0d274`. Branches had divergent ancestry. This port preserves T-Dot's stricter validated placement, quote/session checks, per-position ratchet monotonicity, and other earlier changes; it is not a blind merge of main.

## Recovery contract
- Persist the exact original Public order UUID, body and account fingerprint before any emergency exit dispatch. If the local receipt cannot be stored, no order dispatch.
- Timeout, transport failure and broker response with ambiguous outcome leave the original intent locked. Wrapped upstream HTTP 400, 429 and 5xx are not treated as definite rejection.
- Use broker order lookup, a valid same-account portfolio snapshot, nontruncated recent order search, verified unchanged position size, no competing order, fresh bid not below original limit, and same session to admit at most one immediate identical-body retry (10–120 seconds). Apply T-Dot account/instrument/validated preflight and quote/session dispatch checks again. The broker's documented same-account UUID deduplication, not a missing order alone, prevents a second execution of the original request. Acknowledgment is not fill verification.
- Never create a new UUID based only on a 404 or expired local timeout. Older unknowns without original payload, expired recovery windows, missing evidence and ambiguous portfolio status stay visibly blocked for operator reconciliation.
- For terminal broker orders, match actual ID/symbol/SELL and cumulative quantity with reconciled broker holdings before releasing the intent. Persist the receipt before releasing; if local intent release is interrupted, finish it idempotently next pass, including closed rows. Confirmed canceled/expired partial exits can continue for verified remaining quantity. On T-Dot recovered rejected orders retain operator review. Definite synchronous rejection / preflight failures use bounded 60/120/240-second retry with fresh account order/position checks. No infinite retry.
- Known unresolved/blocked exits make monitor unhealthy, not protected. Existing independent order/risk/PM guards remain in force.

Documentation: [Public Place order](https://public.com/api/docs/resources/order-placement/place-order) (same UUID, identical body), [portfolio](https://public.com/api/docs/resources/account-details/get-account-portfolio-v2), [order history](https://public.com/api/docs/resources/order-placement/search-orders). A 404 alone cannot establish broker non-submission; order search is limited to 500 recent results.

Test coverage: deterministic fake account/quotes/ledger, mocked HTTP only; no real broker lifecycle, PostgreSQL or production VPS verified. Verify deployment identity and actual broker-side coverage separately before allowing live execution.
