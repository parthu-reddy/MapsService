- [x] Journeys 1 and 2, local: 1 as the four `homes-*` visits of `staging_main_checks.mjs`, 2 as `saved-home` of `scripts/e2e/review_stack.py`
- [x] The recorded checks whose journey changed are listed: [out-of-date.md](out-of-date.md)
- [x] Rerun the ones the user wants: all 84, 28 December. Three faults of the page were found and fixed on the way (CP-170 to CP-172)
- [x] Suites touched by phases 1 to 4, one browser at a time. Not run: `maps_session.py` opens a public tunnel to this Mac; `identity.py` builds the page for another sign-in than the one it starts, and
  stops at the sign-in button; `private_projections.py`, broken before this work
- [x] Full CI once, on `1a543a85e`: 19 of 20 stages, then `api-types` after its package was put into the worktree (`ci.py --group web`)
- [x] The user's yes, one ship with the new index (496 s), then live journeys (31 of 31) and the ten-minute watch (102 of 102 samples answered)
- [x] By hand on the live page: "keerthi rendezvous" opens Keerthi Redezvour, and Homes shows only homes with their count
- [x] `national_services_check.py` passes: 22 of 22 on 28 December, run `20261228T003825Z`. The first try, run `20261227T163711Z`: 16 of 22 passed and six never ran, because their file of expected route lengths was moved to the archive drive the same day.
  With the lengths the passed receipt of 23 December holds, five of the six pass. `route_latency` does not: 64 of its 120 requests were refused with 429, by the gateway's budget for directions, live since 26 December.
  Since 28 December the speed test keeps to that budget, 2 routes a second instead of 5, with the same time limits. Run alone on the live site it passes: 120 of 120 answered, p95 95 ms (limit 300), p99 98 ms (limit 800).
  The file of route lengths came back from the archive drive, with the same SHA-256 as before, for the run that passed
- [x] Measured on the server, 60 requests each: places p95 57 ms (limit 150), near spelling p95 80 ms against 81 ms for exact spelling (limit: 30 ms more). One request at a time, no load
- [x] 55 frames a second with 200 places: 60.0 in all 18 judged runs on 28 December, on the live site, with `scripts/testing/places_frame_rate.mjs`: pan, zoom and turn, three times each, with the Food filter at zoom 14
  (134 of the 200 in view) and with all groups at zoom 15 (155 in view). No frame took over 17.5 ms. 60 is also the most the browser draws. With a quarter of the processor time, once each: 60.0 too.
  Desktop Chromium on an Apple M4, 1280 by 1000; no phone was measured. The tool was seen to fail: 37 with each frame held up for 25 ms, 26 to 29 with a twentieth of the processor time.
  Results: `evidence/deploy/oracle-staging/places-frame-rate-20261228`
- [ ] The user's iPhone check
- [x] Records and `mistakes_and_improvements.md` of the local part
- [x] The same for the ship and the live journeys
