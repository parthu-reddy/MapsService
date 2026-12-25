# Handover: signed-in and release checks

Written 24 December 2026. Covers 32 acceptance checks that were out of date after the page redesign.
**28 pass at original scope. 4 are blocked. None failed, none left to run here.**
Evidence, report hashes, commands and browsers per check: [signed-in-results.json](signed-in-results.json), rewritten by
`python3 execution/maps-priority/ux-out-of-date/signed_in_results.py`. A later failure of the same test in the same browser takes an earlier pass away.
`CURRENT-LEDGER.json` and older receipts were not edited; the parent session records the results.

**Update, 25 December 2026:** the four blocked checks (P12-T025, P14-T014, P14-T016, P15-T006) are recorded from the merged page, see
[HANDOVER.md](HANDOVER.md). Nothing here is left to run. The sections below are kept as written on 24 December.

## State after the ship of 25 December, 12:49 IST (`bc33b143a`)

The search wait and the boot order (`e042849de`) are live; the shipping session read the new unit file on the server. Nothing of these checks waits for a ship.
The new order was seen at the approved reboot of 25 December, 13:31 IST (CP-163). The search wait was seen in the deploy of 25 December, 14:43 IST, but only for the 6 s that search needed with its files in memory.
Where the sections below say "local only", "needs the user's yes" to push or ship, or "blocked", they describe 24 December.

### Why the map took 10 to 39 s in the journeys after that ship

**Not measured again: the Mac's load average was 93 to 108.** From the records:

| "Ready" in `staging_main_checks.mjs` | Five Chromium visits | iPhone profile | Firefox |
|---|---|---|---|
| 24 December, 08:33 UTC | 11.2 to 12.4 s | 5.1 s | 7.4 s |
| 24 December, 19:03 UTC | 13.4 to 18.4 s | 6.4 s | 6.4 s |
| 24 December, 20:10 UTC | 11.8 to 13.8 s | 6.2 s | 6.0 s |
| 25 December, 07:20 UTC, Mac overloaded | 15.6 to 39.0 s | 9.8 s, again 8.7 s | 12.9 s |

- These are not a visitor's times. The script makes Chromium draw on the processor (SwiftShader), and each figure holds a fixed two-second pause.
- `ux_baseline.mjs` measures the visitor's wait. On 23 December, 14:13 UTC, with the graphics chip, three visits each: desktop first visit 4.1 to 7.2 s,
  repeat 1.3 to 1.6 s; iPhone profile first visit 4.3 to 6.5 s, repeat 1.1 to 1.3 s (`evidence/ux-speed-20261223/loads.json`, main checkout).
- `apps/web/src` has not changed since 24 December, 10:20 IST, so this ship brought no change to the page's code. The rise today fits the overloaded Mac. That is likely,
  not proved: the load of the earlier runs was not written down, and no quiet run of `bc33b143a` exists.

To settle it, with the load average under 10 and nothing else running (one browser at a time, no sign-in, at most ten minutes):

```bash
PLAYWRIGHT_BROWSERS_PATH=.tools/playwright-browsers node scripts/testing/ux_baseline.mjs --origin https://maps.labouffe.in --out evidence/ux-speed-20261225 --samples 3 --loads-only --max-seconds 600
```

Compare `map_ready_ms` in `loads.json` with the figures of 23 December. Differences up to 25% are noise. Its dry run passed; the run itself has not been done.

## The combined ship of 25 December

Deploy `20261224T200833Z` (01:38 IST), code `220030833`, pins `9f42b7ce0`.

- **Passed:** 103 deploy checks, 32 of 32 live checks, and ten minutes with no restart, unhealthy service or out-of-memory kill.
- **Bengaluru to New Delhi:** still refused, after 6 searches in 6.1 s (12 before). Delhi to Bengaluru: 200 in 3.2 s, 2,172,322 m.
- **Away:** API, directions and search for about 30 s, sampled every 2 s, and one more failed sample 6 s later, page included.
- **Still untested on the server:** the wait for search (search was not restarted) and the new boot order (page and sign-in before search, CP-163).
  The next deploy that restarts search tests the first; the reboot of 25 December, 13:31 IST, showed the second.

## The combined ship of 24 December, checked on 25 December

Deploy `20261224T163344Z`, images `eb2bf02a8`.

- **Live checks:** 32 of 32 passed, once each, 00:33 to 00:36 IST. Three searches for cafés near a point: 10 each.
- **Map away: at most 21 s.** The page's address gave 502 at 22:03:01 IST and the API 521 at 22:03:08; samples about 6.5 s apart were good at 22:02:53 and 22:03:14.
  The new gateway started at 22:02:57 and listened at 22:03:05; the proxy was replaced at 22:03:09 to 22:03:10.
- **Directions away: up to about 60 s,** worked out from the log and not sampled: the serving file was replaced at 22:02:12, the route service was ready at 22:02:48,
  and the gateway and proxy followed.
- **Sending the serving file worked as designed.** It took 38 s, of which 37 s checked the files already there, before anything was replaced.
  The one changed file was sent, verified and followed by the restart 12 s later.
- **The wait for search was not tested.** Search was not restarted (running since 24 December, 14:50 IST), so the wait found it finished at once.
  The comparison with the two minutes of the ship before is therefore not like for like: that one restarted search. The next ship that restarts it is the real test.
- **Bengaluru to New Delhi, refused after 12 s:** a slowdown from `b8540cc9f`, halved in `da756f585`, live since the ship of 25 December (CP-146).
  The refusal itself remains: that point lies among closed roads, and the second "New Delhi" that search offers is the same point.

## State

| Item | Value |
|---|---|
| Branch | `claude/signed-in-checks-e662c9`, local only, nothing pushed |
| Uncommitted | Nothing of value. `experiments/P02/node_modules` is an untracked link: never commit it |
| Running | Nothing. No container and no test browser of this session |
| Test stack | `maps-review-signedin`: 19 containers stopped, none removed; volumes, images and evidence kept |

Evidence folders are only in this worktree. Do not remove the worktree before they are copied or recorded.

## Passed since the last handover (17)

| Check | Newest runs |
|---|---|
| P05-T004 | `browser/20261224T025240.385566Z` |
| P05-T024, P08-T032, P08-T033 | `browser/20261224T025302.022655Z` |
| P05-T029, P08-T036 | `browser/20261224T024422.130226Z` (real five-minute expiry) |
| P06-T013, P06-T027, P06-T028, P06-T029 | WebKit, Android and iOS added |
| P11-T007, P12-T002, P12-T003, P12-T004, P12-T029 | Missing browsers added; P12-T002 has a clean Chromium run, `browser/20261224T023122.276646Z` |
| P15-T018, P15-T019 | `evidence/P13/release-composition-runs/20261224T025821.776606Z` |

Also rerun: XC-T022, clean twice in a row (`browser/20261224T023231.150833Z`, `20261224T023246.744732Z`), and the root half of P13-T013 and XC-T014
(`evidence/P13/pool-browser/20261224T020039.502156Z`). `browser/` means `evidence/integration/java-identity/browser/`.

## Blocked (4): P12-T025, P14-T014, P14-T016, P15-T006

These review fresh reports from other suites. None exist for this tree. The missing reports are listed per check in the results file.

- The suites that make them were repaired only on `claude/rerun-84-checks`. A report is tied to the tree it ran on, so bring the branches together first.
- The reviewer scripts insist on exactly 14 CI commands, but `scripts/dev/ci.py` now has 20 stages. `review_browser_failover.py` also insists on
  55 database tables; the signed-in stack has 75. The scripts need correcting to the current numbers before any report can pass.

## Defects found and fixed

- **PIN lookup stopped working while search was down.** The page asked only the search service. It now asks the postal service when search cannot
  answer a PIN (`apps/web/src/search/text-search.ts`). Unit test seen failing first; then P15-T018 passed.
- **A PIN outage showed the raw code `RELEASE_UNAVAILABLE`.** Fixed with the `postal.ts` and test already on `claude/rerun-84-checks`, byte for byte.

## Test corrections

- P05-T011 and P05-T004 withdraw the road notes they publish. Left public, they broke the lifecycle journey on Android and iOS.
- XC-T022 counts from its own marked request instead of the last 25 log lines.
- P05-T029 reads the expiry notice on the Account level, where the page now shows it. P08-T032 opens Layers for the private list, and an overlay
  answer the page dropped no longer ends the wait.
- P08-T032 and P08-T033 need the coverage with a hole and an island: `review_stack.py area-coverage`, and `area-coverage --plain` afterwards.
- P15-T018 accepts `GRAPH_UNAVAILABLE` for the page's own directions request, and only while routing is stopped.

## Limits of these passes

- Only P15-T018 and P15-T019 ran with both page fixes in place. The other 26 ran before them. The fixes act only when a search or postal request
  fails, but those runs did not execute the changed files. `inputs_changed_since` lists every later change per check.
- The gateway, front door and search images of the signed-in stack are stand-ins, and the composition runs use the current pinned Martin image.
  These runs prove application behaviour, not the published images' system packages.
- P15-T018 and P15-T019 ran without the original `--recovery-only`, which needs the exact old compiled product. The full run includes that drill.
- P12-T004 compares positions to a billionth of a degree instead of as text.

## Follow-ups outside these checks

- `tests/map/ux-baseline.test.mjs` "browser projects do not drift" fails since `f549916ce` (the `MAPS_E2E_ANGLE` setting), also on `claude/rerun-84-checks`.
- The first test of `browser.py --workspace` fails a count (16 service requests, more than 20 expected). Not investigated.
- One failed elevation tile turns elevation off (`apps/web/src/map/TerrainControl.tsx`). It did not recur on a calm Mac.

## Running it again

Leave ten minutes between groups that sign in the fixture publisher: the product allows ten codes per number in ten minutes.
Start the stopped stack, then run the warm-up in the shared notes folder (`signed-in-warm.py`), and one browser at a time:

```bash
docker ps -aq --filter label=com.docker.compose.project=maps-review-signedin --filter status=exited | xargs docker inspect --format '{{.Name}}' | grep -v secrets-init | cut -c2- | xargs docker start
```

## Needs the user's yes

- Pushing, merging or shipping this branch.
- Removing the stopped stack or its two stand-in images.
