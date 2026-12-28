# Frontend static delivery optimization — J+27 review, Dec 28 2026

Requested by Tristan to investigate major speed gains without sacrificing features. Review-only, after exact [J+26 frontend audit](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/80c58338852f25c8c8924a5a17beb0228f2c7a48/docs/patches/CCTT_Frontend_Batch_Scope_and_Full_Workspace_Audit_2026-12-28.md). Main e1912bf355d35ea90cb60c1aa492509fa64229f4 remains unchanged.

## Measured artifact sizes (bytes)

| Asset/payload | Existing build | Optimized build | Reduction |
|---|---:|---:|---:|
| Startup logo | 1,015,765 PNG | 47,282 WebP | 95.35% / 21.48× |
| Terminal logo | 91,370 PNG | 60,144 lossless WebP | 34.17% / 1.52× |
| Initial JS + CSS (raw) | 560,132 | 560,134 | Essentially unchanged |
| Initial JS + CSS (gzip level 5, offline) | 162,732 | 162,738 | Essentially unchanged |
| Initial startup logo + JS/CSS, raw | 1,575,897 | 607,416 | 61.46% |
| Initial startup logo + JS/CSS, raw baseline → optimized gzip scenario | 1,575,897 | 210,020 | 86.67% / 7.50× less transferred data |
| If existing live server already compresses JS/CSS | 1,178,497 | 210,020 | 82.18% / 5.61× less transferred data |

These are build bytes and offline gzip compression, not measured network timing or a 7.5× overall speed claim. Actual reverse proxy compression, caching, network and backend data-loading latency remain unknown. Includes only startup logo and application entry assets, not all route chunks or API data.

## Changes
- Same dimensions and brand images retained. Startup WebP quality 92, 41.79 dB PSNR vs source. Terminal WebP lossless with exact alpha and pixel equality after compositing on black, dark and white backgrounds. Original PNGs retained in source. Production asset manifest uses WebP; old PNGs not pulled for these views.
- Both checked-in Nginx configurations scope gzip and long immutable caching to versioned static JS/CSS/media names. Missing static assets return 404 instead of HTML. Index document revalidates. API block unchanged, no new caching/compression of authenticated or trading data. See official [gzip](https://nginx.org/en/docs/http/ngx_http_gzip_module.html) and [location / try_files](https://nginx.org/en/docs/http/ngx_http_core_module.html) docs.
- Existing per-page lazy load stays intact. No change to functionality, data, polling, orders or safety claims.

## Verification and release guard
606/606 frontend tests, 35 suites, optimized production build succeeds. Same full 24-workspace offline sweep (144 scenarios, 90 tabs, 2,286 synthetic GETs/115 paths, zero unexpected mutations/missing/crashes). Static delivery contract script checks both config scopes against all 34 hashed build assets, index and API exclusion. Independent git apply zero-offset replay verifies 225 blobs, including both binary WebP images.

**Important:** This patch contains Git binary patches: apply with `git apply --check --binary <patch>` then `git apply --binary <patch>` after exact predecessors; do not use POSIX `patch` for J+27. Validate exact hashes before and after. Nginx and container runtime unavailable in the cloud checkout; no `nginx -t` or live headers/render measurement claimed. Before any separately authorized deployment: validate both relevant config/actual active vhost, gzip and cache headers on hashed assets, index revalidation, missing chunk 404, API headers unchanged, rollback, then measure cold and warm load timings on actual terminal. No VPS/restart/main/trades/settings changes.

[Exact patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/a424811ec9038062079d9115c54036c42769b079/docs/patches/CCTT_Frontend_Static_Delivery_after_Batch_Scope.patch)
- SHA256 5cab4c6e4e1937ea6fceebc68bbbb53384c7bbdbeacb1aa3cde9cdb6595f8ae8
- blob 7ac2710b4742a653367f37708ae0f6e59005b934
- frontend/src/components/StartupGate.jsx 2538b7b4386baa9b3963026278a29b981f951eca
- frontend/src/components/CrtShell.jsx e254938f916b4b6ecd0ae7e9a40979a4ef98d467
- frontend/nginx.conf 91c9e84abed9f3a50704e26fbe960dda78e5131b
- deploy/vps/nginx-case-capital.conf 84b6ebb1ec166abfbd91f8fd66d9078d085dd6e1
- frontend/scripts/verify-static-delivery.py 8efd7d91765ba421c07f43113640a1c2ea171176
- frontend/src/assets/case-capital-startup-logo.webp e2651c98b1e053dbc9a2839e0e332d27f2c16600
- frontend/src/assets/case-terminal-logo.webp b010d8c2dd2366ceca9055df90b9455320938867

## Next performance direction
Command Center requests 22 distinct GET paths including shared shell; scheduler cap of four may let slow decorative reads occupy all slots ahead of visible critical panels. Benchmark deterministic high-latency mock parallel requests and first critical receipt. Reserve/rebalance background capacity without increasing total concurrency or reducing freshness, preserve cancellation and no blocking unrelated panels. Separately inspect backend response/retained-receipt latency and route-specific bundle composition. Continue delayed-entry/approval integrity review as separate safety work.
