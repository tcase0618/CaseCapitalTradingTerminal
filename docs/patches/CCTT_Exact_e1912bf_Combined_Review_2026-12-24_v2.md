# Case Capital Trading Terminal — exact-main offline release review, 2026-12-24

**Review only. Not a production release or permission to submit orders.** This replaces the earlier manifest based on 2f1d798 for the combined review. Actual hosted process verification, current broker account continuity, and replacement-order reconciliation are outstanding.

## Source and review identity

- Main base: `e1912bf355d35ea90cb60c1aa492509fa64229f4`. Daily P&L V4 is already present; do NOT apply V4 again.
- Reported running release / GitHub deployment checkpoint: `2f1d7981c367a119184c48b1330cdd2105232189`. This is not an independently verified current VPS SHA.
- Review artifact source: T-Dot `b9deefb2d26b40f5caf68b8bc39b0f37e92bc2fb`.
- Thirty ordered artifacts. All 30 GitHub blob identities matched verified local hashes. Rebuilt the first 15 from exact main; artifacts 16–30 each apply cleanly to the previously verified stack and all changed files match their tested candidates. Use the ordered artifacts below, not the older 15-artifact consolidated alternative.
- Integrated exit tests: three former strict xfail regressions now pass; stale pre-poll quantity cannot overwrite receipt progress or release an unresolved emergency intent, and legacy partial-phase residual quantity and execution price calculation are covered. Still no claim of actual live-account reconciliation or profitable strategy.

## Exact ordered artifact ledger

All files are in `docs/patches/` at the immutable review source above. SHA256 ensures file integrity; Git blob is separately verified.

| Order | File | SHA256 | Git blob |
|---:|---|---|---|
| 1 | `CCTT_PM_Entry_Repair_exact_2f1d798_review.patch` | `616152c0313e78ab77b93540ae7a9f578d170544e19ae665a64c4fb20ccbf496` | `29dbb9a769d755515d3161d5b52c2ec8da7206a2` |
| 2 | `CCTT_Strategy_Source_Integrity_exact_2f1d798_review.patch` | `1e47cd9108d11a30de60a8088ec5ab7b7e56f13f013b340d640363a5f6fe2e51` | `c087527007dfefbaf59ed9e37ec7825dd04813e8` |
| 3 | `CCTT_PM_Direction_Integrity_exact_2f1d798_review.patch` | `34090e2cd5d85e779c4bc8142d12b6f398c9626eff7f7bbb1bc50b77ff1d8fb0` | `7a26f5cac16df61d0aa287c4c71b0272ec646ee8` |
| 4 | `CCTT_Lottery_Risk_Evidence_exact_2f1d798_review.patch` | `6cae0ea8f42d19b3b79140f98f2c2eba2348ac1ded11a2aee52bd6cae2f20bd9` | `96fb28b6fcaf8758b96f1e37e88a49b2bfbb6e28` |
| 5 | `CCTT_Grade_A_exit_reconciliation_main_2f1d798_v4.patch` | `d8aecaceb55935b3bcebad03046482f63bd3e1a632f02bf807a80c3606563012` | `f83dedeec4496537606bd5b977547dad8c02ccd6` |
| 6 | `CCTT_Options_Lane_Source_exact_2f1d798_review.patch` | `86697ca1e695030b0720223a249e620e0a673488e331fcb84f22c2c255462638` | `ed43dfe41d259ad47f5e1e38d76280d10087dcbe` |
| 7 | `CCTT_Day2_Sequence_Evidence_exact_2f1d798_review.patch` | `eea1a38505d1a6bed55de73dfead5b388795888c41eabacc76e4f3aeb94be570` | `59cdccd04d6e3b0362ec1fd96aec584237d7c8de` |
| 8 | `CCTT_Ratchet_Closed_Lot_Evidence_exact_2f1d798_review.patch` | `74582f86a66a239983641a7a1568b41438dcb14af1993b5c9a09c28a40609d5e` | `de78495167415ccd23e09cf772756edde98c0281` |
| 9 | `CCTT_Public_Outcome_Evidence_exact_2f1d798_review.patch` | `33ed7c41857c64b11638ec2e2436ee7a434791a1cde380a8350e1ac8d3c65037` | `916a677ec6e0353191e3d01b07dcb8da30aefd3b` |
| 10 | `CCTT_Public_Posted_Exit_Price_exact_2f1d798_review.patch` | `df2a64107c72ddb3a53ae4673c1b9c083e430a617ee4d82e27070f6642530a75` | `d0d2d1bf95fd66adafeca119cc1e6da0e7797aef` |
| 11 | `CCTT_Public_Direct_Exit_Receipt_exact_2f1d798_offline_review.patch` | `3bdc280c162da93c4cd3cc504587a4e07c967332fd53453af71e86c5702eaae0` | `9209c09588f931781a5adbd0f9db3b1f3941f88a` |
| 12 | `CCTT_Public_Protective_Reconciliation_Plan_exact_2f1d798_offline_review.patch` | `75d44927f9705b207d5b261b768845c3b0f6cbf8199f9ba8160596ae64a25e8a` | `253c1fda268f7cc93f751613311cc5a2ab150934` |
| 13 | `CCTT_Daily_PnL_Account_Identity_exact_e1912bf_review.patch` | `d4246e47386b9810f9b7efb72506ff2a29915f075b527d3d1e78592b4d73ec68` | `0761345c54ca78a557357fb4dbdd34ac418f5912` |
| 14 | `CCTT_Shadow_Signal_Integrity_exact_e1912bf_review.patch` | `1b16858755656798a27fc585d028baec71016152bc3de1172113235e5fd4eaf2` | `e5c6ea4a8bf5bccc986f55baf5a20ca5adc64d7b` |
| 15 | `CCTT_Integrated_Exit_Receipt_Review_after_exact_e1912bf.patch` | `2e5f1b3ae824150af9335aa11cb60f4127384a5059fa79d35d1025682c7c1ee4` | `08ab0bbe61a07eac3cc778d4f05c1416372e9712` |
| 16 | `CCTT_Exit_Timestamp_Provenance_after_exact_e1912bf.patch` | `49762becf9506e77762d6d920a0543750c6af64f970dafbdd0725491e51e2b73` | `8afff53697afa0b62b45478fb1905c86a3ce8c52` |
| 17 | `CCTT_Government_Novelty_Provenance_after_exact_e1912bf.patch` | `74fe9e5a50851f2b2dca859ad4b6cc9a994b12952d83e64f87ffb148947516a9` | `bce9bb16bdaa7dcf4276a76bc3168b516abdfc36` |
| 18 | `CCTT_Contract_Surge_Comparability_after_exact_e1912bf.patch` | `f083d40dd4c1ef39fb6455f3b5a8c7f9561c51c10f8df8b5ca2eb4c02056e955` | `84ff4b10f1dc97813cc3af5ff0dc0ef4e18676f9` |
| 19 | `CCTT_Insider_Purchase_Source_after_exact_e1912bf.patch` | `d486ef7221bbd14ec44bc39c304abbc98fa49c65fd7c8c7fd94ad226e652b304` | `552fab5872a2589b235dc523eef47a6aef613051` |
| 20 | `CCTT_PM_Regime_Anchor_Evidence_after_exact_e1912bf.patch` | `a7193a789765bbe6deed0136229850e6b05e21183d8202db9f6b2dfc935d0742` | `7899cbada943196466dfccca15e9b30d19264087` |

| 21 | `CCTT_PM_Target_Basis_Evidence_after_exact_e1912bf.patch` | `efae8cc93901efcb89a49d09b6bec418034c033cd818b35732d42d5fbe8b25a5` | `8a4d1cf13f428ccf34f48db918fca8f9254c99ca` |

| 22 | `CCTT_Learning_Score_Basis_after_exact_e1912bf.patch` | `aae90f4e2d0c2cb4cba12bb5cfdf326c97663720514c67ce86689bb9e3cd7557` | `b60029ee0b5b58dd69ec56bf88333cf801b7eb7f` |

| 23 | `CCTT_Trade_Score_Basis_after_exact_e1912bf.patch` | `556ce64e5f081de25fd07b7fd816784177db358035027cbcfbad0083db822c79` | `11b69c8ce48fa836008a6c6f2b6af368e4d0e2cb` |

| 24 | `CCTT_Case_Confidence_Basis_after_exact_e1912bf.patch` | `8f5d38967fa360b33895e50fd6c67d0e93217c5c217285cb198f5b4e2af0ceea` | `9cdb1c42636a1c23198de55d54edf1a03a1102d1` |

| 25 | `CCTT_Public_Protection_Analytics_after_exact_e1912bf.patch` | `c32c0b0a17cb9b604d5a33912359e1ec71aab5c5d1fef36750e6df77ecc49e47` | `eacf6ffce70bbb5bd6cbc5539d9a2ffffc8aea4e` |

| 26 | `CCTT_Saved_Protection_Account_Evidence_after_exact_e1912bf.patch` | `b81fdc1515e6df9c43f90a76c5f55973d085901c469db51f0b9c011d5c423c3f` | `cbe49fd1eb3d54cec2bf4aae58f78ef814192d72` |

| 27 | `CCTT_Public_Portfolio_Membership_after_exact_e1912bf.patch` | `0deadbe398fd25db3bf6e9253dca643343e68ce6a6157ed4a586077adc490873` | `49c8f88933f9d5af5a894c6141b482c417c8fc7b` |
| 28 | `CCTT_Public_PM_Entry_Plan_Enforcement_after_exact_e1912bf.patch` | `4b06da4323ea625f0fc33e4c6bbc5970e2a990a172e834f7b8e07b54b41dd9be` | `9fc1edb27b97528fc485c37f5f626cf7f4b9b01f` |
| 29 | `CCTT_CommandCenter_Public_Risk_Identity_after_exact_e1912bf.patch` | `1db61e33a1615e866629e4bf53f1f690ee9f67e303c1eb9a726de0b8bbc8f852` | `f13603540c3f7d6aafe796f199835323f0e7bf72` |
| 30 | `CCTT_PM_Label_Qualification_Integrity_after_exact_e1912bf.patch` | `ca618e4e115854440e70b30cd0a8f6b7cd05b26c67ea96a5b4d520d16ac95448` | `6deea2ce0d54c7ced7ca029f0d753e2d8ae0d9a4` |

## Reconstruct an isolated review tree

Have a local authorized checkout that already contains both commits. The following is local-only preparation, not a push, restart, or deployment. Use an empty disposable directory. Abort on any mismatch or apply failure; never force conflicts, and never apply this to the VPS.

```bash
set -euo pipefail
BASE=e1912bf355d35ea90cb60c1aa492509fa64229f4
REVIEW=23ac75359e19ca43f9638e6ac93861016a4d9f76
REPO="$(git rev-parse --show-toplevel)"
WORK="$(mktemp -d)"
mkdir "$WORK/source" "$WORK/patches"
git archive "$BASE" | tar -xf - -C "$WORK/source"
PATCHES=(
  'CCTT_PM_Entry_Repair_exact_2f1d798_review.patch'
  'CCTT_Strategy_Source_Integrity_exact_2f1d798_review.patch'
  'CCTT_PM_Direction_Integrity_exact_2f1d798_review.patch'
  'CCTT_Lottery_Risk_Evidence_exact_2f1d798_review.patch'
  'CCTT_Grade_A_exit_reconciliation_main_2f1d798_v4.patch'
  'CCTT_Options_Lane_Source_exact_2f1d798_review.patch'
  'CCTT_Day2_Sequence_Evidence_exact_2f1d798_review.patch'
  'CCTT_Ratchet_Closed_Lot_Evidence_exact_2f1d798_review.patch'
  'CCTT_Public_Outcome_Evidence_exact_2f1d798_review.patch'
  'CCTT_Public_Posted_Exit_Price_exact_2f1d798_review.patch'
  'CCTT_Public_Direct_Exit_Receipt_exact_2f1d798_offline_review.patch'
  'CCTT_Public_Protective_Reconciliation_Plan_exact_2f1d798_offline_review.patch'
  'CCTT_Daily_PnL_Account_Identity_exact_e1912bf_review.patch'
  'CCTT_Shadow_Signal_Integrity_exact_e1912bf_review.patch'
  'CCTT_Integrated_Exit_Receipt_Review_after_exact_e1912bf.patch'
  'CCTT_Exit_Timestamp_Provenance_after_exact_e1912bf.patch'
  'CCTT_Government_Novelty_Provenance_after_exact_e1912bf.patch'
  'CCTT_Contract_Surge_Comparability_after_exact_e1912bf.patch'
  'CCTT_Insider_Purchase_Source_after_exact_e1912bf.patch'
  'CCTT_PM_Regime_Anchor_Evidence_after_exact_e1912bf.patch'
  'CCTT_PM_Target_Basis_Evidence_after_exact_e1912bf.patch'
  'CCTT_Learning_Score_Basis_after_exact_e1912bf.patch'
  'CCTT_Trade_Score_Basis_after_exact_e1912bf.patch'
  'CCTT_Case_Confidence_Basis_after_exact_e1912bf.patch'
  'CCTT_Public_Protection_Analytics_after_exact_e1912bf.patch'
  'CCTT_Saved_Protection_Account_Evidence_after_exact_e1912bf.patch'
  'CCTT_Public_Portfolio_Membership_after_exact_e1912bf.patch'
)
for p in "${PATCHES[@]}"; do
    git -C "$REPO" show "$REVIEW:docs/patches/$p" > "$WORK/patches/$p"
    # Compare sha256sum and git hash-object with the ordered ledger above.
    (cd "$WORK/source"; git apply --check "$WORK/patches/$p"; git apply "$WORK/patches/$p")
done
```

Run tests using the repository's approved offline environment; never configure broker credentials or live execution for this review. For reproducibility only, the controlled test-session fixture below freezes the implicit clock in three ordinary-session mock test files. This avoids the genuine Dec 24 early-close entry hold creating the same 93 calendar-dependent failures in both baseline and candidate. Explicit timestamp arguments and the separate holiday tests remain unchanged; runtime source and broker flags are not modified.

```python
# Offline test runner only. No runtime source or broker settings are changed.
import datetime as dt
import pytest
@pytest.fixture(autouse=True)
def controlled_session_for_ordinary_dispatch_fixtures(request, monkeypatch):
    if request.node.path.name not in {"test_rebound_lifecycle_dry.py", "test_public_api.py", "test_public_amount_fallback.py"}:
        return
    from services import public_sessions as s
    class SessionClock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return dt.datetime(2026,12,21,15,0,tzinfo=dt.timezone.utc).astimezone(tz) if tz else dt.datetime(2026,12,21,15,0)
    monkeypatch.setattr(s,"datetime",SessionClock)
```

Save the above as a separate test plugin `controlled_test_session.py` outside the runtime source. From the isolated source, run `PYTHONPATH=backend:<plugin-directory> ENABLE_TRADE_EXECUTION=false python -m pytest -q -p controlled_test_session` using a suitable installed test environment.

## Verification and release boundary

- Full combined offline run: 2,248 passed, 14 skipped, 154 deselected, 126 subtests passed; zero xfails. Artifact 16 added 20 passing provenance assertions/tests, including 14 delayed-poll receipt cases that failed against the prior stack. 269 frontend tests passed across 30 suites and the optimized production build compiled for the 29-artifact stack; #30 changes backend only.
- Six overlapping changes were resolved individually, retaining strict recovery-key receipt validation, account-binding/retry durability and conditional progress updates.
- Evidence still missing: independently bound current-account snapshot, actual original/replacement order disposition and working quantity, live post-poll confirmation, exact deployed-version preflight, and production approval. A 404 replacement lookup is ambiguous, not proof of rejection; fractional holdings may legitimately require monitored exits rather than broker-native stops.
- Older cross-collection phase ledger atomicity remains a separate review topic. Artifact 16 distinguishes broker fill times from polling/observation time, refuses missing or conflicting timing without invalidating known cash or share quantities, and leaves direct receipt hold-time learning unverified until posted accounting. Legacy poll timestamps are not trusted. No claim of actual giveback timing or live causality.
- Artifact 17 corrects the existing government NEW_WINNER source contract: prior recipient history includes sub-$5M awards, explicit complete-page status is required, exact recipient/award identity and dates must reconcile, and contradictory or missing evidence cannot assert novelty. The $5M current award threshold and discovery records remain. No additional provider requests, no proof of publication timing, issuer-wide novelty, or directional edge. Six new regression cases failed the previous stack; eight additional tests pass (including two incomplete-page fixtures). Review the provider coverage impact before release.
- Artifact 18 retains explicit page completeness for existing award pulls and adds shadow-only CONTRACT_SURGE comparability using a common $10M floor, exact 30/60-day performance-start buckets, one mapped recipient, matched overlap, and identity deduplication. Incomplete, contradictory, or zero prior coverage does not emit a numeric qualification. Period-of-performance start dates are not publication dates; returned award values are not incremental obligations. No extra calls, no discovery/legacy score/target/analyst-prompt changes. Twelve synthetic cases failed the previous stack; 15 additional tests pass including downstream invariance. Before any scoring use, verify actual provider coverage and independent directional performance.
- Artifact 19 fixes both existing OpenInsider parsing paths. Only explicitly reported P-code positive price/quantity/value rows with usable filing and trade dates enter purchase counts; target ticker matches, normalized owner-name proxy and economic-row deduplication prevent sale/grant/exercise/duplicate rows from creating an insider cluster. Retain sample scope, display-filing-time caveat, trade-date range and discarded-row counts through scanner summary; no extra provider requests. Risk description no longer asserts open-market venue. Actual SEC owner, venue, publication time, page completeness and historical coverage remain unverified. Fourteen synthetic cases failed the previous stack; 16 new tests pass, including downstream CORE anchor and pharma count behavior. Verify provider coverage before release; no new scoring thresholds.
- Artifact 20 records the existing PM red/downtrend regime-anchor exception in shadow: same score, risk/reward, strategy and profile, original action before portfolio constraints and counterfactual without generic anchor. Distinguishes text/summary-only matches, directional conflicts and reported PEAD/insider/government source packets; none establish independently verified publication time. The review persists into normalized PM observations and research episodes, with legacy unknown unchanged. Fifteen baseline fixtures lacked this evidence, 17 additional tests pass including reporting failure invariance and persisted action separation. No change to scores, legacy approvals, allocation, or execution. Use prospective shadow evidence to evaluate a future gate, not to justify automatically suppressing or approving all candidates.
- Artifact 21 retains exact calculation basis for heuristic targets: assumed contract annualization/cap, reported consensus without as-of verification, signal-count uplift and included blend methods. PM records whether its selected target matches a model packet or explicit proxy, and the score sensitivity at zero target R:R credit, without changing the actual target, score or allocation. No independent valuation or publication verification claimed. Twelve baseline fixtures lacked evidence; 13 additional tests pass, including review-fault invariance. Original price/target/stop and final decision remain intact; zero-credit sensitivity is not a substitute target or a trading rule.
- Artifact 22 retains the incumbent learning-weight read with explicit code-default, reported stored, duplicate-key, out-of-bounds, custom-key and incomplete-read provenance. Scanner records actual raw label/conditional bonus contributions and repeated keys; unique-key sensitivity is shadow-only and withheld for ambiguous weight sources. PM checks matched reported score and original signal set, distinguishing inherited or unbound scores. No new reads, weight writes, actual score/approval changes or validated learning claim. Thirteen baseline fixtures lacked the source evidence, 15 new tests pass including review faults and wrapper retention. Do not interpret the deduplicated score as independently validated evidence.
- Artifact 23 exposes heterogeneous trade-score origins: independent Trade Floor weight sum (one incumbent read; falsey mapping keys and repeated-key sensitivity), specialist native score transformed into two PM inputs, pharma event score transformed into two, earnings setup score copied into three. PM reports numeric donor matches, ties, missing or unverified sources, mixed donors and shared native input point totals without changing legacy scores, approvals or allocation. It does not assert scale comparability or propose a replacement score. Eleven baseline fixtures lacked source evidence; 13 new tests pass including reporting fault invariance. Retains original provenance in normalized PM observations and research episodes.
- Artifact 24 captures actual case/confidence heuristic inputs: native contribution, label count versus independent evidence, missing/alternate/stale quote age, mark and dilution coverage, applied data penalties, and heuristic confidence rather than probability. Reports incumbent Lottery learning duplicate/conflicting/undersampled matching segment records, actual delta and cap exceedance without asserting a validated training prior. PM checks selected values against the reported packet and retains it in observations/episodes. No change to legacy scores, data penalty, confidence, allocation, learning state or execution. Thirteen baseline fixtures lacked evidence; 14 new tests pass including fault invariance. Missing age and local filing nonmatch are not verified quality.
- Artifact 25 repairs read-only execution analytics: a stored order ID plus SUBMITTED flag on a historical filled record (including closed lots) was reported as protection coverage. Historical flag count/rate now explicitly describes that sample; deprecated ambiguous coverage fields are null. Separate recent saved open-lot classifications require a successful <=900-second reconciliation, unchanged state during the read, consistent counts and fewer than 500 rows; unavailable/capped/inconsistent/stale evidence is unknown. Native and monitored categories stay separate; no assertion of current account-bound coverage, no new broker calls or order behavior changes. Ten baseline regressions failed; twelve new tests pass on the full stack. **Do not apply artifact 25 as a standalone repair on exact main + #13.** That subset specifically failed the below-stop-floor test (1,740 passed, 1 failed); the current working-stop floor and pending replacement checks from the earlier exit stack are a functional prerequisite. Account identity artifact 13 alone remains the verified narrow candidate. No frontend consumer of the deprecated API fields was found in this repository; external clients need compatibility review.
- Artifact 26 independently repairs the saved protection card used by Command Center, PM and Trade Floor. Display now checks saved matched returned-account identity and per-lot posted entry binding; mismatched/missing/raced evidence is unverified, not empty exposure. Native evidence requires unique exact order, working SELL stop, sufficiently recent check before broker receipt, explicit consistent remaining quantity (not original order size), max ledger floor and CORE session; replacement pending, below-floor, partial, oversized, missing/ambiguous status and quantity are visibly separate. Per-lot monitor requires enabled plan, fresh timestamped price basis and full session-eligible quantity, distinguishes last trade from bid and known breach, without borrowing another holding's aggregate monitor status. Compatibility: new frontend with old endpoint will show unverified; no account identifier displayed. No new broker reads, no changes to execution, no global freeze. 19 baseline regression failures, 24 new backend tests and 3 frontend tests; full results above. **Exact-main + artifacts 13 and 26 (not 25) independently applied and tested:** 1,753 backend passed/14 skipped/153 deselected/126 subtests; 244 frontend tests and optimized build passed. That narrow read-only reporting pair is a separate review candidate. Do not treat saved evidence as live confirmation, an exit guarantee or current account entitlement.
- Artifact 27 preserves raw received position/order membership evidence from the same portfolio response, detects skipped/invalid/duplicate/conflicting rows, explicit continuation, and count/identity/quantity mismatches. Counts and issue codes only; no new broker read or identity disclosure, no changed legacy normalized price/quantity, PM decisions, execution adapter ok, scheduler gate or quality gate status. Receipt-level list consistency is not proof of broker server completeness. P&L retains independently observed equity but withholds open-P&L/residual for unverified position membership, withholds protection for unverified orders, makes historical missing metadata provisional. Saved protection requires both internally consistent received lists; Command Center and Quality withhold combined totals and unknown membership is not empty, and incomplete holdings export is disabled. 26 baseline regression failures and 30 new backend tests, two new frontend tests; exact changed files reproduced. **Narrow exact-main + #13 + #26 + #27, excluding #25**, independently applied and tested: 1,783 backend passed/14 skipped/153 deselected/126 subtests, 246 frontend tests across 30 suites, optimized production build passed. Malformed positions that already raised in the incumbent adapter remain a failure rather than silently changing execution behavior. No live account or deployment claim.
- Artifact 28 is an actual **opt-in** final Public PM BUY limit guard; normal execution previously checked only last-two-quote movement, even when the exact approved band or original PM qualification was contradicted. Three synthetic mock placement regressions fail before and pass after. With flag PUBLIC_PM_ENTRY_PLAN_ENFORCEMENT=true (default false, do not enable in production without separate approval), known upper-band breach, consumed explicit nonproxy structural target, or exact frozen PM repricing downgrade defer the candidate for fresh PM, before claiming the broker order intent. Missing/malformed legacy geometry stays unknown, no fabricated band or veto solely from missing data; lower-band prices are not blanket rejected, proxy/routed policies remain separate. No new quote API calls, size or routing changes, sell / protective exit modifications. Whole-share/fee fallback already uses original identical revalidated limit. Evidence retained for rejection and submitted decision. 18 additional tests (5 additional integration variants, 13 unit tests); full combined backend 2,228 passed, 14 skipped, 154 deselected, 126 subtests. Independently applied exact main + #1 + #28 only: 1,789 backend passed/14 skipped/153 deselected/126 subtests. No frontend source changes. Historical exact action/nonproxy valid geometry 90 of 137 closed lots (48W:42L, -$6.40); zero fills at/above target; deteriorated geometry 44 (25W:19L, -$0.41). Actual bands and final executable limits not retained. Previous frozen-profile sensitivity: balanced/aggressive defer 0/77 measurable; conservative 2/61 (1W:1L), risk-off 3/26 (1W:2L). Not actual original profiles, no established performance gain or live buy authority. This is a known contract repair, not broad drift cap evidence.
- Artifact 29 fixes actual Command Center Public risk heat/position cross-broker merging. Same ticker in legacy Alpaca could lend stop distance, current stop, risk, quantity or money fields to Public; missing Public list could fall back to Alpaca. No such fallback or field merge for Public now. Existing saved-protection endpoint and position monitor each calculate the same opaque receipt-local binding from account-bound received Public arrays and timestamp; UI requires matched response, consistent membership, exact token/time, unique same ticker and quantity, recent observation and native check (90s). Conflicting, stale, newer/older, missing, duplicated, partial or invalid evidence never shows healthy native coverage. Saved native stop, monitor/last-trade-only, breach, partial and CORE-only status explicitly distinct; no inferred live risk distance or low badge, no raw account IDs added. Existing card and heat share one cached display read; no additional broker calls or order/exit changes. Export distinguishes saved evidence/basis and timestamp; no inferred current protection. 17 frontend + 2 backend baseline fail, 21 additional frontend and 2 backend tests pass (including Alpaca/option preservation, wrong membership, stale order/invalid native quantity and raw Public stop fields); full results above. **Independent exact-main + #13 + #26 + #27 + #29**, no #25/#28, passes 1,785 backend/14 skipped/153 deselected/126 subtests and 267 frontend across 30 suites, successful production build. This updates the independent reporting release candidate, not a live account verification. Both endpoints must be released together for matched heat evidence; old/mixed versions display unknown.
- Artifact 30 is an actual qualification-integrity correction, not the shadow overlap model in #14. A scalar MOMENTUM became separate characters (85.6 ACCUMULATE, $80 allocation in $1,000 synthetic book); three false/negative truthy mapping flags yielded 78.1 ACCUMULATE $80; malformed list yielded 85.6 ACCUMULATE $80. All now 55.6 WATCH $0, valid three-label control remains 78.1 ACCUMULATE $80. Typed nonempty string lists/tuples and true boolean map values only; false/invalid/numeric flags do not count, whitespace trimmed, valid labels/case and existing score points/thresholds retained. No scalar character splitting or empty explicit evidence fallback. Normalizes actual PM merge/score, specialist source and case-confidence label inputs, Lottery raw catalyst/attention and group confluence; known distinct groups only, malformed groups reconstructed only from the existing supported raw-evidence function, unmodified scanner receipt retained, actual Day2 confirmation respects true/false flags. Separate source-shape evidence with invalid counts; not independent market evidence or a new selection formula. Sixteen initial regression failures plus directly reproduced Day2 false flag authorization; 18 new tests pass. Full suite 2,248 backend passed / 14 skipped / 154 deselected / 126 subtests. No frontend change; previous 269 frontend/build remains applicable. Exact changed-file replay matched bytes. Only full ordered stack tested, not an independent exact-main subset. Historical 137 closed positions have 106 serialized signal text cells (31 absent); original raw structured labels not retained in this workbook, no count of actual affected historical buys or net-loss attribution. No broker orders/deployments.
- Do not infer a trading edge from software tests; no live strategy rollout is approved by this manifest.
