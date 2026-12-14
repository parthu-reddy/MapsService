# Phase 3 (generator): mistakes and improvements

Written 14 December 2026, after the planted defects and four bounded live runs on staging. Every item below was
observed in this phase. Evidence is under `evidence/P14/P14-T005/generator-runs/` and
`evidence/P14/P14-T005/mutations/`. The new pitfall is CP-115.

## Mistakes

1. **The generator's own body cap cut correct answers.** The 2 MiB cap came over from P13 unchanged. On staging, z13
   city-centre tiles reach 2,068,218 bytes, and run `20261214T061432Z` lost 327 correct tiles as
   `transport_or_response_limit`. Each profile now freezes its cap (P13 2 MiB, P14 8 MiB). Readiness records each
   tile's size and refuses a capture with a tile over the cap. A test compares the controller's cap with the
   generator's.
2. **The first failure named nothing, and the fetch lost the rest.** Run `20261214T060456Z` reported only
   `setup_failed`. The controller then stopped at the first missing shard file (`fetch_failed`), so no keeper log
   reached evidence. A whole live run was spent learning nothing. Setup errors now carry their endpoint, user,
   status, finite refusal code and request id. Every shard file is fetched even when another is missing, and
   `missing_files` lists the gaps.
3. **Setup met a server limit that was never looked for.** The saved-area handler admits two requests at a time and
   answers 429 `AREA_BUSY` with `Retry-After` (`internal/areas/saved_http.go`). Six shards creating their fixed areas
   together hit it on three shards. Setup now waits as told before the start instant and reports each refused
   attempt. Measured offers still never retry.
4. **The keeper's test could not fail.** Its fake answered instantly and stamped the idle clock at completion. On
   staging, `/session` and `/activity` each took about 4 s under load, and refreshes came 185.3 s apart against the
   180 s bound (run `20261214T062717Z`). The test now runs at 0.5, 4 and 7 s of latency, with the server stamping
   arrival time. It went red on the old keeper (186 s gaps) before the fix: two intervals of look-ahead.
   Live run `20261214T063711Z` then measured 170.7–172.8 s.
5. **A corruption test missed a check.** The planted defect that removes the route distance comparison survived the
   first mutation run. The fixture's +25 m route was internally inconsistent, so `checkDirections` already rejected
   it. The fixture now shifts the route, leg and maneuver distances together, and the defect is killed. The first
   run's report was overwritten by the rerun in the same output folder. Use a new `--out` folder for every mutation
   run, so a survivor's evidence is kept.
6. **A test read an ignored file.** `test_inputs_are_seeded_and_broad` read the route corpus under `evidence/`. It
   now passes a stand-in corpus (`route_candidates(corpus=…)`). The suites were rerun in a clean worktree with no
   `evidence/` and no `node_modules` (CP-110): 61 Python and 18 node tests passed.

## Improvements kept

- `oracle_load.py` holds the code P13 and P14 share (placement, sampler, merge, per-endpoint statistics, the stage
  runner). P13 runs through the same path, and its tests passed after the move.
- One generator with frozen profiles. Signed-in offers stay with their user's shard, so every write sees its own
  etags (D19).
- The browser's own validators judge every dynamic answer, loaded from `apps/web/src` through
  `web-validators.mjs`. The fake edge replays answers recorded live with `--record-answers`. A wrong but plausible
  answer fails its own endpoint, for all 15 endpoints.
- `scrub` refuses a load user's phone number and masks IPv4/IPv6 before anything reaches evidence. The keeper
  records only endpoint, status and elapsed time. Planted defects for both are killed.
- 21 planted defects, each killed on its intended test (`tests/performance/mutations/p14_phase3.json`).

## For Phase 4

- At the full 220/s the stack saturated: about half the offers went unsent at the 64-in-flight cap, with 3,753
  map 500s and 3,179 map timeouts. Every completed 2xx answer was correct. Find the source of the 500s, and decide
  whether 200 logical tiles/s is meant for z13/14 city-centre tiles. Their mean is 478 KB, about 96 MB/s through
  Caddy's TLS. The workload file declares no tile size (D22).
- The area handler's two admission slots answered a few measured offers with 429 `AREA_BUSY` even at 5 signed-in
  requests/s. The workload sets `normal_traffic_429_max` to 0.
- A cold POI search returned 504 once (D21).
