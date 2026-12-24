# Handover: checks that went out of date with the rebuilt page

State on 24 December 2026, 09:51 IST. The counts live in
[CURRENT-LEDGER.json](../pr-5-followup/CURRENT-LEDGER.json); update this file when a row below changes.

**485 of 507 passed, 22 open** (407 passed when the night began). Nothing of this is pushed or shipped.

## How to carry on

1. Work in the worktree `.claude/worktrees/ux-phase-8-9-finish`, branch `claude/rerun-84-checks`. The evidence is there and Git
   ignores most of it; only the receipts (`evidence/*/*/rebuilt-page/`) are committed.
2. Read CP-150 to CP-156 in [COMMON-PITFALLS.md](../../../docs/development/COMMON-PITFALLS.md). One suite at a time while another
   session's stack is up. Change nothing a suite hashes while it runs (`apps/web/src`, `tests/e2e`, its own script).
3. Run suites: `execution/maps-priority/ux-out-of-date/run_suites.sh map-scale publication` (names are in the file).
4. Record: `python3 execution/maps-priority/ux-out-of-date/rerun.py SUITE=RUN --write`. For one failed test that passed when
   run alone add `--retry "SUITE=RUN:why the first run failed"`, which keeps the first failure in the receipt. Then
   `git add -f` the new `rebuilt-page` folders and commit named files.
5. Record runs of the signed-in branch: `python3 execution/maps-priority/ux-out-of-date/record_signed_in.py --from
   ../signed-in-checks-e662c9 [--only ID ...] [--write]`. It reads each run's own report, not that branch's results file, and
   refuses a check whose newest result failed, even if an earlier run passed. Compare the test's changes with the original procedure before `--write`.
6. A runner that exits 1 with only `unrelated resources missing` is fine: other sessions' containers changed.
   `inputs changed during run` is not, and the tool refuses it.

## Open: this branch

| Check | What is left |
|---|---|
| P11-T017 | The live check is written, never run. Command and warnings below. Only after the soak is collected |

**P11-T017**, read-only (GET), one place as the same source object on the tile, in its detail and in category search
(`tests/e2e/staging/place.spec.ts`):

```bash
python3 scripts/e2e/staging.py --grep "one source object" --project chromium-desktop --project firefox-desktop --project webkit-desktop --project chromium-android-emulated --project webkit-ios-emulated
```

- Checked without a browser only: the test is listed for five browsers and its types compile. Its first run may need selector fixes.
- It also joins the ordinary staging run after a ship, in the two default browsers.
- On the live site a place picked **from the map** has no source-detail button, because the page also has the national search
  release (`PlaceCard.tsx`). The test reads the detail from the search result's card. Name this in the receipt.

**P06-T026 is recorded.** No new run was needed:

| Step | Proof |
|---|---|
| Only public state restored; unknown, malformed and hostile parameters rejected | The nine "public view link" tests of `mapexperience/workspace.spec.ts`, five browsers, receipt of P06-T019. The tests are unchanged since; `camera.ts`, `useCamera.ts`, `postal.ts` and `Shell.tsx` changed later |
| Parser variants (role, area, token, duplicates, not-a-number) | `node --test tests/map/model.test.mjs tests/map/workflows.test.mjs`: 14 of 14 pass (24 December) |
| Link with a private area selected, opened by another person and by nobody signed in | `original P12-T004` of `maps-live/workflows.spec.ts`, part `private_area_selected`, five browsers |

## Open: other branches

- **`claude/signed-in-checks-e662c9`**, reviewed at `63268d921` against the reports and the original procedures. It reports 28; 27 are recorded.
  - New (9): P05-T024, P05-T029, P08-T032, P08-T033, P08-T036, P12-T002, P15-T018, P15-T019, XC-T022.
  - XC-T022: its count read the last 25 log lines and so an earlier run's request. It now counts from its own request and passed twice in a
    row. One of its earlier failures (private area card absent) has no known cause.
  - P12-T002: the failures were elevation that switched itself off after a failed tile. The newest run passes in all five browsers.
  - P15-T018 and P15-T019 ran with that branch's page fixes. The archive rollback is read from the native log, which is in the receipt.
  - **Refused: P12-T029.** Its twelve journeys pass in five browsers, but the original also ran the workflow and compatibility suites in five
    browsers. Compatibility passes here (`20261224T011946.547918Z`, 16 tests each). The workflow suite now runs, but one test
    fails on a page defect (see "The page keeps old maps" below).
  - Blocked: P12-T025, P14-T014, P14-T016, P15-T006. See "Shortest path" below.
  - Limits of every receipt: that branch's page lacks this branch's later changes in `camera.ts`, `useCamera.ts` and `Shell.tsx` (the runs
    before `2afd51139` also `postal.ts`); some service images are stand-ins; the data is synthetic.
- **`claude/recovery-drills-466f27`**, reviewed at `b67e32022`, report `execution/maps-priority/p15-recovery-oracle/overnight-20261224.md`.
  - Its fix is real: a restored database no longer signs people back in.
  - **XC-T020 and P15-T031 are not recorded.** `b67e32022` answers every finding of the first two reviews; its runs `20261224T040249Z` (fails
    first), `20261224T041123Z` (12 of 12) and `20261224T041408Z` (`fence`) show it. The third review found one more case for XC-T020 and two
    things to fix before shipping. Findings, proof, limits that are acceptable and the exact list of what is needed are in the private notes of
    this session group (`recovery-approval-review.md`, third review), not here.
  - P15-T031 also lacks its routing-control part. The original withdraws a control and tests two corridors "using old and fresh identities".
    It was shown only with fixed people and domain code, because the product has no route for it. That needs the route, or the user's decision.
  - P15-T011, P15-T020, P15-T030, P15-T008: what is missing is in the report.
- **`claude/load-and-soak-07436b`** (`f01fa595c`). P14-T007: the eight-hour soak `20261223T225301Z` runs on the server until
  12:27 IST on 24 December, collection until about 12:50, steps in `execution/maps-priority/p14-t007-oracle/COLLECT.md`. **No ship,
  restart or load there before then.** P14-T004 fails: 206 of 500 requests a second with the processors full.

## The PIN fix of the signed-in branch breaks two tests here (`2afd51139`)

`postal.ts` is byte for byte this branch's, so it needs no rerun. `text-search.ts` is new: when search refuses or fails for six digits, the page
asks the postal service. Read in the code, and run with the tests' own answers under Node; no browser was used.

| Test on this branch | After the merge |
|---|---|
| `search/search.spec.ts` "PIN and coordinate" | **Fails.** For 999999 search answers "unknown". The page asks again, this fixture has no postal service, and the page says PIN codes are not working |
| `compatibility/client.spec.ts` "dropped and stalled requests" | **Fails.** It drops a PIN search and expects an error; the page now finds the PIN |
| `postalexplorer/explorer.spec.ts` "malformed unknown", `maps-live/lifecycle.spec.ts` | Same words, one more request |

Do this when merging:

1. In `text-search.ts` do not ask again when search answered that the PIN is unknown (`COPY.postal.unknown`). Add that case to
   `tests/map/search-level.test.mjs`. The first and third rows then behave as before.
2. In "dropped and stalled requests" search for a word instead of a PIN.
3. Rerun, five browsers each (`archive` is the option in `run_suites.sh`):

```bash
python3 scripts/searchui/probe.py --grep "PIN and coordinate"
```
```bash
python3 scripts/implementation/probe_metadata_browser.py --compatibility --grep "dropped and stalled" $archive
```

The first covers P11-T001, P11-T013, P11-T019, P11-T020 and P11-T021. The second belongs to P12-T029. Without step 1 also rerun
`python3 scripts/postalexplorer/probe.py --base / --grep "malformed unknown"` (P07-T004, P07-T029). Of the 28 signed-in checks, only the lifecycle
journey of P12-T029 searches a PIN that search refuses, and P15-T018 and P15-T019 already ran with the change: none needs a rerun for it.

## Shortest path for P12-T029, P12-T025, P14-T014, P14-T016 and P15-T006

The claim "blocked until the branches are together" is half right. No suite below needs a file of the signed-in branch, so they could run here
today. But the reviewers compare every input with today's files, and that branch changes the page, so reports made before the merge go stale.
The workflow tests in `tests/e2e/workflows/` are now repaired here.

1. Merge this branch and the signed-in branch, with the PIN steps above.
2. Fix the page defect below; without it P12-T029 and P14-T016 cannot pass.
3. Correct the reviewers in `scripts/testing/` (table below), each with a unit test.
4. Run the suites. `probe` is `python3 scripts/implementation/probe_metadata_browser.py`:

| Check | Runs |
|---|---|
| P12-T029 | `probe --workflows` and `probe --compatibility`, five browsers |
| P14-T014 | `probe --workflows --project chromium-desktop --grep "cold warm viewports"` at `/` and `/maps-service/`; `scripts/mapassets/probe.py` |
| P12-T025 | `probe --compatibility --grep "high DPR"` in Chromium desktop, Android and iOS only: the reviewer wants exactly three |
| P14-T016 | `probe --workflows --project chromium-desktop` at both addresses: once with "long session" and "private saved path", once with "repeated saved route"; a report of the ordinary build's files |
| P15-T006 | `scripts/searchui/probe.py` as in the old receipt, `scripts/arearevisions/probe.py`, `scripts/implementation/probe_ingestion.py`, `probe --grep "arbitrary metadata round trips"`; a new list of security surfaces |

5. One full `python3 scripts/dev/ci.py` last, on the final files. All four reviewers' checks share it. Then run the three reviewers.

| Reviewer | Out of date |
|---|---|
| All three | Want 14 CI commands; there are 20 (`len(STAGES)` in `ci.py`) |
| `review_browser_failover.py` | Demands failover, bridge and area-identity reports. Only P15-T014 and XC-T017 use the first two, and both already passed. Make them optional: that also removes the two fixed counts of 55 tables (the 36 migrations create 90) |
| `review_cache_session.py` | Reads `gpu_process_rss_bytes`; the test now writes `gpu_process_footprint_bytes` and judges growth over all readings. Refuses any saved-route read and any import request; the page now rechecks a loaded route at each session poll, which the tests allow. `--cache` serves only P14-T003, already passed: make it optional. No tool writes `--default-build` |
| `review_search_and_compression.py` | Reads the Go tests from `9.stdout`; that stage is now number 7. 12 of the 24 files in its security list have changed, so the eight surfaces need a new review by hand. The cache, outbox and identity reports are optional already, so P15-T006 does not need them |

The reviewers' points are read from the code only.

### The page keeps old maps (found by the workflow suite)

"long session" fails: each map rebuild (Retry after lost graphics) leaves one whole old map in memory, 42 page elements a cycle, 1941 to 2781 over
24 cycles. The limit is 100. The old page stayed at 1245. The heap snapshot shows why: the new map's events keep the functions of the render that
built it, that render still holds the old map, and so on back. The cause is in `apps/web/src/map/useMapInstance.ts`.

A fix of four lines, tried here and taken out again: the old map leaves the render at once when a new one is due. With it the same test passed and
the count stayed at 1857 in all six readings (`20261224T032928.072743Z`). It is kept as `map-rebuild-leak-fix.patch` in the private notes. It is
**not applied**, because it changes page code that the recorded browser passes ran on. Best applied with the merge, before the five-browser runs.

### The repaired workflow tests, Chromium desktop only

12 of 13 passed in one run on the present page (`20261224T032114.361449Z`). The 13th is "long session"; its last wording fix came after that run, and it
then ran all 24 cycles and failed on the defect above (`20261224T032512.211465Z`). Changes are controls and wording, with these exceptions to look at:

- "selected public tile": the old test expected a selection to end when the map moves. The new page keeps it on purpose (decision 5 in
  `LiquidGlassMapsUX/README.md`). The test now expects that, and that filtering the layer ends the selection and leaves it out of the link.
- "restored search": the place card stays to say why there is no place. The test now demands no actions, no place name or number in the card, and no
  place in a shared link, instead of no card.
- "public selection": after a reload the first stop has no source line and an empty field, where the old page said "Manual coordinate".

## Merge list (nothing is merged; it needs the user's yes)

All four branches start at `f549916ce`, seven commits ahead of `main` (`d6a79968d`). Compared with `git merge-tree` at `63268d921`, `b67e32022`
and `f01fa595c`. All are fully committed. Proposed order, one at a time:

1. **This branch**: page fixes, shared browser helpers and the ledger the others build on.
2. **Signed-in**: one conflict, `docs/development/COMMON-PITFALLS.md`; keep both sides. `postal.ts` and its test are the same on both.
   It merges the page without a text conflict, but needs the PIN steps above.
3. **Recovery**: the same file conflicts; keep both sides. Its entries are already renumbered to CP-157 and CP-158.
4. **Soak**, last and after collection, because its controller runs from that worktree. No conflict.

No pitfall number is used twice now: CP-150 to CP-156 here, CP-157 and CP-158 recovery, CP-160 signed-in.
Main checkout: `docs/deployment/OracleStagingDeployment/DEPLOY_LOG.md` and `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` have
uncommitted edits there and changes here. Keep both.

Rerun after merging, besides the PIN tests: signed-in's `scripts/releasepool/browser.py` with this branch's `registry.py`, and its `maps-live` and
`releasepool` tests with this branch's `tests/e2e/shell.ts`, `playwright.config.ts` and page files. The main journeys once are enough.

The unit test "browser projects do not drift" **passes here** (47 of 47 in its file): `9d70187c3` fixed it. It fails only on branches without that
commit, so merging this branch repairs them.

## Handovers of the other sessions (asked for at 06:52)

Each is in that session's own worktree: `execution/maps-priority/ux-out-of-date/HANDOVER-SIGNED-IN.md` (signed-in checks),
`execution/maps-priority/p14-t007-oracle/HANDOVER.md` (soak), `execution/maps-priority/p15-recovery-oracle/HANDOVER.md` (recovery).
Not reviewed here. In the main checkout, `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` is changed but not committed;
its item 6 also changed on this branch, so keep both changes when merging.

## Before the next ship (each needs the user's yes)

1. Push `claude/name-search-status` (`39b3870d`) of FoodDeliveryAppUI, worktree `FoodDeliveryAppUI-search-status` in the dependency
   clones. `apps/web/labouffe-ui.pin.json` names that commit, so neither CI nor a ship can build the page without it.
2. Merge this branch: the search timeout fix, the page fixes found by these tests, the tests and the receipts.
3. One public window and one ship, after the soak is collected.
4. Afterwards run `scripts/e2e/staging.py` with the updated `tests/e2e/staging/route.spec.ts`, not run against the live site yet.

## Not for an agent, or parked

P15-T001, P15-T023, P15-T025 and P15-T026 need the user or another person. P14-T018 waits for a build machine. P11-T008,
P11-T009 and XC-T026 are parked by the user.
