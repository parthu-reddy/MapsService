# Phase 8 validation

Only these, once, by the [testing rule](../EXECUTION.md#testing-only-the-few-main-things). Everything else is listed as not tested.

```bash
python3 -m unittest tests.deploy.test_mapassets_build
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
```

| Main check | How |
| --- | --- |
| The new map loads in light and dark | `shell.spec.ts` theme case, Chromium and iPhone |
| Labels are readable against the map | the contrast check, one run |
| Each Indian script draws real letters | one picture per script, looked at by Opus |
| Reduced motion does not animate the map | client unit test |
