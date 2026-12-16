# Phase 3 checklist

- [x] Bounded run 1 (20 s), `20261216T033230Z`: host 94% busy in the window; about 320 answers/s at p50 near 1.3 s;
  dispatch lag p95 31 ms; generator event loop 0.34; 3,552 `unsent_capacity` (Little's law against the 480 cap, E14).
  Re-deriving it with the recorder scaled to 20 s found two recorder defects, both fixed with tests and planted
  defects: tile cases are readiness's 200 tiles, not all declared ones; one declared tile is in two cities. It also
  found a tooling defect: probes and read-back counted `AREA_BUSY` as an answer (E13).
- [x] Placement decision recorded: caps kept (E14); probe and read-back retry on `AREA_BUSY` (E13).
- [ ] Final bounded run shows setup correct, 100%-scaled ACL probes correct, read-back complete, cleanup 0.
