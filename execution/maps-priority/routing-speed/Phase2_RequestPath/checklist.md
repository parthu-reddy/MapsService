# Phase 2 checklist

- [x] Tests written; each seen red with its defect planted (re-check in path inspection; slots 1; no slot wait; no log).
- [x] `directionsConfigured`: one `Check`, bounded attempt loop (`directionsAttempt`); `inspectProfilePath(ctx, leg,
      opt, check, chunk)` separates the readiness check from country chunking.
- [x] `countryrouting.Graph.stable`: passed sweep reused < 1 s (monotonic clock, backwards step re-sweeps), mutex,
      failures never reused (`TestOriginalWayPolicyLookupModesMissingAndStableIdentity`, literal 1 s asserted).
- [x] Country pool: `CountryEngineSlots` = 2, `MaxConnsPerHost` = slots, `SlotWait` 250 ms for route/trace,
      `QueueSnapshot.WaitingOperations`. `Check` keeps its existing 2 s queue for a slot.
- [x] `country_directions` log line: attempts, avoided_edges, duration, error_kind; no coordinates or ids.
- [x] Pinned-toolchain vet + tests of all 13 packages that import routinggraph/countryrouting pass; gofmt clean.
- [ ] Shipped and measured on Oracle (Phase 3).
- [ ] mistakes_and_improvements.md after Phase 3 acceptance.
