# Phase 5 validation

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/suggest/... --package ./internal/discovery/... --package ./internal/countrysearch/... --package ./internal/releasesearch/...
make contracts-test && make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/testing/run.py --suite map --grep 'search|postal|place|PIN' --project chromium-desktop --project webkit-ios-emulated
node scripts/testing/ux_baseline.mjs --origin https://maps.labouffe.in --suggest-corpus tests/fixtures/suggest/queries.json --out <run>
python3 scripts/testing/liquid_glass_ux.py phase5 --report <run>/report.json
```

`liquid_glass_ux.py phase5` asserts:

- **suggest_quality:** for the owned query corpus `tests/fixtures/suggest/queries.json`, each entry gives
  `{q, bias, expected_ids_in_top_k, k}`. It is built from retained Bengaluru data with Latin, Kannada and Hindi
  names, typos excluded. The pass rate must be ≥ the threshold recorded in the corpus file, set from the first
  measured run and never lowered silently.
- **suggest_latency:** in-process `go test -bench` p95 ≤ 15 ms (parsed from benchmark output), and staging
  end-to-end p95 ≤ 120 ms over the corpus (from the report).
- **degrades:** with `suggest.available:false`, typing sends no `suggest` request and Enter still searches.
- **artifact_pinned:** the served index manifest's SHA-256 values equal the recorded build receipt. The manifest's
  source SHA-256 is the admitted H6 hash.
- **privacy:** the captured server logs for the corpus run contain no query string. Each corpus `q` is searched for
  in the log text by the script, which makes this the one place a string search is the actual assertion.
- **details_safe:** a hostile fixture (`javascript:` website, credentials in URL, 10 KB phone) is dropped by both
  server and client validation. The rendered card has no `href` outside `https:`/`tel:` (from the Playwright DOM
  snapshot).
- **targets_realised / old_panels_gone:** the same AST checks as phase 4, for this phase's rows and for the deleted
  panels.

Seen failing first: ranking bias removed (the quality score drops), a query logged, a `javascript:` link passed
through, and `SearchPanel.tsx` left in place.
