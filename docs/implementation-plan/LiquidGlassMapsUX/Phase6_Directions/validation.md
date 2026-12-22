# Phase 6 validation

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/routinggraph/... --package ./internal/routing/... --package ./internal/countryrouting/...
make contracts-test && make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/testing/run.py --suite map --grep 'direction|route' --project chromium-desktop --project webkit-ios-emulated
python3 scripts/e2e/maps_session.py --origin "$MAPS_PREVIEW_ORIGIN" --live-stack --project chromium-desktop --grep routing
python3 scripts/testing/liquid_glass_ux.py phase6 --report <run>/report.json --measurements <run>/routing-measure.json
```

`liquid_glass_ux.py phase6` asserts:

- **enum_complete:** the script parses `DirectionsLeg_Maneuver_Type_name` from `enginepb/directions.pb.go` with a
  new Go AST helper written in this phase (`go run scripts/testing/goenum.go`). It checks that every engine value has a mapping in the Go table
  and an icon in the client table (parsed AST). A missing value fails.
- **contract_shape:** routing contract JSON (loaded with `json`) declares `type`, `street_names` and `summary.via`
  with their bounds. No `/v2` path exists. The client validator rejects the hostile fixtures in
  `tests/map/directions.test.mjs`.
- **alternatives_consistent:** the capability `alternatives_supported` for each scope equals the measured decision
  in `routing-measure.json`. The client request matches the capability, read from a Playwright-captured request body.
- **no_calculate_button:** the AST has no button named "Calculate directions". A route request is observed within
  one epoch after the stops become valid (Playwright network log).
- **drag_updates_route:** in the Playwright report, dragging a stop pin changes the request's stop and the rendered
  route.
- **targets_realised / old_panels_gone:** as in earlier phases.

Seen failing first: one engine enum value removed from the map, a capability/request mismatch planted, a Calculate
button reintroduced, and `RoutePanel.tsx` left in place.
