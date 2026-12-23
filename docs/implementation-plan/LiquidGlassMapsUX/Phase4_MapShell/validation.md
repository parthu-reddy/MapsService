# Phase 4 validation

Only these, once, by the [testing rule](../EXECUTION.md#testing-only-the-few-main-things). Everything else is listed as not tested.

```bash
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
```

| Main check | How | State |
| --- | --- | --- |
| Map loads, layers, place card | `tests/e2e/mapexperience/shell.spec.ts` on Chromium; once more on iPhone at the end | Chromium and iPhone passed at P4.8 |
| Saved areas | `scripts/areasaved/probe.py` | passed, 20 of 20 |
| Search | `tests/e2e/search/search.spec.ts` | to run |
| Directions | `tests/e2e/directions/routes.spec.ts` | to run |
| Sign-in | `scripts/e2e/identity.py`; if its provider cannot start on this Mac, one sign-in on staging after the ship | to run |

`liquid_glass_ux.py phase4` has 10 of 11 checks passing and is not repeated. `frame_floor` is read once on staging after the ship.
