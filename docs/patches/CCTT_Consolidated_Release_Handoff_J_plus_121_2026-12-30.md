# CCTT J+121 — Daily funnel and Command Center time integrity
Exact J120 review-only retained-window repair; no new live provider, order or policy changes.
# J121: retained daily funnel exact ET window + passive storage access

Exact J120 source independently verified against full filtered SHA256 manifest d4b26707bd7c5dc27451c0c5a23ba5122de65ed75cdf92d3d83bfb037bf97b6d. Four-file isolated patch, clean apply-check. No source deployment, live account, provider, order, datastore connection or active strategy change.

## Reproduced defect through real route, real adapter + synthetic storage transport

J120 actual /api/scan/funnel/today used generic PostgresCollection.find with lexically compared UTC isoformat timestamps. The adapter's exact SQL text comparison and Python matcher reject valid offset timestamps in first ET morning hours (e.g., Dec30 00:10 -05:00 is Dec30 05:10 UTC but lexically before 05:00+00:00). It then parsed only fetched rows and reported RETAINED_COMPLETE falsely; its six generic reads also called init_schema (pool may be created/reconnected/DDL). Baseline module loaded from unchanged exact J120 and actual ASGI route run with same synthetic rows and lexical fake wire. Candidate route uses real new adapter with exact bounded SQL supported by existing filter helper and fake transport; cannot claim physical PostgreSQL query-plan performance.

| Fixture | Distinct discovery old→new | PM approved old→new | Confirmed full fills old→new | Local SQL reads old→new | Init calls old→new |
|---|---:|---:|---:|---:|---:|
| Canonical mixed | 5→5 | 1→1 | 2→2 | 6→6 | 6→0 |
| Bounded observed empty | 0→0 | 0→0 | 0→0 | 6→6 | 6→0 |
| Valid early offset across all six collections | 0→2 | 0→1 | 0→2 | 6→6 | 6→0 |

Existing canonical counts/observed_counts, families, gate/order scope, history rows, scans, latest scan/PM clocks all exactly equal. New unavailable storage receipt: 0 reads, every count null, no init; failed single source only nulls affected denominators. Malformed date-prefix row is PARTIAL_INVALID. In fixture source date bounds are inclusive ET start/exclusive next ET midnight. DST 23/25h tests, exact Z midpoint, cross-day/offset joins, source cap/adjacent-day rows, canonical zero vs unknown.

## Implementation and limits
- Passive PostgresCollection.daily_funnel_window checks schema_ready and captures existing pool before bounded SQL select only; validates known six sources and source-specific cap, no reconnect/init or writes.
- Recognized extended ISO date-prefix envelope includes four UTC calendar dates for any valid offset <24h. Safe lexical prefix query with deterministic ordering, no unsafe untrusted SQL timestamp cast. Exact aware timestamp parsing / actual ET-day+as-of membership before old oldest-first day limit; adjacent valid timestamps excluded, not invalid. Offset-equivalent joins retain current behavior. Malformed/prefix overflow/day overflow distinguished. Unknown undated/nonextended legacy records are outside measured scope; existing version/scope retained, additive exact window_receipt declares this limitation and bound. No linked conversion or live broker claim.
- Widening worst-case raw SQL row cap increases from 1,806 to 7,206 across 6 collections (~4x); valid actual day caps unchanged (100 for core/strategy/PM, 500 gate/equities/options), same six reads. This is a deliberate bounded correctness tradeoff; prefix overflow makes totals unknown, not falsely complete. Actual production row distribution/latency and SQL plan not measured; no runtime speed claim. Ordinary canonical very dense adjacent days may therefore produce a conservative partial receipt.
- 16 focused tests passed in 2.38s (7 existing + 9 additional parameterized actual ASGI+adapter cases). 6 existing framework warnings. Legacy mock fixture adapter switched to same new method contract, existing assertions unchanged. No real database or provider. No timed benchmark requested.
- Exact seven synthetic raw response fixtures: canonical, empty, offset, partial, unavailable, archived_empty, malformed. Shared with UI collaborator. Existing strategy/gates/trading/order policy untouched.
# J121 Command Center daily funnel scope and rollover integrity

Exact J120. Existing Command Center only; paired additive daily-funnel-et-window-v1 backend receipt. No new endpoint, GET, polling interval, settings, trade/strategy authority, broker calls or deploy. One ET-day presentation timeout at exact next midnight and focus/visibility update (not a request), with 23/25h DST tests. Both header and existing funnel panel derive same typed projection from exact active resource; prior day archived, failed current read labeled last loaded, today's header unknown in both cases.

## Reproduced
Actual mounted J120 Command Center with actual backend synthetic route receipts: 4/10 new tests failed, six valid controls passed. Prior saved day zero shown as today's zero; wrong-version raw 77 approval admitted header; same-day failed retained response still showed 1 as current; exact ET midnight no-new-request rollover kept previous day's 1. The panel title TODAY and schema-only validation did not address actual date/coverage.

## Repair
- Exact v2 version/scope/ok/status, new bounded extended-date-window version/basis/read-only/provider_calls0, strict Gregorian zoned microsecond clocks, ET start/end actual midnight (23/24/25h), generated read as-of within day and not future. Date must be <= browser NY current date. Unverified legacy receipt no zero/current claim.
- Six source windows exact clock/prefix bound/cap/count conservation/history count; source-specific dependent totals only if complete scope and observed count agrees. PM group partition/denominator consistency and zero PM-history no invented approval; independent valid gate/order/core/strategy counts remain visible when unrelated source partial. Scoped gate/order sums reconciled where valid; malformed scope field remains unknown. No conversion/fill inference.
- Current-day valid receipt shows saved PM approval count; prior-day valid response remains explicitly archival in panel, never today header; same-day read failure retains previous panel with clear last-loaded warning and today unknown. Existing zero/partial/unknown tests now supplied genuine date/window evidence instead of incomplete v2 envelope, and unrelated tests unchanged.

## Verified
- Seven actual synthetic backend ASGI response fixtures copied byte-identically SHA256 83393df8a2bae8aac340e0ab249cc207aa772c0f1ff3e4a02c60e95ab623e396 (canonical, empty, offset, partial, unavailable, archived_empty, malformed). No real account/market evidence.
- 61/61 final focused four suites (45 incumbent +16 new; mounted Command Center 10/10, exact receipt/clock/arithmetic 6/6), baseline 4 failed/6 passed, existing layout/Workbench controls valid. Actual mounted day-boundary test verifies no additional GET before normal poll. Read failure and recovery exercised. Exact J120 git apply --check passed.
- Full integrated build and live verification not in this isolated assignment; no browser or scan duration/return claim.

Patch SHA256 6b459e629f63e191644c5aab87e8a61f9e8cb0583b7ad67e0e1da54e6f8d2389.

## Independent integration
11 changed files; patch SHA256 8883313cbb3abfa028e8177df8ac454d38a4b5f65b2a0b6a3de0e5b9064bd8e2, Git blob b273389f4b6e07606ac74073edad594f42f542df; cumulative554 paths SHA256 48f9b800001628d68c3f16f6235fdf4c910b1fa2bf63b0761ada807a091b0518; filtered998 SHA256 2acb996cceff71c0a5e814ac925bc1f5d79ed59ba25a1bdbe8f7391b97725a65. Full regression/build pending; zero live scan timing or provider verification.

Full independent integration passed: 5,730 backend,15 skipped,154 deselected,128 subtests; 1,187 frontend across71 suites; optimized CI build passed. Exact998 filtered unchanged. No real database, live scan or trading result verified.
