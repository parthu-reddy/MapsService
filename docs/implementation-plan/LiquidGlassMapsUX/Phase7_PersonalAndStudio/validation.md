# Phase 7 validation

Only these, once, by the [testing rule](../EXECUTION.md#testing-only-the-few-main-things). Everything else is listed as not tested.

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/savedplaces/...
make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
```

| Main check | How |
| --- | --- |
| Sign in, save Home, see it again, remove it | one browser journey, Chromium |
| Studio opens for an editor and closes back to the map | one browser journey, Chromium |
| Unknown, foreign and archived places give the same answer; signed out, nothing private is requested | Go and client unit tests, **never cut** |

In ApiGateway: `./mvnw -q test -Dtest='MapsGatewayFilterTest,MapsGatewayConfigurationTest'`. The staging run after the ship is one sign-in and one saved place.
