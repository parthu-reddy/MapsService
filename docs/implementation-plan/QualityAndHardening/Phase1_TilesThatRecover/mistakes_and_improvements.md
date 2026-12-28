# Phase 1: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| The first version passed its tests and a browser check, and still had three faults. The stand-in map never changed a tile's state as MapLibre does. | Test against the library's own code when the code depends on its state (CP-177). |
| The reviewer's fix for the first fault missed the copies of a tile beyond zoom 14. A second round found it. | Review the fix as well as the first version, with the case that is most common for visitors: here street zoom. |
| "The answer broke off" and "cannot be decoded" both come without a status. The plan had treated both as final. | Read how the library reports each failure before writing the table of cases. |
| The plan sent failures through `httpapi.DependencyFailure`, one line for each. In an outage that is thousands of lines. | Check the volume of a log line for the worst hour, not for one failure. |
| Four gateway tests failed on the Mac because the `Deployment` checkout beside it is older than the pinned one. | Run the gateway's tests with the Deployment commit of `deploy/java-integration.json`. |
| A planted defect named a test that had been renamed, so a caught defect counted as missed. | After renaming a test, search `tests/foundation/mutations` for its old name. |

What worked: refusing one tile on the live page first showed the fault in seconds, and the same script proved the repair before and after the ship.
