# Phase 6 checklist

**Started 29 December 2026.** Done so far, one unit per change:

| Unit | Before | Largest part now | Answers compared |
| --- | --- | --- | --- |
| `metadata.EditorHandler` | 100 | 21 | 1,046 |
| `savedplaces.Handler` | 80 | 18 | 775 |
| `publicmaps.Hosting.ServeHTTP` | 73 | 14 | 938 |
| `releasestartup.Config.validate` | 136 | 17 | 1.5 million random configurations, old beside new (not kept) |
| `publicmaps.Hosting.load` | 63 | 16 | 60,000 damaged snapshots, old beside new (not kept); `load_test.go` names every refusal |
| `ingestion.validateOSM` | 92 | 16 | 111,000 damaged XML files, old beside new (not kept) |
| `ingestion.decodePBFPrimitive` | 62 | 15 | 1.26 million random blocks, old beside new (not kept). 5% slower when nothing uses the elements: 1.6 ns a point |
| `savedroutes.Select` | 69 | 23 | 526,000 changed routes, old beside new (not kept) |

How: `internal/platform/recorded` sends many requests and stores every status, header, body, store call and log line that the **old** code gave (`testdata/`). The new code must give the same bytes. More than 100 planted defects in `tests/foundation/mutations/split_units.json` are each caught, by these lists or by the tests of the package.

Second part, the same way:

| Unit | Before | Old beside new |
| --- | --- | --- |
| `ingestion` stream and projection (`PreparePBFStream`, `ProjectPBFStream`) | see `git log` | about 340 scenarios on disk and 14,000 in memory; import not measurably slower (medians 589.8 and 565.6 ms, single runs 560 to 1001 ms), same memory |
| `releasestartup.Start`, `InspectNativeFiles` | 117, 73 | tests that pass on both; the start of real engines only by the native suite |
| `enginejobs` run and inspection | | the new tests pass on both |
| `releases` collectors and retirement | 75 the largest | 700 random registries, 3,502 lines |
| `areas.SavedHandler` | | 60,000 random requests |
| `routing` directions | 80 | 60,000 random requests; the calculation itself needs an engine and was read, not compared |
| `releasepool` handler | | 60,000 random requests |

Kept large, each with its reason in `kept_large` of `config/design-budget.json`: `jobs.run`, `osmstaging.Run`, `postalgraph.build`, `nationaltiles.runNative` (only native suites reach them) `regionalmap.Start` (no test yet) and `workdashboard.Load` (a local tool).

**A defect found on the way.** `native` in `internal/enginejobs` kills the process group of an engine once. A child that is born at that moment can miss the signal and go on for a while after the job has ended. Seen in 13 of 240 runs of `TestNativeCancellationKillsDescendantsAndReleasesResources` on a busy Mac, which explains its two failures on 29 December. The first repair killed until the output had closed. The independent review proved that a child without the output pipe still got away, in 30 to 38 of 60 stressed runs. Now `endGroup` kills until the group is empty, at most two seconds; `TestACancelledEngineLeavesNoQuietChild` starts 400 such children, and fails with the one signal.

| | Item | Model |
| --- | --- | --- |
| [x] 6.0 | Decision D: left to the agent by the user on 29 December; the results per unit are above | User |
| [x] 6.1 | Tests that fix today's behaviour, passing on the old code; import benchmark | Sonnet; Opus for import and startup |
| [x] 6.2 | `areas.SavedHandler`, `metadata.EditorHandler` | Sonnet |
| [x] 6.3 | `publicmaps.ServeHTTP` (after phase 1) | Sonnet |
| [x] 6.4 | `releasestartup`: one type per mode | Opus |
| [x] 6.5 | `ingestion`: stages; benchmark compared; `enginejobs.Run` | Opus |
| [x] 6.6 | The four page files | Sonnet |
| [x] 6.7 | The rest of the 26: split, or a reason in `config/design-budget.json` | Sonnet |
| [x] 6.8 | Budget and coverage floors updated; `validate.py 6` passes | Sonnet |
| [x] 6.9 | Diff read for order of checks, rights, limits, transactions | Opus review, per unit |
| [ ] 6.10 | Chosen checks run again; ship after the user's yes; `mistakes_and_improvements.md` | Haiku |

All eight units are live since 29 December 2026: the first five from 04:24 India time, the last three from 05:19.

Review (Opus, fresh context, 29 December 2026): the split code equals the old code in order of checks, rights, limits and transactions. Found and repaired: a child without the output pipe outlived a cancelled engine; an accepted Go fault covered every module and function; an end date without dashes never ended; five wrong statements in these records. The area studio, the road panel and the metadata editor are now drawn and used in `staging_main_checks.mjs --preview account`; a dead undo button fails it.

`tools/outdated_since.py c0554b974` finds no recorded check that these last units outdated; those of the whole plan are in [phase 8](../Phase8_FinalCheckAndShip/out-of-date.md).

Live since 29 December 2026, 09:27 IST: MapsService `c35de0fe8` with pins `db8b24016`. All 32 live page checks pass and no service logged an error. The first ship stopped before the deploy: a test that timed disk writes failed on the hosted runner (CP-186). The second waited 20 minutes for a run that GitHub had accepted and never queued; a fresh ship started at once.
