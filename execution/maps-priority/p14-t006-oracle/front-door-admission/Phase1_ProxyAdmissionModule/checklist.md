# Phase 1 checklist

- [ ] Read COMMON-PITFALLS (CP-112 to CP-123) and record the IDs that apply.
- [ ] Write `validation.md`'s scripts into `proxy/validate_phase1.py` before writing the module.
- [ ] Create `proxy/go.mod` with Caddy pinned at `31f9f0cb99` plus the x/crypto v0.60.0 and x/net v0.64.0 raises; `go mod tidy`; record go.sum's hash.
- [ ] `proxy/admission/admission.go`: the module, Caddyfile unmarshalling, Validate, and ServeHTTP with active and queue slots.
- [ ] `proxy/admission/summary.go`: the 10 s summary through Caddy's zap logger.
- [ ] `proxy/cmd/caddy/main.go`.
- [ ] Unit tests (plan.md list); `go test -race -timeout 120s ./...` passes.
- [ ] Mutation spec written; every mutant is killed by its expected assertion.
- [ ] `deploy/Dockerfile.proxy` builds `proxy/cmd/caddy`; a local `docker build` for linux/arm64 passes, `go version -m` lists the module, and `caddy list-modules` shows `http.handlers.maps_admission`.
- [ ] Update `tests/deploy/test_registry.DerivedImages` for the new build and watch it fail on the old Dockerfile.
- [ ] repository_guard exits 0.
