# Phase 4 (rated run): mistakes and improvements

Written 15 December 2026, after rated run `20261215T104510Z` was re-derived and recorded by `record.py`
([receipt](../../../../evidence/P14/P14-T005/manifest.json)). Every item was observed in this phase (D22–D25). New
pitfalls: CP-117 and CP-118.

## Mistakes

1. **Code was fixed before the containers were measured.** The 220/s runs saturated (D22: about half the offers
   unsent, 3,753 map 500s, 3,179 map timeouts). The gateway pool was fixed first (ApiGateway `19826b6`), and the next
   runs still failed: public and proxy were capped at 0.5 CPU. `fd54ca049` gave them 2 and 1 CPU. Read each
   container's CPU cap and throttling from the sampler before changing code.
2. **The tile service re-compressed every tile per request.** Martin already stores each tile gzip. `fd54ca049`
   passes Martin's stored gzip through instead.
3. **The generator did not read tiles as a browser does (D23).** It sent no `Accept-Encoding`, so every tile crossed
   Caddy decoded and, after `fd54ca049`, the tile service had to gunzip it for the generator alone. In run
   `20261215T100557Z` Caddy used about 0.8 core and 80% of its memory; after the change (bounded run
   `20261215T101708Z`), about 0.16 core and 16%. Its tile set was z13/14 city centres only (mean 478 KB), not the
   z10–14 viewports a browser loads. Both changed together, so their separate effects are not measured.
4. **The 30-minute stage depended on one ssh session (D24).** The Mac's network dropped 11 minutes into rated run
   `20261215T104510Z`. The stage's ssh session, cleanup and the run directory's removal all failed, although the VM
   side ran on to the end. Stages now start detached (`setsid`), the controller polls for the stage's last file, and
   `p14_oracle.py --resume RUN_ID` finishes a run cut off during its stage. This run was finished that way, so the
   lost connection stays in its report.
5. **A target was nearly judged on the wrong population.** `immutable_tile_hit` (25/75 ms) is defined at the edge
   for a warmed immutable tile. Staging's path has no edge cache, so the origin answered all 200 logical tiles/s.
   The tiles are judged against `dynamic_public_mvt` and `immutable_tile_hit` is recorded as not measured (D24).
6. **Acceptance minimums were not fixed before the run.** The validation asked for a geography spread "at its
   minimums" without numbers, and response rows carry no case id. `record.py` had to rebuild each row's case from
   the schedule and set the minimums after the run (D25). The rebuild is checked row by row (each case's endpoint
   must be the row's), but the minimums were chosen with the result in view, and D25 says so.
7. **A cause was written down before it was checked.** The first D25 draft said the shards' `TimeoutNegativeWarning`
   came from the dispatch wait. Neither wait in `mixed-public-load.mjs` can pass a negative delay. The text was
   corrected before recording, and the source is recorded as not traced.
8. **A fixture's arithmetic was wrong.** The p99-breach test slowed `offer % 50 == 2`, thinking it 4% of routes.
   Routes are every fifth offer, so it was 10%, and p95 rose too. The test failed, showing the mistake; it now slows
   every 50th route (2%).

## Improvements kept

- `record.py` re-derives everything from the 402,600 raw rows in about 10 s: rows cover the schedule exactly once;
  every row is correct; the class re-derived from each row's status equals the row's own; per-endpoint counts and
  nearest-rank p50/p95/p99/max after the warm-up equal the report's; budgets are judged and compared with D24/D25;
  warm-up recorded; 25 actors; geography; cleanup; the budget file is the adopted one. It refuses a bounded run.
- 20 recorder tests on a synthetic rated run whose report comes from the controller's own `oracle_load.merge`.
  18 planted defects (`tests/performance/mutations/p14_record.json`), each killed by its target test
  (`evidence/P14/P14-T005/mutations/phase4-record/`).
- The histogram receipt keeps each endpoint's latency histogram, with the budget thresholds among the bucket bounds,
  and binds the uncommitted response rows by SHA-256.

## Next time

- Put the case id (or its index) in each response row, and fix every acceptance minimum in `validation.md` before
  the rated run.
- Before the first live run, read the target's `measurement_boundary` and `payload` and write which population each
  endpoint is judged on.
