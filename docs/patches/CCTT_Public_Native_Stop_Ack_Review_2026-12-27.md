# Public initial native-stop acknowledgement integrity — 2026-12-27
Review-only eleventh increment after consolidated J; no live orders, broker traffic, settings, main merge, VPS release or restart.

## Evidence
Public's [Place Order reference](https://public.com/api/docs/resources/order-placement/place-order) specifies a caller-generated UUID and asynchronous acknowledgement; that is not execution or proof of a working protective stop.

The previous initial-fill/rearm path accepted the returned orderId/id without comparing it to the original stop request. A wrong ID/side/instrument/type/price/quantity could become a managed protective order. Missing acknowledgement or uncertain placement was treated as broker rejection; a later changed floor could create another native stop or an emergency sell against the same holding. Different local owners could also each claim native protection on one broker quantity.

## Repair
- Before submission, conditionally persist the intended UUID, source entry, owner, symbol, quantity, stop/limit, session, time-in-force/expiry and locally configured account fingerprint (no raw account ID). Mark the same exit intent uncertain with an acknowledged conditional transition. No transport if either durability step fails.
- The acknowledgement must match the expected caller UUID and all supplied identity/economic aliases. Reject malformed, contradictory and explicit failure fields. A normal UUID-only acknowledgement is accepted; full broker working-order verification is still distinct.
- Preserve uncertainty on after-send timeout, missing, wrong, malformed or contradictory receipt, or ambiguous HTTP 400. Definite preflight/placement rejection can clear the exact marker and retain existing routing fallback. A failed acknowledgement write or failed intent/marker transition leaves the persisted uncertainty visible.
- Only an exact acknowledged receipt can release the initial submission marker. An unresolved holding cannot receive another native stop, emergency limit exit or discretionary rebalance sell; independent holdings still proceed. Duplicate local owners cannot each create a stop for the same broker holding. Saved protection and coverage report the unknown state even when prior monitor timestamps are fresh. A known breach remains visible.
- No auto-replay, auto-cancel, or auto-adoption of an unresolved native order. Account-bound direct reconciliation of a working, filled, partly filled or terminal unresolved stop remains a release blocker. Existing legacy cancel-before-rearm and stop replacement/retirement identity logic remain separate review areas. No ratchet thresholds, fractional eligibility, or existing Grade-A exit recovery changes.

## Verification
29 targeted cases, 25 failed/4 passed on the preceding baseline, then all passed. Actual in-memory HTTP placement tests cover foreign IDs and aliases, optional adverse symbol/side/type/quantity/price/session/open-close fields, error/contradictory verdict, missing/empty/malformed acknowledgement, timeout/ambiguous HTTP 400, definite rejection, valid compact and expanded acknowledgements, duplicate owner, durability failures before and after sending. Independently verified other holding receives its own protective stop. Changing a floor and observing a fresh breach does not send another sell on the unresolved holding. Separate saved-protection test ensures no false monitored green. Legacy fixture updated only to echo deterministic caller UUID and acknowledge write. Full controlled offline suite **2,896 passed, 14 skipped, 154 deselected, 126 subtests**, exit 0. No frontend changes/new frontend test claim. 202 prior paths verified; independent zero-fuzz replay 203 paths exactly equal. No historical loss attribution or current running VPS SHA verified.

## Exact review patch
- `CCTT_Public_Native_Stop_Ack_Integrity_after_Buy_TTL.patch`
- SHA256 `21007342a3db685763a5eb27f0e6e91355e1a6912c9cb0f39093de677019edad`
- Git blob `a18388e33f6a760ae90577f228ff87f0cffe025d`
- Immutable T-Dot patch commit `9e3bd71c00b184b2de69f5acc6d2e78051a59af8`
- Apply after `CCTT_Public_Buy_TTL_Cancel_Receipt_after_Poll.patch` (e8ed63f90d6cca080eb5c2e2dc5e553dd98574de), not directly to main.
- Main baseline e1912bf355d35ea90cb60c1aa492509fa64229f4 (Daily P&L V4 already present).

|Before blob|After blob|Path|
|---|---|---|
|18244a2c7c8f075cdc5aa93ac017a3185b406ec1|505d0414c958cde114c26471db20d386f7653eeb|backend/services/public_execution.py|
|a2d35700680c70c17ff32ae0ba5c228a27530e81|5a269046fcc782f4ad6357f7f7a9d375ef9b4976|backend/services/pm_rebalance.py|
|2731c2d26b562af12e7bb19ce90351331e3278fa|af9637568dd44935365a6659bdaa4b6ec5577c77|backend/services/saved_protection.py|
|6e701cad198e14fcade102eb2cac158ea530b947|1dbbf3d5c55a13e40b6cb047009f502b66e0809a|backend/tests/test_public_execution_helpers.py|
|new|4a347ec55f146b6b57196122f1a300d798f99cf6|backend/tests/test_public_native_stop_ack.py|
