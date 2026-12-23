# Phase 5 validation

Only these, once, by the [testing rule](../EXECUTION.md#testing-only-the-few-main-things). Everything else is listed as not tested.

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/suggest/... --package ./internal/discovery/...
make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
```

| Main check | How |
| --- | --- |
| Type, pick a suggestion, see the place card | one browser journey, Chromium and iPhone |
| A PIN search opens its place | one browser journey, Chromium |
| Type-ahead off: Enter still searches and no suggest request is sent | client unit test |
| A query is never logged; `javascript:` links are dropped | Go and client unit tests |

After the ship, one timing of `suggest` on staging against 120 ms at the 95th percentile.
