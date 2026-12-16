# Phase 3 checklist

- [x] Bounded run 1 (20 s), `20261216T033230Z`: host 94% busy in the window; about 320 answers/s at p50 near 1.3 s;
  dispatch lag p95 31 ms; generator event loop 0.34; 3,552 `unsent_capacity` (Little's law against the 480 cap, E14).
  Re-deriving it with the recorder scaled to 20 s found two recorder defects, both fixed with tests and planted
  defects: tile cases are readiness's 200 tiles, not all declared ones; one declared tile is in two cities. It also
  found a tooling defect: probes and read-back counted `AREA_BUSY` as an answer (E13).
- [x] Placement decision recorded: caps kept (E14); probe and read-back retry on `AREA_BUSY` (E13).
- [x] Final bounded run `20261216T035300Z` (after E13): setup 40/40 correct, every shard kept its session, cleanup 0
  before and after; read-back complete with 0 lost (1 refusal waited out); 29/30 probes correct with 6 refusals
  waited out. The thirtieth, shard 3's PUT at 15.2 s, was refused three times before the 20 s window closed; in the
  60 s smoke every area probe has at least 6 s of room. Not met: Phase 3 validation's first item (no
  `unsent_capacity`): 3,187 offers were dropped with the generator not the limit (E14). That item wrongly counted
  service-latency drops as the generator's own. The smoke records them under item 5.
