# Handover, 23 December 2026: P4.2 is done, P4.3 is next

Read `README.md`, `EXECUTION.md` and `Phase4_MapShell/{plan,checklist,validation}.md` first; the checklist's "P4.2" section is the pattern to
copy. Delete this file when phase 4 is done or a newer handover replaces it.

## Where the work is

- Branch `claude/epic-wilson-404829`, commit `d9003dafc` and this handover's own commit. It is **not pushed**; it is only on this Mac. It contains
  `claude/liquid-glass-phase2-6b177c`. Continue from it, not from `main`.
- Leave two worktrees in place: `.claude/worktrees/liquid-glass-phase2-6b177c` (its git-ignored `evidence/P03/liquid-glass-phase3/` holds the phase 3
  staging reports) and `.claude/worktrees/epic-wilson-404829` (`evidence/P06/map-runs/` holds the P4.2 runs and screenshots).

## One phase, one session

Relayed from the user on 23 December 2026: finish a whole phase in one session, because too many sessions also waste tokens. After a phase, update
this file and move the next phase to one fresh session, once the user has approved that phase. Switch mid-phase only when the session truly cannot
continue, and only at a committed clean point. Keep a session small: Sonnet subagents build, run long tests and read logs; long output stays in
files; message the CI/CD session only when one of you must act or wait. This approves nothing: still ask before a public window, a ship or a download.

## State

- **Phases 1 to 3** are built and on `main`. **P3.9 is open**: `liquid_glass_ux.py phase3 --report` passes 3 of 6 checks on staging.
  Desktop first visits miss 3.0 s in 3 of 5 (2.6 to 3.5 s). `compressed` needs the deploy of `f401cd5be`. `single_round_trip` failed in one of 20
  visits: WebKit cuts off the first account check and starts it again just after the startup answer; the map does not wait for it.
  Do not raise a budget or weaken a check. After P3.9 passes, write `Phase3_FastStartAndServing/mistakes_and_improvements.md`.
- **P4.1 is done**: `Workspace.tsx` is split into `map/use*.ts` and testable logic (`camera`, `selection`, `gestures`, `filters`, `map-release`, `location`).
- **P4.2 is done** and committed. What was run, and what was not, is in the checklist.

## Next: P4.5 to P4.11

- P4.5 to P4.7 all edit `shell/Levels.tsx` or `Shell.tsx`: run them one at a time. Sonnet builds, Opus briefs, reviews, plants a defect and commits.
- **P4.3 is done**: a theme change restyles the map in place; a coverage change still builds a new one. The shell itself stays light in the dark style.
- **P4.4 is done**: the control cluster, following, single-key shortcuts and their help. A new shortcut goes in `shell/shortcuts.ts` and `KeyboardHelp.tsx`.
- P4.7: `Selection status` and the visible-feature list are in the home level; the place level is the old inspector's text.
- P4.8: `workspace.css` still holds the panels' own rules, with literal colours. The panels need them until phases 5 to 7, so move them to tokens
  instead of deleting them. `style.css` now styles only the placeholder screen and `.account`.
- P4.7: a tapped feature has no highlight yet (plan section 4); a full style replacement drops `feature-state`, so set it again on `style.load`.
- P4.9: MapLibre's compass and zoom buttons had other names, and phones now have no zoom buttons: change those selectors. The older browser specs look for the sidebar and must open the right level first. They were **not run** after P4.2. In WebKit the native
  selects are only 20 px high.
- **Do not push to `main` between P4.2 and P4.9.** P4.12 needs the user's new yes.

## Local test setup

- Scripts for this are in the sessions' shared notes folder
  (`~/Library/Application Support/Claude/side-session-notes/local_8fa35cfc-a873-4ad1-ab30-1eaa162ccd77/`), all run from the worktree's root:
  `setup-worktree.sh` clones dependencies, tools and the basemap archive into a new worktree; `map-suite.sh --project P --grep G` runs the map suite with
  the older pins swapped in for the run only; `plant-unit-defects.py DIR` plants defects in a copy; `contact-sheet.py OUT WIDTH COLUMNS FILES` joins screenshots.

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
