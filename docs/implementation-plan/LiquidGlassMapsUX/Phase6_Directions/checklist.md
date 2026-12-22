# Phase 6 checklist

Pitfalls: CP-012, CP-028, CP-046, CP-095, CP-109. Read `internal/routinggraph/directions.go`, `internal/routing/directions.go`,
`internal/nationalrelease/routes.go` and their tests in full first.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P6.1 · Sonnet** (after P4.12): Failing Go tests, then code: maneuver `type` for every engine value (table
      generated from the enum), `street_names` limits, `roundabout_exit_count`, `summary.via`. Update both routing
      contracts and saved-route decoding in the same change.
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
