# Phase 2 — bounded calibration on staging

One bounded run before the run of record: `caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T007
--seconds 1200` (1,230 s with the warm-up).

What it must show (validation.md):
- **The new tooling works live.**
  - The slow sampler writes a sample every minute without errors.
  - Rows stream to evidence.
  - ACL probes run on the soak clock: 20 or 21 a shard in 1,230 s.
  - The read-back covers every acknowledged write.
  - Cleanup leaves 0.
- **A dead controller is resumable live.** Kill the controller process (not the VM side) about 6 minutes into the
  stage, then run `--resume RUN_ID`. The run must finish with `interrupted: [ControllerStopped]`.
- **Measurements for the soak, from this run:**
  - bytes per row (raw and gzip), and so the soak's evidence size on the VM and the Mac;
  - fetch time per MB over the Mac's link;
  - read-back seconds per item;
  - generator memory per shard and its slope;
  - database bytes per acknowledged write (fixes S11's bound);
  - host busy and the sampler's own cost.
- **The recorder dry-runs on the real data:** `record.py RUN --check --scaled` accepts the run (P14-T004 Phase 3
  lesson).

A failure here is fixed in tooling and rerun bounded. At most three bounded runs, then stop and report.
