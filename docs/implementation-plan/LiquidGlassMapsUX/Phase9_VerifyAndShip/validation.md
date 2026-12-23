# Phase 9 validation

Only these, once, by the [testing rule](../EXECUTION.md#testing-only-the-few-main-things). Everything else is listed as not tested.

```bash
python3 scripts/dev/repository_guard.py
python3 scripts/testing/liquid_glass_plan.py
```

| Main check | How |
| --- | --- |
| Map loads, search, directions, sign-in, a saved place | one pass each on staging after the last ship, Chromium |
| Map loads on other browsers | `shell.spec.ts` once on iPhone and once on Firefox |
| Startup time and frame rate | one staging measurement beside the phase 1 one |

A journey that passed on the same code in phases 4 to 8 is reused, not repeated. There is no five-browser matrix and no rerun of acceptance procedures.
