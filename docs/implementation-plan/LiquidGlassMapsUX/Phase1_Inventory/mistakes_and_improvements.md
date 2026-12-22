# Phase 1: mistakes and improvements

22 December 2026.

## Mistakes

1. **The first map design could not be used.** The plan asked for one row per test locator with its line: 3,548 rows, each needing a
   hand-made target, stale after any test edit. Now there is one row per distinct selector (707), without lines, and only the 258 that
   match no control need a target. Look at real output before fixing a format.
2. **Two of the three trial faults were in the brief's own assumptions.** It mirrored the test project's software graphics, which
   measured 13 to 18 frames a second where the graphics chip gives 60. It also accepted a route pair nobody had shown to be routable.
3. **A page that polls never becomes quiet.** The first full run was lost because the five-second session check had just begun when the
   recorder stopped listening.
4. **"Exit code 0" was `tail`'s.** The first full run was called clean until its files were read. Take the tool's own exit status.
5. **"Outside" was nearly given to real controls.** Two suites look like fixture pages but mount the real Maps components.

## What worked

- One-sample trials against the live site before the five-sample run found two of the faults in 90 seconds each.
- Sending a package back to the agent that built it, with the surviving defects named, took one round each time.
- Agreeing the site and the order of pushes with the CI/CD session by message. Nothing collided.

## For the next phases

- `inventory_current` goes stale when any session changes a control or a test selector. Run `ui_inventory.mjs --write` first, then
  give the new rows a target.
- Tests that need Vite, ajv or another installed package go in `tests/map`; `tests/foundation` runs without them.
