# Phase 7 checklist

| | Item | Model |
| --- | --- | --- |
| [x] 7.1 | Questions 1 to 4 answered with numbers in `measured.json` | Opus; Haiku runs |
| [x] 7.2 | Benchmarks for five request paths; allocation limits as tests | Sonnet |
| [x] 7.3 | At most three changes chosen, each with cause and expected gain | Opus |
| [x] 7.4 | Each made and measured; kept or taken back | Sonnet |
| [x] 7.5 | Load run on the Oracle server before and after the last ship: no difference (`load` in `measured.json`) | Haiku |
| [x] 7.6 | `validate.py 7` passes; are the numbers fair? | Opus review |
| [x] 7.7 | Ship after the user's yes; `mistakes_and_improvements.md` | Haiku |

Started 29 December 2026. The four questions are answered in `measured.json`. The profile
under load names no Go function that is worth a change, so one change is made and no more were chosen: the page asks for the tile description
beside the style (`askForTiles` in `apps/web/src/map/map-release.ts`; six planted faults in
`tests/foundation/mutations/map_start.json`, all caught).

Benchmarks and memory limits (`speed_test.go` in each package; every limit was seen to fail with more memory taken,
`tests/foundation/mutations/request_memory.json`). This server's own work per request on this Mac, without the engine or
the network, 29 December 2026:

| Path | Time | Allocations | Limit |
| --- | --- | --- | --- |
| Admission of a request | 1.8 µs | 30 | 35 |
| Tile | 5 µs | 87 | 100 |
| Strict JSON, twenty stops | 16 to 22 µs | 391 | 450 |
| Search answer, ten places | 26 µs | 307 | 380 |
| Suggestion | 50 µs | 309 | 360 |

A visitor waits hundreds of milliseconds, so none of these is worth making faster now.

Live since 05:19 India time on 29 December 2026. Measured again on the shipped page, the change gives 6 to 10 %, not quite
the 10 % that the plan asks for. The user decided on 29 December 2026 to keep it (`user_decision` in `measured.json`).

The review of the numbers (Opus, 29 December 2026) found that the "before" load run came after most of the plan was live, so it says nothing about the plan as a whole, and that no real phone was measured. Both are now said beside the numbers.
