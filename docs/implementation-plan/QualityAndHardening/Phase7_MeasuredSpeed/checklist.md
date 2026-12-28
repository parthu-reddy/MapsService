# Phase 7 checklist

| | Item | Model |
| --- | --- | --- |
| [ ] 7.1 | Questions 1 to 4 answered with numbers in `measured.json` | Opus; Haiku runs |
| [ ] 7.2 | Benchmarks for five request paths; allocation limits as tests | Sonnet |
| [ ] 7.3 | At most three changes chosen, each with cause and expected gain | Opus |
| [ ] 7.4 | Each made and measured; kept or taken back | Sonnet |
| [ ] 7.5 | Load run on the Oracle server before and after | Haiku |
| [ ] 7.6 | `validate.py 7` passes; are the numbers fair? | Opus review |
| [ ] 7.7 | Ship after the user's yes; `mistakes_and_improvements.md` | Haiku |

Started 29 December 2026. Questions 1 to 3 are answered in `measured.json`; question 4 (profile under load on the Oracle
server) and the benchmarks are open, so the phase is open. One change is made: the page asks for the tile description
beside the style (`askForTiles` in `apps/web/src/map/map-release.ts`; six planted faults in
`tests/foundation/mutations/map_start.json`, all caught).
