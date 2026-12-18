# Phase 2 — one bounded calibration on staging

**Preflight**, all programmatic and read-only on the VM:
- The P14-T007 session says the soak is recorded and the VM is clear.
- `docker ps --filter label=maps.p14-oracle` is empty.
- The serving stack is healthy: run the `check-staging` skill.
- There is root disk headroom of at least 15 GB and MemAvailable of at least 12 GB.

**Run**, with every step scaled by 264/1320 and the multipliers unchanged (294 s with the warm-up):

    caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T006 --seconds 264

**What it must show** (validation.md):
- **The stepped schedule runs live.** Every row carries its step and instant, and the bounded configurations are
  accepted.
- **The guard runs and stays quiet.** It starts with every serving service and stops at the end; its lowest MemAvailable
  and disk are recorded.
- **The 10 s sampler covers the window.**
- **ACL probes and read-back.** Every probe ran with no 2xx, and the read-back is complete.
- **Measurements for the run of record:**
  - the generator dispatch lag and `unsent_generator_late` at the 2.5x step (T12; the generator shares the VM it
    saturates);
  - host busy per step;
  - evidence size and fetch time;
  - the guard's headroom to its floors.
- **The recorder dry-runs on the real data.** `record.py RUN --check --scaled` exits 0 and lists every gate. The gates
  of a bounded run are engineering evidence only.

**Changes allowed.** Calibration may change only tooling or placement, never a Phase 3 bound. A guard trip, generator
lag or a tooling fault is fixed and rerun bounded, at most three bounded runs; then stop and report. If the guard trips
because the floors are wrong rather than the system, report it to the user before any change. The floors are the frozen
safe limits.
