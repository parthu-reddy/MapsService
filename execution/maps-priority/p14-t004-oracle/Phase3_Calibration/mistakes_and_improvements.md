# Phase 3 mistakes and improvements (observed, 16 December 2026)

## Mistakes

1. **The recorder was written against a fixture, not real rows, and assumed two things about tiles.** Running it on
   bounded run 1 (scaled to 20 s) refused the run.
   - It assumed the tile cases were all 1,200 declared tiles. They are the 1,169 that answered 200 at readiness;
     31 were 204.
   - It assumed each declared tile was unique. (10, 720, 457) is declared for two cities.
   Both fixes come with tests and planted defects. Lesson: dry-run a recorder on the first real bounded run before the
   run of record.
2. **ACL probes and the read-back took a busy refusal as an answer.** Three probes and one read-back GET got 429
   `AREA_BUSY` from the saved-area handler's two slots, and the gates counted them as failures of ACL or of a write.
   Setup already waited out `Retry-After`; the probes and read-back now do too, with every refused attempt counted
   (E13). The fixture only modelled `AREA_BUSY` for setup POSTs; its new `busyGets` option models it for GETs.
3. **The Phase 3 plan said "placement changes only" and its validation counted `unsent_capacity` as a generator
   drop.** Both were wrong for this host.
   - A tooling defect (2) needed code, recorded as E13 with its run.
   - The in-flight drops came from service latency, with the generator not the limit (dispatch lag p95 31 ms, event
     loop 0.34; E14). They belong to the smoke's item 5, not to calibration.
   The criterion was not edited after the fact; the checklist records it as not met, with the reason.

## Improvements

- Two bounded runs (of the three allowed) were enough. The second confirmed the retries live: read-back complete
  with 0 lost; 29 of 30 probes correct, the thirtieth limited by the 20 s window.
- `--summary` and the scratch dry-run of `record.py` together showed what the smoke would judge before it ran,
  without changing validation.md.
