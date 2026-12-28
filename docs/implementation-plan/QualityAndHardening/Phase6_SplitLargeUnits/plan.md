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

Filled in by item 4.6: unit, files, checks recorded with them. The user chooses per unit: split and run those checks again, split and let them go out of date, or leave the unit. **Without an answer, a unit with current checks is not touched.**
