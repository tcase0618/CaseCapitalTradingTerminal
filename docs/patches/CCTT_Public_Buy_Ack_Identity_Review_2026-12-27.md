# Public PM BUY submission acknowledgement — Dec 27 2026 offline review

Apply only after consolidated J and seven incremental review patches, ending with Public preflight `251e826cb0e9cd89821dff601394c04b9a664a0a`. [Public place-order documentation](https://public.com/api/docs/resources/order-placement/place-order) establishes that the caller generates the UUID, it is the deduplication key, and the returned ID is a submission acknowledgement rather than execution confirmation.

## Evidence
In eight actual PM-to-fake-HTTP cases the request was sent to the fake broker, but the terminal falsely credited a successful submission from wrong UUID, conflicting ID aliases, boolean ID, SELL side, foreign instrument, contradictory outcome, error envelope, or conflicting status fields. The corrected code accepts the exact expected UUID only (equivalent UUID casing allowed) and checks optional contrary evidence. Valid normal acknowledgements still create one PENDING ledger row, not a fill. All twelve uncertain response cases (eight above plus missing/empty/malformed response and simulated read timeout) retain one original fake submission, zero falsely attributed rows, and a durable placement_unknown intent with expected ID. No automatic resend. Same-cycle repeated attempt and direct different-ID claim for the same symbol are blocked by existing reconciliation-required intent scope, even with simulated temporarily invisible orders.

A separate two-name mocked portfolio run demonstrated that an unknown acknowledgement left the stale local budget available for subsequent orders: with $6 available, the old loop reached both names (and a repeated row when the persistent intent store was mocked). With $6, corrected reserves the uncertain $6 and sends no second order; with $12 the other eligible $6 name can still pass. The reservation is local to the cycle, not an account-wide freeze. A timeout is also treated as unknown, not proof of rejection. No new provider requests, no new order authority, no account or session threshold change, no cancel or retry logic added.

Existing unknown BUY intents can still need explicit exact-order reconciliation. This review does not automatically adopt a fill, clear a historical intent, or infer broker state; next audit covers how the already-read order history can be bound safely. Historical unknown-ID records and live loss attribution remain unverified.

## Verification
16 new regression cases (prior 14 failed / 2 passed); full corrected 2,807 backend passed, 14 skipped, 154 deselected, 126 subtests passed, exit 0. Four existing mocked adapters returned fabricated non-Public IDs; changed solely to echo the deterministic request UUID. No existing assertion weakened. Prior 197 exact source/test hashes verified, 6 changed paths clean zero-fuzz replay byte-identical, unchanged prior hashes verified; frontend unchanged (J prior 603 frontend tests/build).

Patch `CCTT_Public_Buy_Ack_Identity_after_Preflight.patch`
Immutable commit `3be4ad5ca5154074b70cf67de199558a987a8de9`
Blob `f8ebcbb53605e9c67d96e9944b05378cdf1ebee6`
SHA256 `7b3f52b42ef97cba00cc7d8f85f7f6635fe9940125065bcb53ca955354cb8322`

| Prior | Result | Path |
|---|---|---|
|43759e5bd15f16efd15517792d55ba164ad9cb45|064b337075ccb4b8d470b747a4a2042df6e8f113|backend/services/public_execution.py|
|new|8ce6874b7b4d1be396677e7b945174235f985338|backend/tests/test_public_buy_ack_identity.py|
|7c4029528024f6bc130250f1d085aaf3dd60f535|416f31441cdc7b426dc8b8df403a3718638f9734|backend/tests/test_day2_sequence_and_attribution.py|
|17bd55ba542af3a979d01ee15d17fa90ab7bd8e4|2bc61b012e29268b81d52912bc1bd29e40bb5aaa|backend/tests/test_public_halt_receipt.py|
|be16ac756215b3f6c3577da8414ecf2e9988b4fa|77da6bdf21ab2435633b405c6c57f549a0bf2048|backend/tests/test_public_execution_helpers.py|
|4d9acba5ce18b46a42a3c8dc458ed51f195183ea|d33751913a34af9dbedfa39dbee6a12fe62560a5|backend/tests/test_rebound_entry_policy.py|

No production requests or live orders, settings, deploy, restart or main merge. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 remains unchanged. Zenbook offline, live SHA unverified.
