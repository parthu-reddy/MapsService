# Handover, 23 December 2026: P4.1 is done, P4.2 is next

Read `README.md`, `EXECUTION.md` and `Phase4_MapShell/{plan,checklist,validation}.md` first. Delete this file when P4.2 is done or a newer
handover replaces it.

## Where the work is

- Branch `claude/liquid-glass-phase2-6b177c`. It is **not pushed**; it is only on this Mac. Continue from it, not from `main`.
- Old worktree: `.claude/worktrees/liquid-glass-phase2-6b177c` under the main checkout. Leave it: `evidence/` there is git-ignored and holds
  the phase 3 staging reports (`evidence/P03/liquid-glass-phase3/`). The branch is checked out there, so a new worktree needs its own branch from it.
- On the branch and not on `main`: the recorder with normal graphics (`451a142a0`), the 0.3 s wait removed before the map
  (`lazy-panel.ts`, `LazyWorkspace.tsx`), the second staging measurement (phase 3 checklist), P4.1, and this draft of P4.2.

## State

- **Phases 1 to 3** are built and on `main`. **P3.9 is open**: `liquid_glass_ux.py phase3 --report` passes 3 of 6 checks on staging.
  Desktop first visits miss 3.0 s in 3 of 5 (2.6 to 3.5 s). `compressed` needs the deploy of `f401cd5be`. `single_round_trip` failed in one of 20
  visits: WebKit cuts off the first account check and starts it again just after the startup answer; the map does not wait for it.
  Do not raise a budget or weaken a check. After P3.9 passes, write `Phase3_FastStartAndServing/mistakes_and_improvements.md`.
- **P4.1 is done**: `Workspace.tsx` is split into `map/use*.ts` and testable logic (`camera`, `selection`, `gestures`, `filters`, `map-release`, `location`).
- **P4.2 is a draft in `Phase4_MapShell/draft-P4.2/`. It has never been compiled, tested or seen in a browser.** It is not in `apps/web/src`.

## Finish P4.2

1. Move the draft to `apps/web/src/shell/` and `tests/map/navigation.test.mjs`; delete the draft folder.
2. Still to write: `shell.css` (package tokens only), `LazyShell` in place of `LazyWorkspace`, `main.tsx` and `ReleaseWorkspace.tsx` on the shell
   (it passes `connection`), and unit tests for `space.ts`.
3. Hook changes the draft expects: `useMapInstance` returns `failed`; `useCamera` returns a stable `keepClear(map, space)`; `useSelection.press` returns
   whether it selected something; a selection survives a move (README decision 5), but a move before the first idle still cancels the restore.
4. `keepClear` sets MapLibre's own padding, so every panel's `fitBounds` and `jumpTo` lands in the free part with no panel edited. Keep the picture
   still when the sheet moves, and mark that move with event data so `movestart` does not treat it as the visitor's.
5. Replace `Workspace.tsx` in `scripts/dev/maplibre-assets.mjs` (preload) and `scripts/testing/liquid_glass_ux.py` (`WORKSPACE`), then delete it.
6. Take the layout rules out of `workspace.css`; the panels still need its panel rules until phases 5 to 7.

Decisions made: panels stay mounted and only the current level is shown; "layers" is a level; the browser's history holds level names only; a tap opens
the place only from home, results, place or layers, because other panels may be waiting for a point.

P4.2 to P4.8 break specs that look for the old sidebar, and P4.9 updates them. **Do not push to `main` between P4.2 and P4.9.** P4.1 and
everything before it can go to `main` once no ship is running.

## Local test setup

- This Mac lacks the newest Planetiler image. `scripts/basemap/probe.py` ran with `config/technology/P02-candidates.json`,
  `deploy/pins/planetiler.env` and `internal/nationaltiles/planetiler_pin.go` temporarily at `fddc00840`. Restore them (`git checkout --`) before a commit.
- It also needs `experiments/P02/node_modules` and `tools/api-types/node_modules` linked from the main checkout. Remove the links before a commit.
- Run Docker suites one at a time. Two at once fail each other with "unrelated resources missing", although every test passes.
- The Studio test "unadmitted extension" needs `scripts/mapexperience/probe.py --unadmitted-extension`; the area editor runner never sets it.

## Never run

`session_recovery.py` (sign-in recovery: the Keycloak image is not on this Mac and a download needs the user's yes) and the general specs of
`scripts/e2e/run.py` (they need a preview server). Phase 3 shipped without both, and the user knew.

## Other sessions and pull requests

- [ApiGateway pull request 13](https://github.com/parthu-reddy/ApiGateway/pull/13) is open for the Java agent's review and already live on staging. Do not merge its default branch.
- The CI/CD session (`local_508cbb0a-9dc5-4787-bef9-46f496619991`, or its successor) was shipping `main` at 06:26 IST on 23 December. **Until it
  writes that the ship is finished: no push to `main`, no commit in the main checkout, no visibility change.** Then measure staging on a quiet Mac
  (ask it for quiet and wait for the reply). That deploy has the compression fix, not the 0.3 s fix.
- Message it only when it must act or wait.

## What the user has approved, in their words

- "Start phase 3"; "ship phase 3 to staging once the browser suites pass"; "Yes, make it public" (one window, **used**).
- "Wait for phase 4" (the compression fix would go out with phase 4; the user has since approved the CI/CD session's ship directly, by its account).
- "start phase 4 once the measurement is done"; "start P4.2 once the suites pass".
- **Not approved:** another public window, a ship of phase 4, any download, any phase after 4. Ask each time.
- Told to the user, not yet answered: P12-T029 and P15-T025 are set aside on the old interface and rerun in P9.4.
