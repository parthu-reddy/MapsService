# Handover, 23 December 2026: phase 4 is live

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
files; message the CI/CD session only when one of you must act or wait. This approves nothing: still ask before a push to `main`, a ship or a download.

## State

- **Phases 1 to 3 are done** and live on staging; P3.9 passed 6 of 6 on 23 December 2026. Time the same tiles before and after a staging measurement.
- **P4.1 is done**: `Workspace.tsx` is split into `map/use*.ts` and testable logic (`camera`, `selection`, `gestures`, `filters`, `map-release`, `location`).
- **P4.2 is done** and committed. What was run, and what was not, is in the checklist.

## Phase 4 is finished and live

Shipped on 23 December as `6cd5e1888`, together with P5.1, P5.2, P6.1, P7.1, P7.2, P8.1 and P8.4. All of that is on `main`.
Next, each with the user's go-ahead: the rest of phase 5. The user decided on 23 December that any signed-in account may save its own places. That rule (migration 0036) is merged and tested but was not in this ship; it goes out with the next one.
After a ship run `scripts/testing/staging_main_checks.mjs OUT_DIR`. 
Phases 5 to 8 are built together and shipped once (EXECUTION.md, "One ship at the end").

## Phase 5: what was read before it started (nothing is built yet)

- **The live site's search is `internal/nationalrelease`** (`search.go`, `geocoder.go`, `config.go`, `server.go`), not `internal/countrysearch`, which phase 5's plan names in places.
  P5.3 and P5.5 must change this package; `internal/releasesearch/adapter.go` is the other release backend, with its own path allow-list.
- P5.3: `suggest.Open(ctx, suggest.Config{Directory, ManifestSHA})` and `Index.Suggest(ctx, Query, PINLookup)` exist. `nationalrelease.Config` has no index setting yet; without one
  the service must start and answer 503 `SUGGEST_UNAVAILABLE`. `s.postal.code(text)` finds a PIN. The search gate admits 8 requests at once, so typing needs a gate of its own.
- P5.5: `geocoder.Lookup` does not ask for `extratags`, and `type place` has no field for them.
- P5.3 and P5.5 both touch the geocoder package, `discovery.ts` and `contracts/openapi/discovery-candidate-v1.json`: run them one after the other.
- The browser must learn `suggest.available` from the startup document (`internal/releasebootstrap`, checked in `apps/web/src/map/startup.ts`).
- P5.4: `MapsRoutes.java` in the ApiGateway clone, policies `discovery-read` and `release-search`. The clone is clean on `codex/maps-production-integration`.
- The measured Bengaluru index is in the main checkout, `.tools/suggest/bengaluru-20261223/index/` (git-ignored). Do not rebuild it.
- `go` is not on the shell's path: `.tools/go/go1.27.5-darwin-arm64/go/bin/go` in the main checkout. Do not run two Docker test probes side by side; the upgrade probe refuses it.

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
- `main` and staging are free since 23 December 2026, 08:00 IST. The FasterPipeline sessions also push and deploy: ask them, and hear from them, before a
  push, a ship or a heavy run on this Mac. Merge `main` into this branch before the P4.12 push (it has the page-start fix as `8fbb93fc1`).
- Message it only when it must act or wait.

## What the user has approved, in their words

- "Start phase 3"; "ship phase 3 to staging once the browser suites pass"; "Yes, make it public" (one window, **used**).
- "Wait for phase 4" (the compression fix would go out with phase 4; the user has since approved the CI/CD session's ship directly, by its account).
- "start phase 4 once the measurement is done"; "start P4.2 once the suites pass".
- **The repository is public** since 23 December 2026, 03:00 UTC, and stays so until this plan and FasterPipeline are finished: the user's decision, recorded in
  `AGENTS.md` on `main` (`4d271f19a`). Do not make it private and do not ask for a window. Ship with `ship.py`, not `ship_public.py`, which closes it.
  Every push is public at once, on any branch: first run `repository_guard.py`, a secret scan of the new commits, and `validate_plan.py` in the main checkout.
- **Not approved:** a push of phase 4 to `main`, its ship, any download, any phase after 4. Ask each time.
- Told to the user, not yet answered: P12-T029 and P15-T025 are set aside on the old interface and rerun in P9.4.
