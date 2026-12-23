# Hand-off: finish and ship UI/UX phases 5 to 8 with CI/CD phase 7

Written 23 December 2026, 17:40 IST, for an agent who has seen none of the earlier work. Everything below is in this repository or named here. Where this file and
`HANDOVER.md` differ on what is approved or who does what, this file is newer.

## The goal

One ship to `https://maps.labouffe.in` that carries all of this branch and the gateway change. The user then wants one short check of the live site. Nothing here is live yet.

**Nobody else is working on this.** The earlier sessions stopped at the user's request and have no uncommitted files. The building is done; what is left is
to review and merge two branches, run the few checks below, ask the user, and ship.

## Where everything is

| What | Where |
| --- | --- |
| This branch, MapsService pull request 41 (draft) | `claude/maps-phases-5-8-ship`: phases 5 to 8 as built at `26d186a38`, CI/CD phase 7, and this file |
| Browser fixes and the main checks (P5.11, P6.8) | `claude/ux-phases-5-8-d7c76d`: 2 more commits, `8ede54200` and `59bcea539`. **Local only, on this Mac** |
| Seven map fonts and the access suites (P8.3, P8.5, P8.6) | `claude/access-and-fonts-76d157`: 1 more commit, `6654669b1`. **Local only, on this Mac** |
| Gateway, ApiGateway pull request 13 | `codex/maps-production-integration`: `8ad37f8`, `a617ad4` (type-ahead), `af88da5` (saved places) are pushed. `ec651aa` (fonts) is **local only**, in `~/Documents/MapsDependenciesClones.nosync/ApiGateway` |

A trial merge of the two local branches conflicts only in `HANDOVER.md`: keep the version of `claude/ux-phases-5-8-d7c76d` and add from the other the line about the glyph folder.

Keep these; git ignores them and they exist once:

- `.tools/mapassets/glyphs/20261223T115630Z` in the main checkout: the letter shapes that the new map bundle is built from. The ship needs it.
- The worktrees `ux-phases-5-8-d7c76d` (pictures in `evidence/ux-main-checks-20261223`) and `access-and-fonts-76d157` (evidence of the access suites).

## What this branch changes

- **Search (phase 5):** one box for places, PIN codes and coordinates in either order, recent searches kept on the device, a results list, a full place card with checked
  opening hours, phone and website, and a PIN screen with offices, boundary and neighbours. The type-ahead server is built, but it stays off until an India index exists; Enter still searches.
- **Directions (phase 6):** the route appears once two stops are chosen, up to three routes for stops less than 50 km apart, stop pins that can be dragged, steps with an icon
  for every turn. The user's position is used only after pressing "Your location".
- **Your places and Studio (phase 7):** any signed-in account saves its own Home, Work and starred places (user decision, migration `0036`). Private search finds the user's
  own areas. Editing tools sit in Studio. Signing out clears saved places from the directions, the place card and the map pin.
- **Map look (phase 8, part):** the approved palette and icons, plainer wording, hints, an offline message and calmer motion. The fonts branch adds local names in
  Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi and Odia.
- **CI/CD phase 7:** `ship.py` warns when a stage goes over `config/deploy/pipeline-budgets.json`; the ship, deploy and diagnose guides match the code.

## What was tested

Checked by the coordinating session against the saved reports:

- **Browser, main checks:** 28 of 28 pass at `8ede54200`. Desktop light and dark, emulated iPhone, type-ahead off, and an account: map, suggestion, PIN, route with steps, dragging a
  stop, save Home, directions home, Studio, sign-out clearing Home, remove Home. The page is the new one; public data comes from the live site; sign-in, saved places and
  suggestions are answered by a stand-in. It proves the page, not those services.
- **Access suites:** `make permissions-test` and `make delivery-test` both passed at `6654669b1`
  (`evidence/P05/permission-runs/20261223T115228.446418Z`, `evidence/P05/delivery-runs/20261223T115438.120884Z` in that worktree).

Reported by the sessions that built the work:

- 325 map unit tests, the web build, the type check, the contracts check and the Go tests of changed packages at `8ede54200`.
- Saved places: 14 cases on a real PostGIS database, the database suite, the upgrade and rolling-upgrade rehearsals, and all Go unit tests at `5ad524a36`.
- CI/CD phase 7: 69 ship tests; a planted defect was caught.
- Gateway at `ec651aa`: `MapsGatewayFilterTest` (31), `MapsGatewayConfigurationTest` (20), `MapsCorsFilterTest` (4).
- The deploy tests went over the 120 s limit of the hosted `quick` group on the busy Mac and passed alone in 1:40. Watch that group in CI.

## Not tested, or not finished

1. **`6654669b1` has not had its full review.** Its own session reviewed it, and a second reader stopped partway. Read the whole diff before merging. Its gateway commit
   `ec651aa` was read by two sessions, with nothing found.
2. **The two branches together.** The browser checks ran without the fonts branch, which also changes MapLibre's worker file, and without the new map colours.
3. Signing in with a real account, saving against the real server, the real suggestion service, and choosing between several routes.
4. The new font addresses through a running gateway and Cloudflare. Real phones, Firefox and desktop Safari.
5. Four probe scripts changed on the fonts branch, the native tile test, and the hosted `performance` group.
6. About 19 old browser test files that name removed controls; `HANDOVER.md` on `claude/ux-phases-5-8-d7c76d` lists them. No hosted check runs them.
7. Known failing since phase 4, cause not found: `compatibility/client.spec.ts:128`, `workflows/flows.spec.ts:23` (a slow memory leak is possible), `areapublication`.
8. Part of P8.8: some button names are not in `copy.ts`, and requests do not wait while offline. It does not block the ship.
9. Directions to Cubbon Park and Vidhana Soudha fail, because their first search result is more than 50 m from a road. The live site does this today. Not part of this ship.

Hidden on the live site on purpose: saved routes and analyses. The national directions service issues no `save_selection` ticket (`internal/nationalrelease`), so they need a server change first.

## What the user has decided

- **Done with the user's approval:** the Keycloak image and the seven fonts are downloaded; this branch and gateway commits up to `af88da5` are pushed; both pull requests are open.
- **Not approved:** merging either pull request into `main`, the ship, any other download, and the India type-ahead index (U3: where to build it). Ask once, for merge and ship together.
- Pushing further commits to these two pull request branches belongs to finishing them. The user has not said so for a new agent: take it from your own instructions, or ask.
- Any signed-in account may save its own places.
- Test only the few main things, once. Rerun only what failed, and list the rest as not tested. Say at once when an estimate slips.
- The repository stays public until both plans finish. Before every push: `python3 scripts/dev/repository_guard.py`, a secret scan of the new commits, and
  `python3 scripts/deploy/validate_plan.py` in the main checkout. Never print or commit keys, the deploy target or server addresses.
- No vulnerability scan (on hold), no national build, no use of the Food Delivery server, no wipe of the staging database. Migrations `0001` to `0035` are live: never edit them.

## Steps to the finish

1. Review `git diff 26d186a38 claude/access-and-fonts-76d157` in full, and `26d186a38..claude/ux-phases-5-8-d7c76d`. A session's report is not proof.
2. In the worktree `.claude/worktrees/maps-phases-5-8-ship`, merge both branches with `--no-ff`. Correct the lines in `HANDOVER.md` and the last section of
   `docs/integration/JAVA-CHANGE-REQUIREMENTS.md` that still call the gateway commits local only.
3. Run once: the web unit tests, build and type check, the Go tests of changed packages, `make contracts-check`, `python3 -m unittest tests.deploy.test_ship`,
   `python3 scripts/testing/liquid_glass_plan.py`, `python3 scripts/testing/pipeline_plan.py`, `python3 scripts/dev/repository_guard.py`. The access suites need no rerun unless the
   review changes access, delivery or database code.
4. Run once `node scripts/testing/staging_main_checks.mjs OUT_DIR --preview`; the build command is at the top of that script.
5. Push gateway commit `ec651aa` to pull request 13, then move `deploy/java-integration.json` from `8ad37f8` to its full 40-character hash. Push this branch.
6. Ask the user to approve the merges and the ship. List what was not tested.
7. After the yes, follow `.claude/skills/ship-to-staging/SKILL.md`: merge into `main`, then `python3 scripts/deploy/ship.py` from the main checkout. **The gateway goes live first;** it still
   admits today's page. Then page, services and map bundle go out together: tested, the new page against today's services loses search and directions. If the ship cannot keep that
   order, stop and say so.
8. After the ship, run once `node scripts/testing/staging_main_checks.mjs OUT_DIR`, then `p14_oracle.py --record-answers`, and delete the stand-in loop in `tests/performance/p14-fixture.mjs`.
9. Ask the user to sign in, save Home and remove it. No agent can sign in for them.
10. Record: tick the open lines in the phase 5 to 8 checklists, write `PROGRESS.md` and the lessons, and replace `HANDOVER.md` and this file.
11. Keep the ship's receipt: it is the first of the two ships that CI/CD phase 7 measures (P7.2 and P7.4 stay open until the next ordinary ship).

If something breaks after the ship, tell the user at once and offer a rollback: `python3 scripts/deploy/stack.py deploy --rollback <pin>`; the deploy skill names the pins that can go back.

## Local setup

- `go` is `.tools/go/go1.27.5-darwin-arm64/go/bin/go` in the main checkout and is not on the shell's path. The rest is in `HANDOVER.md`, "Local setup".
- The map bundle is about 70 KB below its 4 MiB limit: another font will not fit. A MapLibre upgrade stops the build until `joinConjuncts` in `scripts/dev/maplibre-assets.mjs` is checked.
- A Mac hides a missing map font by using its own. Take pictures with `scripts/mapassets/samples.mjs`, which fails if the font was not served.
- Do not delete worktrees or untracked files you did not create. The main checkout holds five such files that belong to other work.
