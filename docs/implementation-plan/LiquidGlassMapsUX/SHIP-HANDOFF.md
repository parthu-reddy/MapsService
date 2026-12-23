# Hand-off: finish and ship UI/UX phases 5 to 8 with CI/CD phase 7

Written 23 December 2026, 17:25 IST, for an agent who has seen none of the earlier work. Everything below is in this repository or named here. Where this file and
`HANDOVER.md` differ on what is approved or who does what, this file is newer.

## The goal

One ship to `https://maps.labouffe.in` that carries all of this branch and the gateway change. The user then wants one short check of the live site. Nothing here is live yet.

## Where everything is

| What | Where |
| --- | --- |
| This work, for the pull request | `claude/maps-phases-5-8-ship`, cut from `26d186a38`; 27 commits on top of `main` (`d3209e110`) plus this file |
| Browser checks and the fixes they lead to | `claude/ux-phases-5-8-d7c76d`, session "Build UI/UX phases 5 to 8 together". At 17:20 it had uncommitted edits in 8 files under `apps/web/src/{directions,search,shell}` and `tests/map`, and a new `scripts/testing/preview_main_checks.mjs`. They are **not** in this branch yet |
| Access suites and fonts (P8.3, P8.5, P8.6) | `claude/access-and-fonts-76d157`, session "Access tests and map fonts for the shared ship", started 17:19. Nothing committed yet |
| Gateway | ApiGateway pull request 13, `codex/maps-production-integration`: `a617ad4` (type-ahead) and `af88da5` (saved places) on top of `8ad37f8`. The clone is `~/Documents/MapsDependenciesClones.nosync/ApiGateway`. The fonts add one more commit |

Before you start, look at both branches and ask whether their sessions are still running. Two agents must not edit the same files. Merge each branch into this one with `--no-ff`
when it is committed and reviewed.

## What this branch changes

- **Search (phase 5):** one box for places, PIN codes and coordinates in either order, recent searches kept on the device, a results list, a full place card with checked
  opening hours, phone and website, and a PIN screen with offices, boundary and neighbours. The type-ahead server is built, but it stays off until an India index exists; Enter still searches.
- **Directions (phase 6):** the route appears once two stops are chosen, up to three routes for stops less than 50 km apart, stop pins that can be dragged, steps with an icon
  for every turn. The user's position is used only after pressing "Your location".
- **Your places and Studio (phase 7):** any signed-in account saves its own Home, Work and starred places (user decision, migration `0036`). Private search finds the user's
  own areas. Editing tools sit in Studio. Signing out clears saved places from the directions, the place card and the map pin.
- **Map look (phase 8, part):** the approved palette and icons, plainer wording, hints, an offline message and calmer motion.
- **CI/CD phase 7:** `ship.py` warns when a stage goes over `config/deploy/pipeline-budgets.json`; the ship, deploy and diagnose guides match the code.

## What was tested

- 316 map unit tests at `cc8131603`, the web build and the type check, reported by the building session for each package. The Go tests of the changed packages, per package.
- Saved places for any signed-in account: 14 cases on a real PostGIS database, the database suite with 36 migrations, the upgrade and rolling-upgrade rehearsals, metadata, all Go
  unit tests (`5ad524a36`).
- CI/CD phase 7: 69 ship tests; a planted defect was caught (`ae8019b0d`).
- Gateway: `MapsGatewayFilterTest` (31) and `MapsGatewayConfigurationTest` (19) at `af88da5`.
- Sign-out clearing: tested with the real session controller; 4 tests fail when the clearing is skipped.

## Not tested, or not finished

1. **Browser checks of the new screens** are running for the first time. `preview_main_checks.mjs` shows the new page against the live site's public answers, with a stand-in for
   sign-in, saved places and suggestions. It proves the page, not those services.
2. **`make permissions-test` and `make delivery-test`** have not run on this work. They need the pinned Keycloak image. **Saved places must not go live before both pass.**
3. **Fonts** for Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi and Odia (P8.3), one picture per script (P8.5) and their review (P8.6).
4. Signing in with a real account, saving against the real server, real phones, and other browsers.
5. Part of P8.8: button names and headings are not all in `copy.ts`, and requests do not wait while offline. Neither blocks the ship.
6. Old browser specs that still use the removed panels: `tests/e2e/private-projections*` and `maps-live/{lifecycle,hostile-content,boundaries,p05-authorization}`.
7. Known failing since phase 4, cause not found: `compatibility/client.spec.ts:128`, `workflows/flows.spec.ts:23` (a slow memory leak is possible), `areapublication`.

Hidden on the live site on purpose: saved routes and analyses. The national directions service issues no `save_selection` ticket (`internal/nationalrelease`), so they need a server change first.

## What the user has decided

- **Approved:** downloading the pinned Keycloak image (`quay.io/keycloak/keycloak@sha256:5cc3f249dea86003ccd0377077a3cc70cbf24686bd2a86260ef85ab1aebc9eda`, about 264 MB) and the seven
  Noto fonts at the commit pinned in `experiments/P02/cartographic/fonts/font-lock.json` (about 1 MB); pushing `claude/maps-phases-5-8-ship` and the gateway branch for their pull requests.
- **Not approved:** merging either pull request, the ship, any other download, and the India type-ahead index (U3: where to build it). Ask once, for merge and ship together.
- Test only the few main things, once. Rerun only what failed, and list the rest as not tested. Say at once when an estimate slips.
- The repository stays public until both plans finish. Before every push: `python3 scripts/dev/repository_guard.py`, a secret scan of the new commits, and
  `python3 scripts/deploy/validate_plan.py` in the main checkout. Never print or commit keys, the deploy target or server addresses.
- No vulnerability scan (on hold), no national build, no use of the Food Delivery server, no wipe of the staging database. Migrations `0001` to `0035` are live: never edit them.

## Steps to the finish

1. Merge the two branches above once they are committed and reviewed. Read the diffs yourself; a session's report is not proof.
2. Confirm that both access suites pass on the merged branch. Run Docker suites one at a time.
3. Run once: the web unit tests, build and type check, the Go tests of changed packages, `make contracts-check`, `python3 -m unittest tests.deploy.test_ship`,
   `python3 scripts/testing/liquid_glass_plan.py`, `python3 scripts/testing/pipeline_plan.py`, `python3 scripts/dev/repository_guard.py`.
4. Move `deploy/java-integration.json` from `8ad37f8` to the pushed gateway commit, so that the ship builds the gateway with it.
5. Ask the user to approve the merges and the ship. List what was not tested.
6. After the yes, follow `.claude/skills/ship-to-staging/SKILL.md`: merge into `main`, then `python3 scripts/deploy/ship.py` from the main checkout. The gateway must be live no later
   than the page. Page, services and map bundle go out together, because page and server each refuse the other's old shape. If the ship cannot do both in that order, stop and say so.
7. After the ship: `node scripts/testing/staging_main_checks.mjs OUT_DIR` once, `p14_oracle.py --record-answers`, then delete the stand-in loop in `tests/performance/p14-fixture.mjs`.
   `staging_main_checks.mjs` was written for the phase 4 page: expect to update its selectors for the new screens first.
8. Ask the user to sign in, save Home and remove it. No agent can sign in for them.
9. Record: tick the open lines in the phase 5 to 8 checklists, write `PROGRESS.md` and the lessons, and replace `HANDOVER.md` and this file.
10. Keep the ship's receipt: it is the first of the two ships that CI/CD phase 7 measures (P7.2 and P7.4 stay open until the next ordinary ship).

If something breaks after the ship, tell the user at once and offer a rollback: `python3 scripts/deploy/stack.py deploy --rollback <pin>`; the deploy skill names the pins that can go back.

## Local setup

- `go` is `.tools/go/go1.27.5-darwin-arm64/go/bin/go` in the main checkout and is not on the shell's path. The rest is in `HANDOVER.md`, "Local setup".
- Do not delete worktrees or untracked files you did not create. The main checkout holds five such files that belong to other work.
