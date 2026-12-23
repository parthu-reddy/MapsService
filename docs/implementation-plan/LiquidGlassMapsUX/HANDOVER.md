# Handover, 23 December 2026: phases 5 to 8 are being built

Read `README.md` and `EXECUTION.md` first, then the checklist of the phase you continue; each ticked line has its record.

## Where the work is

- MapsService: branch `claude/ux-phases-5-8-d7c76d`, local only, on top of `77bb3aac1`. Worktree `.claude/worktrees/ux-phases-5-8-d7c76d`.
- ApiGateway: `a617ad4` (type-ahead) and `af88da5` (saved places) on `codex/maps-production-integration` in
  `~/Documents/MapsDependenciesClones.nosync/ApiGateway`, local only, on top of `8ad37f8`. The text for pull request 13 is the last section of
  `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`.
- `python3 scripts/testing/liquid_glass_plan.py --next` lists the packages that are ready.

## What waits for the user

Ask these together, once, when nothing else can go on. None is approved.

1. Push and ship phases 5 to 8. The gateway goes first: it only widens what is allowed.
2. Push the gateway branch (pull request 13).
3. U3: where to build the India type-ahead index. Until then the site ships with type-ahead off, and Enter still searches.
4. Download the pinned Keycloak image, for `make permissions-test` and `make delivery-test`. Both must pass before saved places go live (P7.4).
5. Download seven Noto font files (Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi, Odia) from the `notofonts/noto-fonts` commit already pinned in
   `experiments/P02/cartographic/fonts/font-lock.json`. P8.3 and the pictures of P8.5 wait for them. They are not on this Mac.

## CI/CD phase 7 goes out in the same ship

Asked by the CI/CD and UI/UX session on 23 December 2026, which relays the user's wish for one ship. It approves no push and no ship.

- After the last UI package is committed and before the main checks: `git merge --no-ff refs/heads/claude/pipeline-phase-7-02e2dd` (`cdfaeb82f`, `ae8019b0d`).
- Then run once: `python3 -m unittest tests.deploy.test_ship`, `python3 scripts/testing/pipeline_plan.py`, `python3 scripts/dev/repository_guard.py`.
- Leave P7.2 and P7.4 of FasterPipeline open. The shared ship is the first of the two they measure: keep its receipt.

## At the ship

- Page, services and map bundle go out together: page and server each refuse the other's old shape (route answers, startup document).
- `deploy/java-integration.json` pins `8ad37f8`; move it to the pushed gateway commit.
- Migration 0036 goes live with this ship. 0001 to 0035 are deployed and must not be edited.
- Afterwards run `scripts/testing/staging_main_checks.mjs OUT_DIR` and `p14_oracle.py --record-answers`, then delete the stand-in loop in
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
