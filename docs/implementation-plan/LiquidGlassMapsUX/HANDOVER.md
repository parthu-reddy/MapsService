# Handover, 23 December 2026: phases 5 to 8 are live, with a few items open

Read `README.md` and `EXECUTION.md` first, then the checklist of the phase you continue; each ticked line has its record.

## State

- **Live on `https://maps.labouffe.in`:** MapsService pull request 41 (`ba347ff28`) and ApiGateway pull request 13 (`ec651aa`), shipped in that order: the gateway
  alone (`98cabc14b`, 409 s), then page, services and map bundle (467 s). Migration 0036 is applied: never edit 0001 to 0036.
- **Live check, once, 20 of 20:** `evidence/ux-live-checks-20261223` in the main checkout. Desktop light and dark, emulated iPhone, sign-in form.
- `python3 scripts/testing/liquid_glass_plan.py --next` lists the packages that are ready.

## Open

1. **A change to sign-in on labouffe.in waits for the user's yes.** The details are not written here, because this repository is public: ask the user.
2. **U3, for the user:** where to build the India type-ahead index (P5.7). P5.12 and the finished P7.5 to P7.9 can be ticked only after it. Until then type-ahead is off and Enter searches. `stack.py configure`, the index
   mount and its memory limit do not know the index yet. The measured Bengaluru index is `.tools/suggest/bengaluru-20261223/index/` in the main checkout.
3. **The rest of P8.8:** some button names are not in `copy.ts`, and requests do not wait while offline. Then P8.9, P8.10 and phase 9.
4. **About 19 old browser test files** name removed controls, among them `private-projections*`, `directions/routes.spec.ts`, `search/search.spec.ts`,
   `mapexperience/shell.spec.ts`, `regional/functional.spec.ts`, `workflows/flows.spec.ts`, `releasepool/workspace-*` and
   `maps-live/{lifecycle,hostile-content,boundaries,p05-authorization}`; also the tools `scripts/searchui/finalize.py`, `scripts/postalexplorer`,
   `scripts/workflows/record.py`, `scripts/savedselection/record.py`, `scripts/implementation/record_public_composition.py`,
   `scripts/testing/ux_baseline.mjs`, and `interaction-map.json` of phase 1. No hosted check runs any of them.
5. **Failing since phase 4, cause not found:** `compatibility/client.spec.ts:128`, `workflows/flows.spec.ts:23` (a slow memory leak is possible), `areapublication`.
6. **Directions to Cubbon Park and Vidhana Soudha fail:** their first search result is more than 50 m from a road.
7. Saved routes and analyses stay hidden on the live site: the national directions service issues no `save_selection` ticket (`internal/nationalrelease`).
8. **One nearby-places search timed out** (504 `UPSTREAM_TIMEOUT`) about 90 s after the deploy, cause not found. The same request then passed 3 of 3, and 24 of 24
   others in three cities, slowest 2.4 s.

The user signed in on the live site, saved Home and removed it on 23 December 2026, and it worked. Not tested: Studio with a real account, choosing between several routes, real phones, Firefox and desktop Safari.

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
- The repository is public until both plans finish. Before a push: `repository_guard.py`, a secret scan of the new commits, and `validate_plan.py` in the main checkout.
