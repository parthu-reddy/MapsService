# Phase 8 checklist

Pitfalls: CP-012, CP-095. Read `docs/development/MAP-ASSETS.md`, `scripts/mapassets/build.py`,
`internal/mapassets/assets.go` and `apps/web/src/countryStyle.ts` first.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P8.1 · Opus** (after P2.9): Choose the light and dark palette, road ramps and label hierarchy as named values in
      `build.py`. Write the `style_contrast` and `no_saturated_conflict` checks and judge rendered samples at four
      zooms.
- [ ] **P8.2 · Sonnet** (after P8.1): Apply the palette to every layer, with Python tests in `tests/deploy/`, so CI runs
      them. Delete `countryStyle.ts` and move its test cases.
- [ ] **P8.3 · Sonnet** (after P8.2): Add pinned fonts for Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi
      and Odia. Change all four lists together, with the gateway PR prepared. Second label line. Re-measure bundle limits.
- [ ] **P8.4 · Opus** (after P8.1): Redraw the POI icons as original artwork (1x, 2x) and record their provenance.
- [ ] **P8.5 · Sonnet** (after P8.3, P8.4): Write `scripts_render` and the other style checks with planted defects.
      Build the bundle and run the assets suite.
- [ ] **P8.6 · Opus** (after P8.5): Review rendered maps in both themes, in cities of each script. Open the gateway PR,
      commit, ship the gateway first, then the bundle, through a Sonnet agent.
- [ ] **P8.7 · Opus** (after P4.12): Write the wording for `shell/copy.ts`: plain, kind and active, with the required
      procedure strings kept exactly.
- [ ] **P8.8 · Sonnet** (after P8.7, P5.12, P6.9, P7.9): Move every visible string to `copy.ts`. Automatic theme, motion
      fixes, hints, haptics and the offline message, tests first.
- [ ] **P8.9 · Sonnet** (after P8.8): Write the comfort checks with planted defects, run the suites, take the
      screenshots.
- [ ] **P8.10 · Opus** (after P8.6, P8.9): Review, commit, ship through a Sonnet agent. `PROGRESS.md` and lessons.
