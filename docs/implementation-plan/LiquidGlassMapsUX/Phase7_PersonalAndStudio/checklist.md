# Phase 7 checklist

Pitfalls: CP-010, CP-046, CP-054, CP-056, CP-114. Memory: acceptance-evidence review lessons (unknown-ID parity, assert
every oracle). Saved places were approved by the user on 11 December 2026 (INPUT-DECISIONS.md).

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P7.1 · Opus** (after P4.12; started early, 23 December 2026): Saved places: schema (edit the existing migration set in place), contract, and the
      failing authority tests: owner scope, identical answers for unknown, foreign and archived IDs, revocation, session
      change, cache identity, one active Home and Work, limit of 500.
- [ ] **P7.2 · Sonnet** (after P7.1): Implement store and handlers on the `internal/savedroutes` pattern until those
      tests pass, unedited. Add the native PostGIS test and the cleanup table entry.
- [ ] **P7.3 · Sonnet** (after P7.2): Gateway policies for the new paths on `codex/maps-production-integration`, with
      tests.
- [ ] **P7.4 · Opus** (after P7.2, P7.3): Security review of P7.2 and P7.3 before any interface uses them. Open the
      gateway PR.
- [ ] **P7.5 · Sonnet** (after P7.4, P5.12): Account menu, Your places, Home and Work chips, star pins, and Save on the
      place card.
- [ ] **P7.6 · Sonnet** (after P7.5): Private overlays, private search group and areas at a point. Nothing private is
      requested while signed out. Check why national mode hides a panel before showing it.
- [ ] **P7.7 · Sonnet** (after P7.6, P6.9): Studio mode: tool rail and panels, scope gate, public view restored on exit.
      Delete the stacked panels once moved.
- [ ] **P7.8 · Sonnet** (after P7.7): Update the private and Studio specs. Write the `phase7` checks with planted
      defects. Run the suites and take the screenshots.
- [ ] **P7.9 · Opus** (after P7.8): Review diff, privacy and screenshots, commit, ship through a Sonnet agent, run the
      live journey. `PROGRESS.md` and lessons.
