# Phase 1 — drill tooling (no VM)

Reuse, not rebuild: the P14 controller (`p14_oracle.py`, `oracle_load.py`), the one generator
(`mixed-public-load.mjs`), the slow sampler, P14-T006's stress guard and its side-script mechanism.

1. **Generator** (`mixed-public-load.mjs`): profile `p14-t017` = P14-T005's mix, six shards, P14-T006's ACL clock, and
   `drills` (warm-up 30 s, fractions 0.2, 7/15, 11/15, burst 20 per hot key, 3 retries). `drillInstants()` places the
   drills; at the full stage `drill` the configuration must carry exactly those instants (else `invalid_drills`); a
   bounded or owned-test stage may place the same number anywhere in its window, strictly increasing. Burst rows go to
   `result.drills.rows`, never into the rated tallies (K3, K4).
2. **Controller** (`p14_oracle.py`): procedure `P14-T017`; `drill_instants()` (same rounding as the generator); the
   `{at}` placeholder (oracle_load.side_argument) gives the cache drill the shards' shared start; evaluate() asserts the
   bursts are complete, the cache was dropped before each burst and the database readings ran (K2, K6); after the run,
   `cloudflare_check()` (K7).
3. **VM side** (`cache_drill.py`): drops the page cache 15 s before each instant, reads both databases every second
   from −20 s to +120 s, writes only numbers and finite classes.
4. **Recorder** (`record.py`): gates 1–9 of Phase3_Drill/validation.md re-derived from raw files.
5. **Tests and planted defects** (Phase1_Tooling/validation.md).
