# Phase 6: split the large units

Model: Sonnet for handlers and page (6.2, 6.3, 6.6); Opus for startup and import (6.4, 6.5)
Review: Opus; a new context for Opus work

## Goal

Each of the large units does one job, and a new case is added beside the others instead of inside a long function. Same behaviour, no slower.

| Principle | Where it is missing | Change |
| --- | --- | --- |
| Single responsibility | `areas.SavedHandler` (98), `metadata.EditorHandler` (100), `publicmaps.ServeHTTP` (73): route, read input, check rights, act and answer in one function | A route table; per route one small function; shared steps (method, size, session, request number) wrap them |
| Open/closed | `releasestartup.Start` (117, 520 lines) and `Config.validate` (136): one branch per mode | **Strategy**: each mode is one type with `Validate` and `Start`, in one table. A new mode is a new entry |
| Single responsibility | `ingestion.PreparePBFStream` (184, 476 lines), `ProjectPBFStream` (133), `validateOSM` (92) | **Pipeline**: read, decode, check, project, write as separate stages with their own limits, joined by one function |
| Dependency inversion | Startup and import build their own files, clocks and clients | They are passed in as small interfaces **that the user of them defines**. No interface with a single implementation unless a test or a second mode needs it |
| Interface segregation | Handlers that get a whole store to use two methods | They name the two methods |
| Single responsibility | `enginejobs.Run` (91) | One function per job state; the state table is data |
| Page | `useMetadata.tsx`, `AreaStudio.tsx`, `RoadPanel.tsx`, `useSavedAreas.tsx`: network, state and drawing together | Rules in plain units without React, as `tile-retry.ts` in phase 1; the hook holds state; the component draws |

Liskov substitution: no fault was found; Go has no inheritance here.

## Rules

- **Tests first.** For each unit, write tests that fix today's behaviour (every route and status, every mode, every import refusal and limit) and pass on the old code. They are not changed while the code is.
- Only the 26 functions over complexity 60, and only where the split separates real jobs. The other 109 over 30 are split when someone works on them; the budget keeps them from growing.
- Limits, order of checks, error codes and transaction bounds are behaviour. The order "rights before existence" must not change, or an answer could reveal what someone else owns.
- Import must not become slower or need more memory: a benchmark before and after, five runs each. Worse by more than 5 % is not accepted.
- One unit per change, each reviewed before the next.

## Recorded checks (decision D)

From `python3 scripts/testing/receipts_of.py FILE…`, 28 December 2026. Only **one** still current check would be lost by splitting these units: XC-T011, with
`SavedHandler`. The others are out of date already, or hold a copy of the file and stay whole when it changes.

| Unit (complexity) | File | Current checks a change would lose | Already out of date | Hold a copy |
| --- | --- | --- | --- | --- |
| `PreparePBFStream` (184) | `internal/ingestion/pbf_stream.go` | 0 | 47 | 0 |
| `Config.validate` (136) | `internal/releasestartup/config.go` | 0 | 4 | 2 |
| `ProjectPBFStream` (133) | `internal/ingestion/pbf_projection.go` | 0 | 47 | 0 |
| `Start` (117) | `internal/releasestartup/start.go` | 0 | 4 | 2 |
| `EditorHandler` (100) | `internal/metadata/http.go` | 0 | 5 | 49 |
| `SavedHandler` (98) | `internal/areas/saved_http.go` | 1: XC-T011 | 4 | 21 |
| `validateOSM` (92) | `internal/ingestion/osm.go` | 0 | 47 | 0 |
| `Run` (91) | `internal/enginejobs/run.go` | 0 | 38 | 0 |
| `InspectCompleted` (87) | `internal/enginejobs/inspect.go` | 0 | 38 | 0 |
| `Start` (85) | `internal/regionalmap/regional.go` | 0 | 4 | 0 |
| `directionsConfigured` (80) | `internal/routing/directions.go` | 0 | 4 | 39 |
| `Handler` (80) | `internal/savedplaces/http.go` | 0 | 4 | 0 |
| `Store.CollectNative` (75) | `internal/releases/native_gc.go` | 0 | 38 | 0 |
| `Load` (74) | `internal/workdashboard/model.go` | 0 | 39 | 0 |
| `Hosting.ServeHTTP` (73) | `internal/publicmaps/hosting.go` | 0 | 5 | 52 |
| `InspectNativeFiles` (73) | `internal/releasestartup/inventory.go` | 0 | 38 | 0 |
| `DependencyFailure` (72) | `internal/platform/httpapi/diagnostic.go` | 0 | 4 | 2 |
| `run` (71) | `internal/jobs/run.go` | 0 | 39 | 0 |
| `Run` (71) | `internal/osmstaging/run.go` | 0 | 40 | 0 |
| `Select` (69) | `internal/savedroutes/path.go` | 0 | 5 | 41 |
| `Lease.serveContract` (68) | `internal/releasepool/http.go` | 0 | 4 | 3 |
| `build` (63) | `internal/postalgraph/build.go` | 0 | 6 | 35 |
| `Hosting.load` (63) | `internal/publicmaps/hosting.go` | 0 | 5 | 52 |
| `decodePBFPrimitive` (62) | `internal/ingestion/pbf.go` | 0 | 47 | 0 |
| `runNative` (62) | `internal/nationaltiles/run.go` | 0 | 4 | 2 |
| `Store.withNativeCollection` (62) | `internal/releases/native_retirement.go` | 0 | 38 | 0 |
| `Store.CollectGenerated` (61) | `internal/releases/generated_gc.go` | 0 | 42 | 0 |

For `SavedHandler`: the user chooses: split and run those checks again, split and let them go out of date, or leave the unit. **Without an answer, a unit with current checks is not touched.**
