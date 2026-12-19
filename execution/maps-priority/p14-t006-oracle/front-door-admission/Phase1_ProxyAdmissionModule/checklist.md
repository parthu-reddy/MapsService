# Phase 1 checklist

- [x] Read COMMON-PITFALLS (CP-112 to CP-123) and record the IDs that apply.
- [x] Write `validation.md`'s scripts into `proxy/validate_phase1.py` before writing the module.
- [x] Create `proxy/go.mod` with Caddy pinned at `31f9f0cb99` plus the x/crypto v0.60.0 and x/net v0.64.0 raises; `go mod tidy`; record go.sum's hash.
- [x] `proxy/admission/admission.go`: the module, Caddyfile unmarshalling, Validate, and ServeHTTP with active and queue slots.
- [x] `proxy/admission/summary.go`: the 10 s summary through Caddy's zap logger.
- [x] `proxy/cmd/caddy/main.go`.
- [x] Unit tests (plan.md list); `go test -race -timeout 120s ./...` passes.
- [x] Mutation spec written; every mutant is killed by its expected assertion.
- [x] `deploy/Dockerfile.proxy` builds `proxy/cmd/caddy`; a local `docker build` for linux/arm64 passes, `go version -m` lists the module, and `caddy list-modules` shows `http.handlers.maps_admission`.
- [x] Update `tests/deploy/test_registry.DerivedImages` for the new build and watch it fail on the old Dockerfile.
- [x] repository_guard exits 0.

Notes on the implementation (18 Dec 2026):
- The summary is in `admission.go`, not a separate `summary.go`.
- The request id is always the proxy's own UUID, because a client's `X-Request-ID` is untrusted at the first hop.
- Applicable pitfalls: CP-066 (expect text), CP-117, CP-120 (every wait bounded; a hang in one mutant was fixed), CP-123.
- Validation: `python3 proxy/validate_phase1.py --mutations evidence/P14/P14-T006/mutations/front-door-proxy-20261218/mutations.json --image maps-proxy-admission:local` passed every check.
