# Phase 1: proxy admission module

## Current state (read in source, 18 December 2026)

- **Build:** `deploy/Dockerfile.proxy` builds Caddy from master commit `31f9f0cb99` with `go build ./cmd/caddy`, after
  raising x/crypto to v0.60.0 and x/net to v0.64.0, on Go 1.27.5. It asserts those versions with `go version -m`.
  `tests/deploy/test_registry.DerivedImages.test_caddy_is_the_pinned_commit_with_its_go_modules_verified` guards
  that build.
- **No suitable limiter:** stock Caddy has no in-flight limiter. The transport's `max_conns_per_host` blocks without
  a deadline, which is a queue, not a refusal.
- **Pattern to reuse:** `internal/publicmaps/admission.go`, with its active and queue channels, bounded wait,
  `cancelled` cause, 10 s summary and UUID-only request id echo, together with its tests and mutation spec.

## Design

- **Layout:** a separate Go module `proxy/` with its own `go.mod`, so Caddy's dependency graph never enters the
  MapsService module.
  - `proxy/admission/`: the Caddy HTTP handler module `http.handlers.maps_admission`.
  - `proxy/cmd/caddy/main.go`: imports `caddy/v2/modules/standard` and `proxy/admission`, then runs `caddycmd.Main()`.
- **The module:** one instance per class, configured in the Caddyfile:
  `maps_admission <class> { active N; queued N; wait D; code C }`.
  - `class` is `tiles` or `api`.
  - Validation refuses a zero or negative bound, a wait outside 10–1000 ms, and a code that is not `[A-Z_]+`.
- **On a request:**
  - try an active slot;
  - else, if a queue slot is free, wait up to `wait` for an active slot;
  - else refuse at once.
  - When the queue wait expires, refuse.
  - When the client leaves, return nothing and count no refusal.
  - Release the slot when the downstream handler returns, which happens after the response body has been written.
- **Refusal:** status 503, `Retry-After: 1`, `Cache-Control: no-store`, `Content-Type: application/json`, and
  `{"error":{"code":C,"message":"…","request_id":id}}`.
  - `id` is the incoming `X-Request-ID` only if it is a UUID; otherwise Caddy's `{http.request.uuid}`.
  - No other request data is echoed.
- **Log:** one zap Warn per 10 s window that had refusals: "proxy load shed". Fields: operation=proxy_admission,
  stage=admission, class, error_kind=busy, refused_queue_full, refused_queue_deadline, in_flight_peak, active_limit,
  queued_limit, queued_wait_peak_ms, window_ms, first_refused_request_id. No path, IP or header values.
- **Build:** `deploy/Dockerfile.proxy` adds `proxy/` to the build context and builds `proxy/cmd/caddy`.
  - `proxy/go.mod` requires Caddy at the pseudo-version of `31f9f0cb99` and the same x/crypto and x/net raises.
  - The `go version -m` assertions gain a check that the admission module is linked.
  - The Caddy version string and the official runtime layout are unchanged.

## Tests

The unit tests sit beside the module and use `caddyhttp` handler tests with a blocking fake next handler. Every wait
is bounded (CP-120).

- **Fast refusal:** beyond active plus queued, the refusal comes in under 50 ms, with 503, the code, Retry-After,
  no-store, a JSON envelope and a UUID-only request id.
- **Queue:** a queued request is admitted when a slot frees, and refused after `wait` when none does.
- **Cancellation:** a client that cancels while queued is not counted as a refusal.
- **Release:** slots come back after the body is written, including when the downstream handler returns an error.
- **Classes:** the two classes are independent; a full tiles class does not refuse API requests.
- **Caddyfile:** parsing accepts the documented form and refuses each invalid bound by name.
- **Summary log:** one summary per window that had refusals, none for a quiet window, and the fields carry no path
  or IP.

Mutation spec: `proxy/admission/admission_mutations.json`, run with `scripts/testing/mutate.py`. Expected mutants
include:

- the queue never admits;
- the wait is ignored;
- the release is skipped;
- refusal on cancel;
- the wrong status;
- no Retry-After;
- the request id echoed unchecked;
- shared class state;
- the summary every window.
