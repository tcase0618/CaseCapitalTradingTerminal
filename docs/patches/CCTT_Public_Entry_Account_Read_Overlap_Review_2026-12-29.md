# J69 — Public entry account-read overlap (Stage 7)
Review only, apply after J68. No live requests, orders, deployment or settings changes.

## Repair
After existing reconciliation/health and global risk gate, portfolio and account permission reads previously waited serially although the account is configured independently. Start exactly two tasks on the existing REST client, await portfolio first then accounts to retain exception precedence, cancel/drain both before leaving the client on failure or cancellation. Only then evaluate the original account and cash guards; halt feed remains after them. Positions, pending orders, quote/final-price validation, protective stop, buying power, order claims, broker preflight and placement remain unchanged. No concurrent buy orders. The actual shared REST pacer is unchanged.

Concurrent reads exposed a duplicate expired-token refresh in the same client: two mocked 401s generated two refreshes because the old rejection was not bound to its actual token. Capture the token used in each request; under the existing refresh lock, skip a second refresh only when this same client already has a different token. Preserve existing runtime cache behavior and retry budget; no credential logging, new credentials or provider calls.

## Before/after (offline)
5 pairs, same 250ms synthetic portfolio/account responses. Actual PublicAPIClient MockTransport phase median 503.690 → 373.885ms (25.8% less), two GETs both; actual pacer after gaps 121.043–123.887ms. Before [502.671,503.638,504.377,503.690,505.496], after [372.275,373.885,374.351,375.493,372.449].
Separate whole entry-function fixture two hypothetical approvals: median 659.308→403.514ms (38.8% lower), same two mock submissions, claims and durable writes/order. Before [835.644,659.308,631.357,693.899,633.582], after [379.387,379.722,475.881,409.057,403.514]. Different fixture from real REST pacer; not additive. No live scan/fill time measured. Concurrent 401 mock refresh count 2→1, both receipts succeed. Denied account, missing cash, global deny, portfolio/account errors and cancellation make no quote/order claims; halt feed not called on those failures.

## Validation
Initial 4 baseline failures/3 passes, 7 after; added two tests for both-error precedence and global gate. 89 focused, 4253 full backend passed,15 skipped,154 deselected,126 subtests; compile and independently replayed exact patch. Frontend unchanged (755 prior). No live claim. Full scan-to-fill before/after unknown.
The Accountant shared-client optimization remains deferred: each ticker has independent cookies/auth/readiness and default environment transport settings; no shared state until isolation can be demonstrated.

## Identity
Patch SHA256 1226b56605942089ba7957749cbc418e15eefb6cef1c748d24a6eb65eace76fd blob eecff9fda13fc3f7d274d7fe89ddd3c90b8c795e immutable d23eb1c4873ec1a0d7c9a240afa0876fbe1ef56f.
287 cumulative paths SHA256 4c3a28eaa80e4bd0331f84d95e2111c050b8b238827971752454b38b78195f0b; 792 exact filtered sources SHA256 0a43bae086937dac8b2ce2d424832e9abc26f7d040c70a945b7d6e564ffc2ece.
