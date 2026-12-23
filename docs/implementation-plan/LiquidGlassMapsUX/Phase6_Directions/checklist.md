# Phase 6 checklist

Pitfalls: CP-012, CP-028, CP-046, CP-095, CP-109. Read `internal/routinggraph/directions.go`, `internal/routing/directions.go`,
`internal/nationalrelease/routes.go` and their tests in full first.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P6.1 · Sonnet** (after P4.12): Failing Go tests, then code: maneuver `type` for every engine value (table
      generated from the enum), `street_names` limits, `roundabout_exit_count`, `summary.via`. Update both routing
      contracts and saved-route decoding in the same change.
      Built 23 December 2026 and shipped the same day in `6cd5e1888`; a real Bengaluru route on staging answered with types and `via`.
      - Decisions: all 46 engine values have their own word. A missing `type` is a malformed answer and is refused. A name
        over 256 bytes is dropped, not cut. `via` counts the first name of each step, longest first, and may be empty.
        **Four** contracts carry a maneuver, not two, so all four changed.
      - Verified: Go tests of the 23 packages with tests that depend on `routinggraph`, vet of the tagged native tests, web type check,
        web unit tests, `make contracts-check`, repository guard. 13 planted defects (9 Go, 4 web) each failed a named test.
        The pinned Valhalla image answered the 25 recorded requests again: the same answers apart from the new fields and
        identities, all 25 valid under the new contract and refused by the old one. That recording replaced
        `tests/fixtures/savedroutes/native-directions.json`.
      - That recording's run (`20261223T083635.005181Z`) is marked failed. Every native case passed; its last step, installing the
        schema checker's packages, failed because `scripts/directions/probe.py` does not copy `apps/web/.labouffe-ui`. The
        schema check was then run by hand with installed packages and passed.
      - Open: the small test graph has no roundabout, ferry or ramp, so `roundabout_exit_count` and those types are covered
        by unit tests only; confirm them on a real India route in P6.2.
      - At the ship of 23 December: page and server must go out together, since each refuses the other's old shape. Saved
        routes made before it can no longer be opened. Then run `p14_oracle.py --record-answers` and delete the stand-in
        loop in `tests/performance/p14-fixture.mjs`.
      - Open: no browser suite was run. Receipts that pin the changed files wait for phase 9.
- [x] **P6.2 · Sonnet** (after P6.1): Measure India alternates once on the Oracle host, a few routes only, against the engine directly. Confirm first that nothing else is measuring there.
      Measured 23 December 2026 with `scripts/performance/alternates_probe.py` (8 pairs, 3 times each, straight to the
      engine). One route: median 58 ms, p95 740 ms. Three routes: median 71 ms, p95 908 ms, against a limit of 4 s. Engine
      memory 1.86 to 1.93 GB. Two pairs (6 of 24 answers) found no road within 50 m, with and without alternates. The figures
      leave out our own check of each extra route. Bengaluru places for §6.2b: 22 of 24 named pairs routed, 2 refused with
      `PATH_VERIFICATION_UNAVAILABLE`.
- [x] **P6.3 · Opus** (after P6.2): Review P6.1. Decide on plan §6.2b. Apply the rule in plan §6.2: enable alternates in all four places
      together, or record why not.
      Decided 23 December 2026:
      - Alternatives are on for India, between two stops less than 50 km apart. Three long routes would not fit the 2 MiB
        answer (Delhi to Bengaluru grows from 119 to 387 kB at the engine alone), so a longer trip shows one route.
      - An extra route that is private, repeated, not verifiable or out of time is left out and logged as
        `alternative_dropped`. It never costs the user the first route. A first route that needs a retry still gets one route.
      - §6.2b: no server change now. No named pair in the sample was refused for a private road or for no road nearby.
        City-centre points still can be. Moving the start to the nearest public road needs an engine search that
        leaves private roads out, and an answer that says how far the start moved; neither exists. Until then P6.5 names the
        reason and the stop, and P6.6 lets the user drag it.
      - Page and server must go out together: each refuses the other's old shape.
- [x] **P6.4 · Sonnet** (after P6.1): Client logic, tests first: stop list, automatic calculation, cancelling old
      requests, validation of the new fields, icon for every `type`.
- [x] **P6.5 · Sonnet** (after P6.3, P6.4): Directions level: stops, mode control, truck and ferry options, route cards.
      Delete `RoutePanel.tsx` once moved.
- [x] **P6.6 · Sonnet** (after P6.5): Steps level, route and alternative lines, draggable stop pins with a keyboard
      equivalent.
- [x] **P6.7 · Sonnet** (after P6.6): Save route and road details with unchanged privacy behaviour. Delete
      `SavedRoutePanel.tsx` once moved.
- [x] **P6.8 · Sonnet** (after P6.7): Update the directions spec for the main checks in `validation.md`, run them once and take the pictures. List the rest as not tested.
- [x] **P6.9 · Opus** (after P6.8): Review diff and pictures, commit, ship through a Sonnet agent, one staging check. `PROGRESS.md` and lessons.
      Shipped 23 December 2026 at `ba347ff28`, after the gateway on its own at `98cabc14b`. The live main checks passed 20 of 20, once:
      route, steps and a dragged stop. The live answers were recorded again and the stand-in in `p14-fixture.mjs` is deleted. Not tested: choosing between several routes.

## P6.5 to P6.7 record, 23 December 2026

- Unit tests, build and type check pass. The browser came with P6.8, below.
- **Your location is never a default.** The plan set it as the start wherever permission exists. It is now an option to press, so a position is never sent unasked.
- **Saved routes** moved to the account level and road details to the steps. Both stay hidden on the live site: its directions carry no
  `save_selection` (see the end of phase 7's checklist).
- Motorcycle and transit are no longer listed: they were never available.

## P6.8 record, 23 December 2026: main checks

- **Pass:** two stops give a route with steps and no Calculate button (Chromium light and dark, iPhone); dragging a stop changes the route (Chromium).
  The live route service answered. It has one route today, so the choice between several was not seen.
- **Found by looking, and fixed:** search ids and hashes stood under every stop (now in "About these directions"); the radio button of a route card
  filled a line of its own; "Add stop" broke in two; the PIN areas of an earlier search covered the route.
- **Not fixed, and already so on the live site:** the route service refuses a stop more than 50 m from a road. The first result for Cubbon Park and
  for Vidhana Soudha is such a point, so directions to them fail with "One stop is more than 50 metres from a road".
  **Fixed and shipped 23 December 2026 (`b8540cc9f`).** Of 54 well-known places, the middle of 31 has no car road within 50 m. On the pinned India graph, 210 of 216 routes by car and on foot, to and
  from each, now succeed. The rest: Kaziranga National Park (four; 2.6 km from a road) and two walks whose path the engine cannot confirm, as before. Slowest 1.2 s on the Mac.
- The older browser specs still name controls that are gone; they were not updated and not run, and are listed in `HANDOVER.md`.
