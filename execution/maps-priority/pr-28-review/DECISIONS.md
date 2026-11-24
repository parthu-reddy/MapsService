# PR 28 review — 24 November 2026

Reviewed head `4ce34cc919f7e40da525f669fabc7ea3114bdbd9` against `main`
`9cb1dcc56f4996fdc65446058949db07b24452b0`. The submitted
[engineering record](../20261124T085933Z-code-and-tests/HANDOFF.md) is left
byte-for-byte as submitted. This file records what the review found, what it
changed, and how each claim was verified.

## What PR 28 does, as read in the source

`JavaAdapter.GuardBody(next, limit)` (`internal/identity/java_relay.go`) wraps
`GuardWithBodyAdmission` with a header-only check. A declared
`Content-Length > limit` is refused with 413 `PAYLOAD_TOO_LARGE` before identity,
and the body is never read. That matches the CP-001 lesson from PR 27.
`internal/edge` mounts it on these routes:

- metadata;
- spatial relations;
- grants and export/execute jobs;
- saved routes and annotations;
- roads and road metadata.

Each limit was compared against the handler that decodes the body, and all of
them matched.

## Findings

1. **The edge composition was untested.** Two mutations passed the whole suite
   at the submitted head:
   - the annotations mount limit set to 4096;
   - the metadata mount reverted to plain `Guard`.

   The unit tests covered `GuardBody` itself, not where and with which limit
   it is mounted.
2. **The edge limits were duplicated literals.** Mounts repeated `4096`, `65536`
   and `400000` beside the decoders that enforce them, so the two could drift
   silently.
3. **The floor was 8, not 9.** The P15-T005 claim had no work distinct from
   the other targets. The remaining seven test-only targets are legitimate
   in-process regressions. The ledger only changed `engineering_changes`, no
   procedure was closed, and no Java repository was touched.

## Changes made by the review

- **Single-source limits.** Each limit is now one exported constant, used by
  both the decoder and the edge mount:
  - `httpapi.ObjectBytes` (4096, used by `DecodeObject`);
  - `httpapi.RoadObjectBytes` (65536, used by `DecodeRoadObject`);
  - `httpapi.EmptyBodyBytes` (0, routes that require `EmptyBody`);
  - `savedroutes.AnnotationBytes` (400000).

  `internal/edge/areas.go` and `routing.go` mount those constants, plus the
  existing `metadata.RecordBytes`, `relations.ByteLimit` and
  `areas.RequestBytes`.
- **`internal/identity/edge_composition_test.go`** (package `identity_test`),
  backed by `export_test.go`'s `EdgeFixture`, composes the real edge handlers
  behind the verified-gateway mTLS fixture:
  - `TestEdgeBodyRoutesApplyDomainLimitBeforeIdentity` covers 30 body routes,
    each paired with its domain constant. An anonymous request at the exact
    limit gets 401. A signed-in request at limit+1 gets 413
    `PAYLOAD_TOO_LARGE`. Both read 0 body bytes and make 0 authority calls.
  - `TestEdgePrivateReadRoutesRequireIdentity` covers the P15-T005 matrix of
    30 private GET routes. An anonymous request gets 401 with
    `private, no-store` and no decision. An untrusted peer gets 403. This gives
    P15-T005 distinct coverage, so the floor of 9 now holds.
  - `TestEdgeRouteTablesCoverEveryMountedRoute` walks the AST of
    `internal/edge/*.go`. It fails on any mounted route that has no
    classification, and on any classified route that is no longer mounted.
    Mounts that sit before identity by design are listed with their reason:
    machine execute, session endpoints capped by `DecodeObject`, capabilities,
    and the resource paths that production passes as nil.

## Mutation verification (each observed red, then reverted)

| # | Mutation | Failing gate |
|---|---|---|
| M1 | annotations mount limit → `ObjectBytes` | body-route test: exact-limit 413, expected 401 |
| M2 | metadata mount → `Guard` | body-route test: refusal consulted Java |
| M3 | resource reads unguarded | private-read test: `/api/v1/resources` |
| M4 | extra unclassified mount | route-completeness test |
| M5 | `GuardBody` calls `BoundBody` | body-route test: 65536 bytes read |
| M6 | saved-routes mount → `Guard`, rebuilt edge image | E2E: declared overflow did 1 resolve + 1 Java validate |

After each revert, `git diff` showed only the intended review edits.

## Gates on the final tree

- `go test -race -count=1`: ok for identity, edge, httpapi, savedroutes,
  metadata, roads, areas and `cmd/maps-edge`. An earlier run on the same edits
  also passed inspection, publicmaps, relations and the remaining packages.
- `go vet ./internal/... ./cmd/...`: ok.
- `make contracts-test`: 16/16. `make contracts-check`: passed.

## E2E through the real ingress chain

The harness (`harness/stack.py`, `harness/e2e_body_admission.py`) runs an owned
Compose project, `maps-review-p28e2e`, with this chain:

- Caddy TLS proxy;
- Spring ApiGateway, built from IdentityService `60793156` and ApiGateway
  `28d3a6eb` on `codex/maps-production-integration`;
- Go edge over mTLS;
- Java IdentityService, Postgres and Redis.

The client signs in with a real OTP for a synthetic `9000xxxxxx` phone. It
provisions the subject as editor in `spatial` and `routing` `actor_authorities`,
as `tests/e2e/maps-live` does. TLS is verified against the proxy's local root CA.
Bodies are sent with curl, so a refusal made from headers alone is observed
rather than lost to a connection reset. Each response is attributed to the hop
that sent it: the edge sets `X-Request-ID` and logs it, and the gateway's own
refusal has neither. Identity work is counted from the edge's `maps_identity`
events.

Result: 34/34 cases passed. Retained reports:

- [e2e/e2e-report.json](e2e/e2e-report.json) (SHA-256 `e1e5c0c4…`);
- [e2e/e2e-report-restored.json](e2e/e2e-report-restored.json), the
  restored-image rerun;
- [e2e/e2e-report-mutant-saved-guard.json](e2e/e2e-report-mutant-saved-guard.json),
  the M6 red run.

| Case (×9 routes) | Observed |
|---|---|
| declared limit+1 | 413 everywhere. The gateway answered on 6 routes where its limit equals the edge's. The edge answered on saved routes, grants and export-jobs, where it is stricter, with **0** resolve and **0** Java events. |
| anonymous exact limit | 401 `SIGN_IN_REQUIRED` at the edge, 0 Java validate events |
| signed-in exact limit | The domain's own code (400 / 428), with exactly 1 identity decision |
| signed-in streamed limit+1 | 413. The gateway refused at equal limits; the edge domain refused after 1 decision where it is stricter. |
| valid area create + read | 200 / 200, stored document equal to the one sent |

The ApiGateway `MapsGatewayFilter.maxBody` limits are greater than or equal to
the edge limits on every route checked, so no body the edge would admit is
refused early.

## Findings outside PR 28 (pre-existing, not introduced or worsened)

- **The ApiGateway forwards a truncated chunked body as complete.** When a
  chunked area body crosses the gateway's 10,000,000-byte limit after earlier
  buffers were already forwarded, the edge receives a cleanly terminated prefix
  and starts processing it.
  - Verified: a valid area document padded with whitespace to 10,000,100 bytes
    passed the edge's `http.MaxBytesReader` and reached `area_revision_write`.
    The gateway then cancelled the request (edge 499) and returned 413 to the
    client.
  - In 6 of 6 trials nothing committed (0 `pr28-trunc` revisions), but nothing
    stops the write from winning that race.
  - With unterminated JSON the edge answers 400 before the gateway's 413. The
    E2E keeps this as a strict known-defect case that fails if it stops
    reproducing.
  - The fix belongs in ApiGateway on `codex/maps-production-integration`.
- **A create right after a cancelled area write was refused.** Two of three
  creates issued immediately after a cancelled area write got 401. Java
  domain authorization reported `domain`/`request`/`refused`, with an example
  request id `e8836bfb750e0a0d774c45af72a1c6be`. The cause is unknown and was
  not investigated here.
- **Environment.** `deploy/compose.production.json` pins ingress to
  `172.30.240.0/24`, which collides with the shared preview stack. The harness
  overrides only its own project's ingress subnet and the gateway's matching
  trusted-proxy range. The first startup failure is retained in the run log.
- **First failures retained.**
  - Sign-in once hit the edge's 2 s Java `session` deadline right after a cold
    start, then passed on rerun.
  - Early client runs had oracle errors that were mine, not the product's:
    - the edge's `{"error":{"code"}}` shape was parsed as flat;
    - a wrong roads path was used;
    - the subject was not provisioned;
    - the non-JSON filler was rejected at byte 1;
    - Python lost early responses to connection resets.

## Counts

No original procedure closed. The counts remain **462/507 scoped**, **123/168
delivery**, **45 open**, and `production_ready` is false.

## Applicable pitfalls

- CP-001: admission before identity is header-only.
- CP-055: mutations were restored from a pre-mutation copy and the original
  image id.
- CP-057: hop-composed assertions.
- CP-058 (new): hop attribution and limits at each hop.
