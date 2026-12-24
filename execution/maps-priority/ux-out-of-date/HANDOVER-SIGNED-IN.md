# Handover: signed-in and release checks

Written 24 December 2026, 06:55 IST. Covers 32 acceptance checks that were out of date after the page redesign.
**11 pass at original scope, 21 are left.** Details per check, with report hashes: [signed-in-results.json](signed-in-results.json).
`CURRENT-LEDGER.json` and older receipts were not edited; the parent session records the results.

## State

| Item | Value |
|---|---|
| Branch | `claude/signed-in-checks-e662c9`, local only, nothing pushed |
| Last work commit | `4fd63aea9` (this file is committed on top of it) |
| Uncommitted | Nothing of value. `experiments/P02/node_modules` is an untracked link: never commit it |
| Running | Nothing. All test runs ended, and the browser lock is not held by this session |
| Test stack | `maps-review-signedin`: 19 containers stopped, none removed; volumes, images and evidence kept |
| Local images made here | `maps-review-stand-in-gateway:local`, `maps-review-stand-in-caddy:local` |

Evidence folders are only in this worktree. Do not remove the worktree before they are copied or recorded.

## Passed (11)

`browser/` means `evidence/integration/java-identity/browser/`.

| Check | Browsers | Evidence |
|---|---|---|
| P06-T018 | five | `browser/` `20261224T000759.989917Z` (Chromium), `20261224T000905.788165Z` (Firefox), `20261224T001020.357993Z` (WebKit), `20261224T001120.909464Z` (Android), `20261224T001228.711873Z` (iOS) |
| P06-T020 | five | `evidence/P12/review-stack/20261224T000757.967569Z-journeys` |
| P06-T030 | five | `evidence/P13/pool-browser/20261223T235857.360732Z` |
| P10-T025 | Chromium | `browser/20261224T001400.863795Z` |
| P11-T011 | Chromium | `browser/20261223T230251.033590Z` |
| P11-T025 | Chromium | `evidence/P13/release-composition-runs/20261224T000150.515650Z` |
| P13-T013 | five | `evidence/P13/pool-browser/20261223T230133.917096Z` (root), `20261224T000031.446574Z` (`/maps-service/`) |
| P13-T015 | Chromium | `evidence/P13/release-composition-runs/20261224T000150.515650Z` |
| XC-T001 | Chromium | `browser/20261223T230251.033590Z` |
| XC-T014 | five | same two folders as P13-T013 |
| XC-T022 | Chromium | `browser/20261224T001338.145432Z` |

Limits of these passes:

- P13-T013 and XC-T014: the root half ran before `internal/releasepool/browser_fixture_test.go` and `pool.go` changed. A rerun was cancelled when the Mac ran out of memory (`20261224T004928.196788Z`), so it is still to do (command A).
- `inputs_changed_since` in the results file lists, per pass, every input that changed after its run.
- The gateway, front door and search images of the signed-in stack are stand-ins, and the composition runs use the current pinned Martin image. These runs prove application behaviour, not the published images' system packages.
- XC-T022 later failed four times: once because an older request was still in the front door's log, three times under overload.

## How to resume

Start the stopped stack. This exact command has not been tried yet:

```bash
docker ps -aq --filter label=com.docker.compose.project=maps-review-signedin --filter status=exited | xargs docker inspect --format '{{.Name}}' | grep -v secrets-init | cut -c2- | xargs docker start
```

Wait until the containers with a health check are healthy. The stack already has the second edge, the fixture publisher and the fetch canary.
If it does not come up: `python3 scripts/e2e/review_stack.py up`, then `replicas`, `publisher` and `canary`, each with `MAPS_LIVE_COMPOSE_PROJECT=maps-review-signedin`.

Settings for every command below, run from this worktree in bash or zsh:

```bash
export MAPS_E2E_ANGLE=metal MAPS_LIVE_COMPOSE_PROJECT=maps-review-signedin MAPS_E2E_MAX_FAILURES=0 PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 PLAYWRIGHT_SKIP_BROWSER_GC=1 LOCK="$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.tools/browser-run.lock"
```

Right after the stack or IdentityService starts, its first signed-in calls are slow and can be refused. Run the warm-up first, from this worktree:
`python3 "<shared notes folder>/signed-in-warm.py"`. It signs a fixture person in until three answers are quick, and clears the fixture publisher's old sessions, which otherwise refuse the next sign-in with 409.

Do not edit test files, `internal/` or `apps/web/src` during a run: the runners reject it as input drift.

## Left (21): next command for each

Failures after about 05:50 IST count as caused by the machine until a rerun shows otherwise. First failures are kept.

| Check | Why it is left | Next |
|---|---|---|
| P05-T004 | Needs P05-T011 in the same pass, which passed in `browser/20261224T003951.953325Z`. Then route planning timed out under overload | B |
| P05-T024, P05-T029, P08-T032, P08-T033, P08-T036 | The group's shared setup never finished: 503, then 504 under overload. The steps of these checks have not run on the new page | C |
| P06-T027, P06-T028, P06-T029 (one journey), P06-T013 (this journey plus P06-T018) | Passed in Chromium and Firefox. Missing WebKit, Android, iOS | D |
| P11-T007 | Passed in Chromium, Firefox, Android. Missing WebKit, iOS | E |
| P12-T002 | Passed in every browser but iOS. Chromium also failed twice on elevation | F |
| P12-T003 | Passed in every browser but iOS | G |
| P12-T004 | Passed in Chromium and Firefox. Missing WebKit, Android, iOS | H |
| P12-T029 | Needs all twelve journeys in five browsers. Also missing, besides D to H: see I | I |
| P15-T018, P15-T019 | Three attempts, no complete run (see Causes) | J |
| P12-T025, P14-T014, P14-T016, P15-T006 | They review fresh reports from other suites, plus a full local CI report. Those did not exist for today's code | K |

```bash
# A  P13-T013, XC-T014 (root half)
/usr/bin/lockf -k "$LOCK" python3 scripts/releasepool/browser.py
# B
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/maps_session.py --live-stack --origin https://localhost:8447 --project chromium-desktop --grep "original P05-T0(11|04) " --budget-seconds 600
# C
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/maps_session.py --live-stack --origin https://localhost:8447 --project chromium-desktop --grep "original (P05-T024|P08-T0(32|33)|P05-T029)" --budget-seconds 900
# D
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile webkit-desktop --profile chromium-android-emulated --profile webkit-ios-emulated --journey P06-T027
# E
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile webkit-desktop --profile webkit-ios-emulated --journey P11-T007
# F
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile webkit-ios-emulated --profile chromium-desktop --journey P12-T002
# G
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile webkit-ios-emulated --journey P12-T003
# H
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile webkit-desktop --profile chromium-android-emulated --profile webkit-ios-emulated --journey P12-T004
# I  the rest of P12-T029
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile chromium-android-emulated --profile webkit-ios-emulated --journey lifecycle-area --journey lifecycle-route --journey P07-T034 --journey P15-T004 --journey sign-in --journey P15-T016
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile firefox-desktop --journey P15-T016
/usr/bin/lockf -k "$LOCK" python3 scripts/e2e/review_stack.py run --profile chromium-desktop --journey lifecycle-area
# J  P15-T018, P15-T019 (does not need the signed-in stack)
/usr/bin/lockf -k "$LOCK" python3 scripts/releasecomposition/probe.py --startup --outages --object-rollback --search-recovery --project chromium-desktop --directions-run 20261223T083635.005181Z --stand-in martin=ghcr.io/maplibre/martin@sha256:9659eacbf8b5f5c0dcba6f011dd79d05d3e0cb6d32134202f43af5d8cb25b86d
```

K: take each original command from `evidence/<phase>/scenarios/<check>/manifest.json` in the main checkout and replace every report path with a fresh one.
The scripts are `scripts/testing/review_browser_failover.py` (P12-T025, P14-T014), `review_cache_session.py` (P14-T016) and `review_search_and_compression.py` (P15-T006).
The exact lines cannot be written until those reports exist.

After new runs, update `signed-in-results.json`. The script that generated it was temporary and is not in the repository.

## Causes and decisions

**Verified, in code, logs or a run**

- Any single failed elevation tile, or one failed 5-second availability check, turns elevation off (`apps/web/src/map/TerrainControl.tsx`). A tile request has 2 seconds (`internal/terrain/http.go`). In this stack the edge has half a CPU and was throttled in 280 periods.
- One Android run of P06-T027 (`browser/20261224T001817.878239Z`): the edge log shows a sign-in check that took 577 ms and failed as `dependency_unavailable`, 1.2 seconds before the private-area step whose control then never appeared.
- The recorded capability answer and the recorded routes of the release fixture came from different road graphs, and the page rejects that. The fixture now takes both from the served routes.
- P12-T004 on Android compared 77.59599999999773 with 77.596 as text.
- P15-T018/T019 attempts: `20261223T235522.642649Z` ran out of the harness's 150 seconds after its native steps had passed so far (starts took about 30 s, against 6 to 13 s originally). The harness limit is now 480 s and the fixture lifetime 12 minutes. `20261224T000545.174568Z`: the search adapter refused at start. `20261224T004602.473046Z`: the profile certificate failed, with `GRAPH_UNAVAILABLE` among its causes, during the overload.

**Suspected, not proven**

- Elevation switching off in Chromium at 05:33 to 05:36 (P12-T002, lifecycle-area) came from the CPU limit. In the second failure one tile took 2.09 s; in the first, nothing in the log shows what started it.
- The slow sign-in check made the page hide private areas as designed. The timing fits, but no page snapshot confirms it.
- WebKit, before the overload: P11-T007 listed no permitted areas, and P12-T004 waited for a road catalogue that stayed disabled. Cause unknown; the logs had rotated. A slow sign-in check is only a guess.
- P06-T027 on iOS counted 26 window listeners against 27 at the start. Perhaps the first count caught a short-lived listener.
- The third P15 attempt failed because of the overload. If it fails the same way on a calm Mac, check the profile certificate against the substituted graph.

**Decisions**

- The P12-T004 comparison now allows a billionth of a degree (about 0.1 mm). The original procedure asks for approved view state, not identical digits. **Not run yet.**
- P15-T018/T019 run without the original `--recovery-only`, which needs the exact old compiled product. The full run includes the retention drill.
- The edge's CPU limit was left alone, because it is the deployed setting.
- Outside these 32 checks: the first test of `browser.py --workspace` fails a count (16 service requests, more than 20 expected). Not investigated.

## Needs the user's yes

- Pushing, merging or shipping this branch.
- Any product change to how elevation recovers after one failure, or to the edge's CPU limit.
- Removing the stopped stack or the two stand-in images. `review_stack.py down` is the stack's removal command; do not use it while checks are left.
- Pulling the original images, if the stand-ins are not acceptable as evidence.
