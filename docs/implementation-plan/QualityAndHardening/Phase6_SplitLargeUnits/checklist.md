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

How: `internal/platform/recorded` sends many requests and stores every status, header, body, store call and log line that the **old** code gave (`testdata/`). The new code must give the same bytes. 73 planted defects in `tests/foundation/mutations/split_units.json` are each caught, by these lists or by the tests of the package.

Second part, the same way:

| Unit | Before | Old beside new |
| --- | --- | --- |
| `ingestion` stream and projection (`PreparePBFStream`, `ProjectPBFStream`) | see `git log` | about 340 scenarios on disk and 14,000 in memory; import 589.8 ms before, 565.6 ms after, same memory |
| `releasestartup.Start`, `InspectNativeFiles` | 117, 73 | tests that pass on both; the start of real engines only by the native suite |
| `enginejobs` run and inspection | | the new tests pass on both |
| `releases` collectors and retirement | 62 the largest | 700 random registries, 3,502 lines |
| `areas.SavedHandler` | | 60,000 random requests |
| `routing` directions | 80 | 60,000 random requests; the calculation itself needs an engine and was read, not compared |
| `releasepool` handler | | 60,000 random requests |

Kept large, each with its reason in `kept_large` of `config/design-budget.json`: `jobs.run`, `osmstaging.Run`, `postalgraph.build`, `nationaltiles.runNative` (only native suites reach them) and `regionalmap.Start`, `workdashboard.Load` (no test yet; see the reason there).

**A defect found on the way.** `native` in `internal/enginejobs` kills the process group of an engine once. A child that is born at that moment can miss the signal and go on for a while after the job has ended. Seen in 13 of 240 runs of `TestNativeCancellationKillsDescendantsAndReleasesResources` on a busy Mac, which explains its two failures on 29 December. The group is now killed until its output has closed: 0 of 240.

| | Item | Model |
| --- | --- | --- |
| [ ] 6.0 | Decision D recorded per unit | User |
| [ ] 6.1 | Tests that fix today's behaviour, passing on the old code; import benchmark | Sonnet; Opus for import and startup |
| [ ] 6.2 | `areas.SavedHandler`, `metadata.EditorHandler` | Sonnet |
| [ ] 6.3 | `publicmaps.ServeHTTP` (after phase 1) | Sonnet |
| [ ] 6.4 | `releasestartup`: one type per mode | Opus |
| [ ] 6.5 | `ingestion`: stages; benchmark compared; `enginejobs.Run` | Opus |
| [ ] 6.6 | The four page files | Sonnet |
| [ ] 6.7 | The rest of the 26: split, or a reason in `config/design-budget.json` | Sonnet |
| [ ] 6.8 | Budget and coverage floors updated; `validate.py 6` passes | Sonnet |
| [ ] 6.9 | Diff read for order of checks, rights, limits, transactions | Opus review, per unit |
| [ ] 6.10 | Chosen checks run again; ship after the user's yes; `mistakes_and_improvements.md` | Haiku |

All eight units are live since 29 December 2026: the first five from 04:24 India time, the last three from 05:19.
