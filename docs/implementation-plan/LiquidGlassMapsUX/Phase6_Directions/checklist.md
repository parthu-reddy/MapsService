# Phase 6 checklist

Pitfalls: CP-012, CP-028, CP-046, CP-095, CP-109. Read `internal/routinggraph/directions.go`, `internal/routing/directions.go`,
`internal/nationalrelease/routes.go` and their tests in full first.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P6.1 · Sonnet** (after P4.12): Failing Go tests, then code: maneuver `type` for every engine value (table
      generated from the enum), `street_names` limits, `roundabout_exit_count`, `summary.via`. Update both routing
      contracts and saved-route decoding in the same change.
- [ ] **P6.2 · Sonnet** (after P6.1): Measure India alternates once on the Oracle host, a few routes only, against the engine directly. Confirm first that nothing else is measuring there.
- [ ] **P6.3 · Opus** (after P6.2): Review P6.1. Decide on plan §6.2b. Apply the rule in plan §6.2: enable alternates in all four places
      together, or record why not.
- [ ] **P6.4 · Sonnet** (after P6.1): Client logic, tests first: stop list, automatic calculation, cancelling old
      requests, validation of the new fields, icon for every `type`.
- [ ] **P6.5 · Sonnet** (after P6.3, P6.4): Directions level: stops, mode control, truck and ferry options, route cards.
      Delete `RoutePanel.tsx` once moved.
- [ ] **P6.6 · Sonnet** (after P6.5): Steps level, route and alternative lines, draggable stop pins with a keyboard
      equivalent.
- [ ] **P6.7 · Sonnet** (after P6.6): Save route and road details with unchanged privacy behaviour. Delete
      `SavedRoutePanel.tsx` once moved.
- [ ] **P6.8 · Sonnet** (after P6.7): Update the directions spec for the main checks in `validation.md`, run them once and take the pictures. List the rest as not tested.
- [ ] **P6.9 · Opus** (after P6.8): Review diff and pictures, commit, ship through a Sonnet agent, one staging check. `PROGRESS.md` and lessons.

# Phase 6 checklist

Pitfalls: CP-012, CP-028, CP-046, CP-095, CP-109. Read `internal/routinggraph/directions.go`, `internal/routing/directions.go`,
`internal/nationalrelease/routes.go` and their tests in full first.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P6.1 · Sonnet** (after P4.12): Failing Go tests, then code: maneuver `type` for every engine value (table
      generated from the enum), `street_names` limits, `roundabout_exit_count`, `summary.via`. Update both routing
      contracts and saved-route decoding in the same change.
      Built 23 December 2026 on the local branch `claude/route-details`, before P4.12 by the user's go-ahead: phase 4 does
      not change `directions.ts`. Not pushed or shipped. Tick this box once P4.12 is ticked; the plan check refuses it earlier.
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
      - Open, at the next ship: page and server must go out together, since each refuses the other's old shape. Saved
        routes made before it can no longer be opened. Then run `p14_oracle.py --record-answers` and delete the stand-in
        loop in `tests/performance/p14-fixture.mjs`.
      - Open: no browser suite was run. Receipts that pin the changed files wait for phase 9.
- [ ] **P6.2 · Sonnet** (after P6.1): Measure India alternates and drag-recalculate time on the Oracle host, against the engine directly. Confirm
      first that nothing else is measuring there.
- [ ] **P6.3 · Opus** (after P6.2): Review P6.1. Decide on plan §6.2b. Apply the rule in plan §6.2: enable alternates in all four places
      together, or record why not.
- [ ] **P6.4 · Sonnet** (after P6.1): Client logic, tests first: stop list, automatic calculation, cancelling old
      requests, validation of the new fields, icon for every `type`.
- [ ] **P6.5 · Sonnet** (after P6.3, P6.4): Directions level: stops, mode control, truck and ferry options, route cards.
      Delete `RoutePanel.tsx` once moved.
- [ ] **P6.6 · Sonnet** (after P6.5): Steps level, route and alternative lines, draggable stop pins with a keyboard
      equivalent.
- [ ] **P6.7 · Sonnet** (after P6.6): Save route and road details with unchanged privacy behaviour. Delete
      `SavedRoutePanel.tsx` once moved.
- [ ] **P6.8 · Sonnet** (after P6.7): Update the directions and saved-route specs. Write the `phase6` checks with
      planted defects. Run the suites and take the screenshots.
- [ ] **P6.9 · Opus** (after P6.8): Review diff and screenshots, commit, ship through a Sonnet agent, measure on
      staging. `PROGRESS.md` and lessons.
