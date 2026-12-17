# Phase 2 — bounded calibration on staging

Only after the P14-T007 session says the VM is clear and the user answered K10.

One bounded run, 600 s measured, with the same three drill fractions (instants 150 s, 310 s and 470 s after the start:
160 s apart, so each 120 s impact window ends before the next drill). It checks live:
- the page cache really drops (cached_after ≤ half of cached_before) and on time;
- the database readings succeed every second (maps through soak-sampler, Nominatim through `docker exec psql`);
- bursts and retries reach the edge and their answers are judged;
- the guard's headroom and the generator's lag during a burst;
- the recorder end to end: `record.py RUN --check --scaled`.

A failure here is a tooling fix (committed and retested) before Phase 3, never a change to Phase 3's gates after its run.
