# CCTT J+129 — physical browser timing acceptance evidence (2026-12-30)

Review-only evidence, not a production deployment or trading-performance claim. J129 source patch was independently reconstructed and checked against the exact prior J128; 1,566/1,566 tests across 79 frontend suites and optimized build passed. Main unchanged. The specific change removes the cosmetic restored-session overlay only after the existing backend online/session acceptance gate, preserves fresh-login/preview animation, and repairs the desktop GET transport auth/cancellation boundary.

## Measurement

Actual Chrome renderer, private localhost fixture, identical 51 synthetic response values and additive timing observer. 24 routes each at 1440x900 desktop and 390x900 mobile, interleaved matched old/new cold loads, then six reverse-order desktop repeats. Host performance varied earlier, so viewport-mismatched and unpaired samples were excluded. No live terminal browser, broker, provider, order controls, or real user data. No warm-navigation improvement or production performance claim. The first-useful criterion is meaningful route content or explicit unavailability, not merely app shell; settled requires no visible loading and 400 ms quiet, with 10 s cap.

| Matched cold cohort | J128 median first useful (ms) | J129 median first useful (ms) | Reduction | J128 median settled (ms) | J129 median settled (ms) | Reduction |
|---|---:|---:|---:|---:|---:|---:|
| Desktop, 24 route pairs (n=1/route) | 2486.7 | 1502 | 39.6% | 3111.15 | 2288.8 | 26.4% |
| Mobile, 24 route pairs (n=1/route) | 2616.25 | 1563 | 40.3% | 3254.75 | 2313.05 | 28.9% |

108/108 renderer observations settled, 54/54 matched route comparisons improved both first useful and settled; six desktop reverse-order repeats are included in the 54 pairs, not the primary across-route medians. No root/main overflow. Old observed overlay median ~1160 ms desktop and ~1165 ms mobile; J129 overlay observed 0/48 primary cold loads. Desktop completed HTTP200 fixture responses 284→260; intentional absent-fixture HTTP503 210→214 (two Lottery, two Quality). Mobile 200 284→259; 503 210→210. Counts do not claim provider traffic was eliminated or all endpoints healthy. No live quote, order-fill, or scanner latency change measured.

## Integrity

- J128 source patch SHA256 c020c38702b474fc7f90d55d7382226b0052b4eeadd9360af67797460106476e.
- J129 source patch immutable b202efa775c0cbe9bb2eb59b3a604dedd80f3702 SHA256 bba2611268f8e2a502fd3cc8b48eef2b41a6329d043828ef9115640f7f9b7c4f.
- J129 exact filtered source 1019 paths SHA256 817e142623aa52d6e8eeb3973c9887e3910ba76ea8653e05a01eedefa4f889d3; changed 583 paths SHA256 6d76f0f753c75c55eacea8534889358839da026787e8b741ce7d8c5787ae02c6.
- Same canonical fixture response values SHA256 9f9e33b077730ee29db8808ea0473645d3a30cb9a368a728a71ff89a32147eac; observer SHA256 4cb4500d43cd229199519851e91a342d28a960f6c4a6826397d58caa31d6d76c.
- Detailed report SHA256 2e4fa90fb94a58f4a6088c828f65181c10402066730f8db5fb3c993219d7ecf7; raw 108-row CSV SHA256 ff258e46fc82be56992711211100a67f0b06a47d246824a216b4c145e6a9cadc. Both delivered to Tristan in the private chat. Temporary fixture servers stopped, browser viewport restored, tab closed.

All timing statistics are descriptive matched synthetic measurements, not estimates of actual VPS throughput. Require separate verified live read-only observation before claiming production improvement.
