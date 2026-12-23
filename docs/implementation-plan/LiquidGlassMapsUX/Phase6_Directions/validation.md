# Phase 6 validation

Only these, once, by the [testing rule](../EXECUTION.md#testing-only-the-few-main-things). Everything else is listed as not tested.

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/routing/... --package ./internal/countryrouting/...
make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
```

| Main check | How |
| --- | --- |
| Two stops give a route with steps, without a Calculate button | one browser journey, Chromium and iPhone |
| Dragging a stop changes the route | one browser journey, Chromium |
| Every engine turn type has an answer and an icon | Go and client unit tests |

After the ship, one real route on staging.
