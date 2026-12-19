# Phase 1 validation

Every check is programmatic. `proxy/validate_phase1.py` runs all of them and exits non-zero on the first failure. It
prints one JSON line per check.

1. **Module graph:** run `go list -m -json all` in `proxy/` and parse the JSON.
   - `github.com/caddyserver/caddy/v2` resolves to the pseudo-version naming `31f9f0cb99`.
   - x/crypto is exactly v0.60.0 and x/net is exactly v0.64.0.
   - `go-jose/v3` is absent.
2. **Unit tests:** run `go test -json -race -timeout 120s ./...` and parse the event stream.
   - Each named test in plan.md has an `Action: pass` event.
   - There are no `fail` or `skip` events.
   - The count of passed top-level tests equals the expected list, which is kept in the script.
3. **Mutation:** run `python3 scripts/testing/mutate.py proxy/admission/admission_mutations.json` and parse its JSON
   result.
   - `killed == total` and `total >= 9`.
   - No mutant is `survived` or `killed_elsewhere`.
4. **Static:** `gofmt -l` and `go vet ./...` produce empty output.
5. **Image:** `docker build -f deploy/Dockerfile.proxy --platform linux/arm64`, then inside the image:
   - `caddy list-modules` contains `http.handlers.maps_admission`;
   - `go version -m /usr/bin/caddy` lists the `proxy` module and the pinned versions.
   The script parses that output and does not grep it.
6. **Registry guard:** `python3 -m unittest tests.deploy.test_registry -v`, parsed for 0 failures.
   The changed DerivedImages test has been seen failing against the pre-change Dockerfile, and that run is recorded.
