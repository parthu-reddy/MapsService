# Phase 2 (calibration): mistakes and improvements

Observed 17 December 2026. Pitfalls: CP-117, CP-118, and CP-119 (new).

## Mistakes

1. **Stopping a calibration under `caffeinate` killed the wrong process.**
   - What happened: `$!` was the Python controller, and caffeinate's assertion process is its child, so the first kill
     hit the child. The controller was then stopped by matching its command line.
2. **Item 3's expected count was my own arithmetic error.**
   - What happened: I wrote 125 where the schedule gives 117. It was corrected in place, with a note.
3. **Two calibrations failed generator memory.**
   - What happened: node sized its V8 heap from the 24 GB VM, not the container's 256 MiB limit. The first fix (a cap of
     160) left no evidence that the cap was live.
   - Fix: the generator now reports `heap.size_limit_bytes`, the controller asserts `generator_heap_capped`, and the cap
     is 128 MiB (S16).
4. **Item 4 judged a 168-hour projection from a 20-minute run.**
   - What happened: garbage-collection sawtooth made the projection meaningless.
   - Fix: item 4 now judges the live cap plus the observed peak, and reports the projection only.
5. **The calibrations' 1,200 s windows could not show a cost that scales with the window.**
   - What happened: the startup count is 9 ms for 270,600 offers and 158 ms for 6,342,600 at full CPU. The soak's first
     second dropped 153 offers (S19).

## Improvements

- Calibrate the per-start costs at the real window length as well as the per-offer costs.
- Re-measure database bytes per acknowledged write, and fix the bound from it before the run of record: 2,191 B
  measured, bound 5,120 B.
