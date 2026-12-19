# Phase 3 (soak): mistakes and improvements

Observed 17 December 2026. Pitfalls: CP-117, CP-118 (recurrence below), and CP-119.

## Mistakes

1. **The first start never reached its stage** (20261217T052454Z, upload_failed:prepare). The recorder then crashed on
   the missing stage instead of refusing it. It now refuses a run whose stage never ran (S18).
2. **The second start stalled at the start instant and dropped 153 offers** (S19). The shard's O(window) count ran
   after the start. The 1,200 s calibrations could not show it.
3. **The memory rule judged a cache filling toward its configured cap as unbounded growth** (S22).
   - What happened: Postgres's shared_buffers (128 MiB) was still warming at hour 8. A Theil-Sen projection to 168 h
     ignores a cap the configuration enforces.
   - Fix for the next run: the bounds must name each container's configured caps before the run.
4. **The Mac slept during read-back.**
   - What happened: `caffeinate -i` prevents idle sleep only, so the controller collected 7 h late. The VM-side stage
     was detached (CP-118), so nothing was lost; only the VM stayed busy longer.
   - Fix: run long controllers with `caffeinate -dims` and on mains power, or accept the delay and say so.

## Improvements

- The detached stage, the provisional report and `--resume` let the user stop a run mid-way (S20) and survived a
  sleeping operator machine with no loss.
- The full-length start-lag test (S19) held: the fresh run had 0 drops at +120 s and 6 in 8 h, against 153 in 2 s.
