# Phase 3: bounded calibration at the full rate

Purpose: before the smoke of record, check that the generator can offer 500/s on the VM without cutting its own work.
This means no `unsent_generator_late` or `unsent_capacity` caused by its own CPU cap. It also proves that setup, the
ACL probes, the read-back and cleanup work live with ten shards.

```bash
python3 scripts/performance/p14_oracle.py --procedure P14-T004 --seconds 20
```

- Stage `bounded`: engineering only. The recorder refuses it (E12).
- Read from each run's report, before changing anything (P14-T005 Phase 4, lesson 1):
  - the generator's cores and CFS throttling per shard (sampler `generator` role);
  - dispatch lag, `unsent_by_reason` and `max_in_flight`;
  - host busy %, and per-role cores for gateway, public, proxy, release, Valhalla and database;
  - ACL rows, read-back rows, setup retries and cleanup.
- Allowed changes: generator CPU, memory and pids caps, and the per-shard in-flight cap within E6's 512 bound. Each
  change gets a decision in DECISIONS.md, with the run that motivated it.
- Not allowed: anything in Phase4_Smoke/validation.md, the mix, the shard count, the users, timeouts, or any server
  setting. A server-side defect found here gets its own decision and fix, then a fresh bounded run.
- At most three bounded runs before the smoke. Each is kept under `evidence/P14/P14-T004/generator-runs/`.
