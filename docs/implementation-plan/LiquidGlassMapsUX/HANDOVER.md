# Handover, 23 December 2026: every package is done and live

Read `README.md` and `EXECUTION.md` first, then the checklist of the phase you continue; each ticked line has its record.

## State

- **Live on `https://maps.labouffe.in`:** `298dc7a98` with ApiGateway `bae227a`. Migration 0036 is applied: never edit 0001 to 0036.
- **Live checks, once:** 29 of 29. Speed, pictures and everything not tested: [phase 9 record](Phase9_VerifyAndShip/checklist.md#record-23-december-2026).
- **Acceptance passes: 407 of 507.** 84 passes used the old page and are marked `out_of_date`. Run them again only if the user asks.

## Open

1. Two sign-in follow-ups wait for the user; the details are in this project's private Claude memory.
4. **About 19 old browser test files** name removed controls, among them `private-projections*`, `directions/routes.spec.ts`, `search/search.spec.ts`,
   `mapexperience/shell.spec.ts`, `regional/functional.spec.ts`, `workflows/flows.spec.ts`, `releasepool/workspace-*` and
   `maps-live/{lifecycle,hostile-content,boundaries,p05-authorization}`; also the tools `scripts/searchui/finalize.py`, `scripts/postalexplorer`,
   `scripts/workflows/record.py`, `scripts/savedselection/record.py`, `scripts/implementation/record_public_composition.py`, the seven timed
   interactions of `scripts/testing/ux_baseline.mjs` (`--loads-only` leaves them out), and `interaction-map.json` of phase 1. No hosted check runs any of them.
5. **Failing since phase 4, cause not found:** `compatibility/client.spec.ts:128`, `workflows/flows.spec.ts:23` (a slow memory leak is possible), `areapublication`.
6. **Directions to large places: live since 23 December 2026** (`b8540cc9f`, pins `d6a79968d`; 20 of 20 live checks passed). When no route starts within 50 m of a stop, the release service asks the engine for roads near it and takes the
   nearest one that is open and joined to others, up to 2 km away (`internal/routinggraph/open_road.go`). The page says how far from the stop that is and draws a dotted line.
7. Saved routes and analyses stay hidden on the live site: the national directions service issues no `save_selection` ticket (`internal/nationalrelease`).
8. **One nearby-places search timed out** (504 `UPSTREAM_TIMEOUT`) about 90 s after an earlier deploy, cause not found. 27 later ones passed, slowest 2.4 s. On 23 December a settlement search timed out the same way after the ship of P5.7; the next run was clean.
9. **First tile on the phone:** 3.4 s on a first visit against a limit of 3.0 s, in one measurement. Measure again before changing anything.

The user signed in on the live site, saved Home and removed it on 23 December 2026, and it worked.

## Going back

`python3 scripts/deploy/stack.py deploy --rollback <pin>` changes one image. The page and map bundle go back only by shipping a commit that restores
them; the old bundle is kept in `.tools/deploy/oracle-staging/national` in the main checkout, the live one in `national-20261223-ten-fonts`.

## Local setup

- `go` is `.tools/go/go1.27.5-darwin-arm64/go/bin/go`; set `GOTOOLCHAIN=local GOFLAGS=-mod=readonly`, and `GOCACHE` and `GOPATH` under `.tools`.
- The map bundle is about 70 KB below its 4 MiB limit. After a change to it, run `national_basemap.py prepare --out NEW_DIR --pin` (CP-142).
- Keep `.tools/mapassets/glyphs/20261223T115630Z`, and the worktrees `ux-phases-5-8-d7c76d`, `access-and-fonts-76d157`, `liquid-glass-phase2-6b177c` and
  `epic-wilson-404829`: they hold evidence or files that git ignores. Run Docker suites one at a time.

## Rules in force

- Test only the few main things, once (user, 23 December). A ship and any download each need a new yes.
- Before a push: `repository_guard.py`, a secret scan of the new commits, and `validate_plan.py` in the main checkout.

## Session record: pull request 41

Written 24 December 2026 by the session that shipped pull request 41 (branch `claude/maps-phases-5-8-ship`). It covers that session's work only.

**Done and verified**

- MapsService pull request 41 and ApiGateway pull request 13 are merged and shipped. The branch's last commit, `6929bf866`, is in `main`, and its worktree has no uncommitted files.
- `scripts/performance/p14_oracle.py` refuses to record an answer that is not a 200, because a single 504 had been recorded as a real answer.

**Left**

| Item | Why it is open | Next step |
| --- | --- | --- |
| Two sign-in follow-ups | They wait for the user | The details are in this project's private Claude memory |
| Two deploy rows in the food delivery `Deployment/DEPLOY_LOG.md` | Uncommitted, in a checkout that holds other people's edits | Commit only that file, by name, when the user asks; it may also hold rows from others |

**Suspected, not verified:** the nearby-places timeouts (item 8) followed deploys, so a cold start is possible. Nobody has measured it.

**Needs the user's yes:** any use of the food delivery server, any deploy or ship, and making any repository public.

**Uncommitted here:** only this file is from this session. The other uncommitted files in the main checkout belong to other work.
