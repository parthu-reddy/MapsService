# Phase 3 validation

`execution/maps-priority/p14-t006-oracle/front-door-admission/check_run.py RUN [--scaled]` reads the run's response
rows and samples, and the output of `record.py RUN --check`. It prints one JSON object and exits non-zero on failure.

1. **Deployed image:** the running proxy image digest (read on the VM through `scripts/deploy/remote.py`) equals
   `deploy/pins/caddy.env`.
2. **Refusal latency:** rows with `refusal_code` in {PROXY_TILE_BUSY, PROXY_API_BUSY} have headers p95 ≤ 300 ms in
   each overload window.
3. **Baseline:** 0 explicit refusals of any code in the warm-up, baseline and recovery windows.
4. **Bounded in flight:** the tile in-flight maximum, from the interval sweep over the rows, stays at or below
   `active + queued` plus the generator's 1x p99 margin in every window.
5. **Frozen gates:** for the run of record, `record.py RUN --check` gives the verdict. This script never re-judges
   frozen gates; it only reports them.
