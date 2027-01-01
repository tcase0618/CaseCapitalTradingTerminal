# J165 — Pharma packet fault isolation (review only)

Apply after exact J164 integrated source (1049 files, SHA-256 5d750a5069e49ee45cc0e92e89edea86c5f3701b37041d5cb0c915edcbe394d8). Patch: CCTT_J165_Pharma_Packet_Fault_REVIEW_ONLY.patch, immutable commit 23f0a49bea17e7f39adc18a0e3588aee182d2b50, blob 456304ef8e17a666789069d90b31d775208146f6, SHA-256 d354bda5bd5da1a3d620e77892be1523a9dbdaaa3d3df3c24f46101bdce9b0d4. Independent patch replay matches exact tested 1051-file manifest, SHA-256 3d03cf70fc222208e00985152055975d9dab33d4f5398201e165cdad69a378c4.

## Reproduced and corrected
Malformed or failed calendar/shock packets could crash final cycle counts or the consolidated Telegram digest, inflate totals, count malformed rows as valid, or show failed source as zero. The candidate ledger could admit a prefix of a failed/malformed calendar. A null scheduled calendar could be interpreted as a request to fetch a different generation. Shared validation now isolates the invalid source while preserving raw packets and unrelated observations; attached invalid envelopes do not trigger replacement reads. Calendar source status and shock status distinguish failure/malformed from observed list shape. Shock counts observe the producer's 50-row truncation; contradictory totals and hot counts are unknown rather than zero. No provider calls, thresholds, scoring, PM rules, execution or order changes. Valid legacy retained calendar lists accepted; genuine zero and capped shock observations preserved.

## Gates
- Augmented J164: 38 failed, 1 passed (including two positive controls requiring newly explicit status).
- J165: all 39 new cases pass in full offline regression. Backend **6040 passed, 16 skipped, 157 deselected, 128 subtests passed**, 150.00 s. Related initial subset 61 pass.
- Frontend source unchanged, inherited J162's 1681/1681 tests and optimized build; no new browser timing, real PostgreSQL run, production scan timing, deployment or orders.
- Evidence archive CCTT_J165_Regression_Evidence_2027-01-01.zip; SHA-256 518e7b09c9ea5a64e95d17ed54079a0057dd564559fa879d73da45990638abd8; full backend log SHA-256 54014851b5c3666371772bcf60ac0254235458d456f6eaa78b861834259cbf05.
- T-Dot is review documentation only. Main unchanged. Do not deploy from this patch bundle without integrated review and separate live-release verification.
