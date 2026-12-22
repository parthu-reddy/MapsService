# Phase 7 validation

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/savedplaces/... --package ./internal/savedroutes/...
make contracts-test && make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/e2e/maps_session.py --project chromium-desktop
python3 scripts/e2e/maps_session.py --origin "$MAPS_PREVIEW_ORIGIN" --live-stack --project chromium-desktop
python3 scripts/testing/run.py --suite editor --project chromium-desktop --project webkit-ios-emulated
python3 scripts/testing/liquid_glass_ux.py phase7 --report <run>/report.json
```

In ApiGateway (integration clone): `./mvnw -q test -Dtest='MapsGatewayFilterTest,MapsGatewayConfigurationTest'`. Extend
these; there is no `MapsRoutesTest`.

`liquid_glass_ux.py phase7` asserts:

- **id_parity:** from the native test's JSON report, the responses for an unknown, foreign and archived place ID are
  byte-identical in status, headers (excluding request ID and date) and body.
- **private_gating:** in the Playwright network logs for signed-out runs, no request goes to `/api/v1/places`,
  `/api/v1/search/resources` or `/api/v1/areas*`.
- **studio_lazy:** the Vite manifest puts Studio modules only in dynamic chunks, and a signed-out run never fetches
  those chunks (network log).
- **gateway_policies:** every new Maps path in the contracts has a `MapsRoutes` policy. This is checked by parsing
  the Java source's `p.equals`/`p.matches` literals with a small tokenizer, compared with the contract paths.
- **targets_realised / old_panels_gone:** as in earlier phases.

Seen failing first: a foreign ID returns 403 instead of the unknown-ID shape, a private request made while signed
out, a static Studio import, and a contract path missing from `MapsRoutes`.
