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

For 6.5: `TestNativeCancellationKillsDescendantsAndReleasesResources` in `internal/enginejobs` failed twice on a busy Mac on 29 December and passed 18 times in a row alone. The run took the full second that `native` waits for an open pipe, so a descendant may have outlived the kill. Not proven; look at it when that unit is split.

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
