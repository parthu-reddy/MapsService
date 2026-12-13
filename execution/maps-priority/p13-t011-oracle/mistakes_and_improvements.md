# P13-T011 on Oracle — mistakes and improvements

Observed 13 December 2026, from run 20261213T050714Z to the passing run 20261213T140345Z.

## Mistakes

1. **Splitting the load broke the workload (D3 → D7).** Five shards on their own clocks put each shard's route at a
   random phase fixed for a whole stage. Colliding routes queued for the 2 engine slots and read as build interference
   for three runs. Fix: the shards partition the single schedule from one start instant, and a test compares them with
   the single generator (CP-112).
2. **Blamed the candidate before checking a control.** Two runs were spent on the build hypothesis while recovery,
   with no candidate, was as slow. Fix: a per-second resource sampler beside every stage, and pre-candidate rows
   compared with the same seconds of baseline.
3. **Wrong cache budget (D5).** One 512 MiB cache per thread was assumed; valhalla_service holds a loki and a thor
   reader per thread, so it was 2 GiB against a 2 GiB limit. The memory test encoded the same wrong count, so it
   passed. Fix: `ReadersPerEngineThread`, 256 MiB, and a test that counts readers.
4. **Wrong JVM claim (D9).** I wrote that 2 CPUs would make the gateway pick G1; it also needs about 1.8 GB, so it did
   not. The fix worked for the reason actually measured (throttling), and the claim is corrected.
5. **A cap the bounded runs could not reach.** The generator refused the 1810 s baseline. Its test overrode the
   duration with 1 ms, so it never saw real lengths. Fix: the test uses every stage's real length.
6. **Pushed during a ship (CP-111)**, and tests read ignored files that CI lacks (CP-110).

## Improvements that worked

- Measuring each hypothesis before changing anything: the sampler, per-shard medians against route phases,
  `perf` on the engine, and a probe of faults per route. Each settled a cause in one run.
- Re-deriving the result from the raw rows in the recorder (`record.py --check`). It refuses both earlier failing runs
  with their exact failure.
- Starting the final run right after a deploy, so readiness tested the cold path real users meet.
- Planting each defect (shard clock, duration cap, cache size, tunables, gateway CPU) and watching its test go red.
