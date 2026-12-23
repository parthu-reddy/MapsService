# Handover, 23 December 2026: phases 5 to 8 are built and checked, not shipped

Read `README.md` and `EXECUTION.md` first, then the checklist of the phase you continue; each ticked line has its record.

## Where the work is

- MapsService: branch `claude/ux-phases-5-8-d7c76d`, local only, on top of `77bb3aac1`. Worktree `.claude/worktrees/ux-phases-5-8-d7c76d`.
- ApiGateway: `a617ad4` (type-ahead) and `af88da5` (saved places) on `codex/maps-production-integration` in
  `~/Documents/MapsDependenciesClones.nosync/ApiGateway`, on top of `8ad37f8`. The text for pull request 13 is the last section of
  `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`. Both are pushed since; see below.
- `python3 scripts/testing/liquid_glass_plan.py --next` lists the packages that are ready.

## State

- Built and committed: everything of phases 5 to 8 that needs no decision, and CI/CD phase 7 (merged here, its three checks passed).
- The main checks ran once and passed; each phase's checklist has its record. P7.4 to P7.8 are built but unticked, because their lines wait for others.
- Not built: the India type-ahead index (P5.7) and the rest of P8.8. The fonts (P8.3, P8.5) are on the branch named below.
- **Out of date, not run:** about 19 files under `tests/e2e` that name old controls or sentences, among them `private-projections*`,
  `directions/routes.spec.ts`, `search/search.spec.ts`, `mapexperience/shell.spec.ts`, `regional/functional.spec.ts`, `workflows/flows.spec.ts`,
  `releasepool/workspace-*` and `maps-live/{lifecycle,hostile-content,boundaries,p05-authorization}`; the tools `scripts/searchui/finalize.py`,
  `scripts/postalexplorer`, `scripts/workflows/record.py`, `scripts/savedselection/record.py`, `scripts/implementation/record_public_composition.py`
  and `scripts/testing/ux_baseline.mjs`; and `interaction-map.json` of phase 1, about 745 rows behind. No hosted check runs any of them.

## The ship is prepared on another branch

`SHIP-HANDOFF.md` on `claude/maps-phases-5-8-ship` is newer than this file on approvals and steps. Two branches must be merged into it: this one, and
`claude/access-and-fonts-76d157` (`6654669b1`: the seven fonts, P8.5, and by its own record both access suites passed). They conflict only in this file.

- **Approved and done, by that hand-off and git:** the Keycloak and font downloads; the push of gateway commits `a617ad4` and `af88da5`.
  `ec651aa` (fonts) is committed on the gateway branch and not pushed.
- **Not approved:** merging into `main`, the ship, and U3 (where to build the India type-ahead index). Ask for merge and ship once, together.
- The browser checks here ran without the fonts branch, which also repairs the MapLibre worker. After the merge, run `staging_main_checks.mjs OUT_DIR --preview` once more.

## CI/CD phase 7 goes out in the same ship

Asked by the CI/CD and UI/UX session on 23 December 2026, which relays the user's wish for one ship. It approves no push and no ship.

- Merged here with `--no-ff`; `test_ship`, `pipeline_plan.py` and `repository_guard.py` passed.
- Leave P7.2 and P7.4 of FasterPipeline open. The shared ship is the first of the two they measure: keep its receipt.

## At the ship

- Page, services and map bundle go out together: page and server each refuse the other's old shape (route answers, startup document).
- `deploy/java-integration.json` pins `8ad37f8`; move it to the pushed gateway commit.
- Migration 0036 goes live with this ship. 0001 to 0035 are deployed and must not be edited.
- **Tested:** the new page against today's live server loses search and directions, so a half-finished ship shows exactly that.
- Afterwards run `scripts/testing/staging_main_checks.mjs OUT_DIR` (it knows the new page; its old version did not) and `p14_oracle.py --record-answers`, then delete the stand-in loop in
  `tests/performance/p14-fixture.mjs`.
- `stack.py configure`, the index mount and its memory limit do not know the type-ahead index yet (P5.7).

## Local setup

- `go` is `.tools/go/go1.27.5-darwin-arm64/go/bin/go`; set `GOTOOLCHAIN=local GOFLAGS=-mod=readonly`, and `GOCACHE` and `GOPATH` under `.tools`.
- `setup-worktree.sh` in the sessions' shared notes folder (`~/Library/Application Support/Claude/side-session-notes/local_8fa35cfc-a873-4ad1-ab30-1eaa162ccd77/`)
  clones dependencies and tools into a new worktree.
- The measured Bengaluru type-ahead index is in the main checkout, `.tools/suggest/bengaluru-20261223/index/`. Do not rebuild it.
- Run Docker suites one at a time.
- Leave `.claude/worktrees/liquid-glass-phase2-6b177c` and `.claude/worktrees/epic-wilson-404829` in place: they hold evidence that git ignores.

## Rules in force

- Test only the few main things, once, at the end (user, 23 December). A push, a ship and any download each need a new yes.
- The repository is public until both plans finish. Before a push: `repository_guard.py`, a secret scan of the new commits, and `validate_plan.py` in the main checkout.
- Ask the FasterPipeline sessions before a push, a ship or a heavy run on this Mac.
