# Streamed body overflow at the ApiGateway: 25 November 2026

This record follows up the [PR 28 review finding](../pr-28-review/DECISIONS.md), which is left unchanged. That finding said
ApiGateway forwards a chunked body that crosses `MapsGatewayFilter.maxBody` to the Go edge as a cleanly terminated prefix.

**Result: that diagnosis was wrong. The gateway already aborts the upstream on overflow, so no Java production change was
needed.** The E2E's 400 came from a harness oracle error. The fix is a guard test,
[ApiGateway PR #4](https://github.com/parthu-reddy/ApiGateway/pull/4) (`fc27ad5`), plus the corrected harness in `harness/`.

## What was verified, and how

1. **reactor-netty 1.1.19 source** (read from the sources jar).
   - When the request body publisher errors, `HttpClientOperations.onOutboundError` marks the connection non-persistent
     and calls `terminate()`.
   - `DefaultPooledConnectionProvider` then closes the channel on `DISCONNECTING`.
   - The terminating chunk (`LastHttpContent.EMPTY_LAST_CONTENT`) is written only in `onOutboundComplete`.
   - `HttpClientConnect.onUncaughtException` errors the response sink with `BodyRefused`, and the filter turns that
     into 413.
2. **Go 1.27.3 source** (`net/http/internal/chunked.go`). A chunked stream cut without its terminating chunk returns
   `io.ErrUnexpectedEOF`. The edge's `io.ReadAll(http.MaxBytesReader(...))` in `internal/areas/saved_http.go` therefore
   fails rather than returning a prefix.
3. **Gateway fixture** (the packaged maps profile with a real mTLS edge listener, reading the body to EOF).
   - The upstream saw an aborted stream after 9,994,729 bytes in 3 of 3 trials.
   - The client got the gateway's 413 each time.
   - Mutating the filter to complete the body stream instead of erroring it made the edge see `terminated:9994729`,
     and the test went red.
4. **Owned Compose stack** (`maps-review-gwoverflow`): Caddy → ApiGateway `28d3a6e` → Go edge `1181502` →
   IdentityService `6079315`.
   - The unchanged PR 28 harness reproduced the known case: 400 `MALFORMED_REQUEST`, answered by the edge.
   - The edge logged validate and resolve, then 400, after 99 ms. The gateway logged no `BodyRefused` for that request.
   - `saved_http.go` returns `MALFORMED_REQUEST` when `Idempotency-Key` does not match `keyPattern`. That check happens
     before the body is read, and `Client.body()` sends no key. The request never got to the gateway's limit, and the
     gateway correctly relayed an upstream answer that arrived first.
5. **Probe with a valid key** (`harness/probe_streamed_area.py`, log `runs/probe-old-gateway.log`).
   - Exact limit, 10,000,000 bytes: 200, with 1 revision committed.
   - 3 × 10,000,100-byte whitespace-padded valid documents and 3 × 10,000,001-byte unterminated JSON: every one got the
     gateway's 413 `PAYLOAD_TOO_LARGE`, and 0 revisions were committed.
   - The edge logged `dependency_failed stage=area_revision_write error_kind=context_canceled` and 499 after
     0.23–0.29 s.
6. **Why the PR 28 record misread it.** `stage = httpapi.AreaRevisionWrite` is assigned at `saved_http.go:245`, before
   the body read at line 288. A cancelled read is therefore logged under the write stage. "Reached
   `area_revision_write`" never showed that `MaxBytesReader` succeeded. The timing is consistent with a cancelled read:
   0.22 s, against 0.45 s for the exact-limit read-and-decode.

## Corrected harness (`harness/`)

The harness is copied from `pr-28-review/harness` and adapted:

- worktree `MapsService-gw-overflow`, project `maps-review-gwoverflow`;
- ingress `172.30.242.0/24`, Java workspace `gw-overflow-e2e-java`;
- area body cases send a valid `Idempotency-Key` (`required_headers`);
- `KNOWN_GATEWAY_DEFECTS` and its handling are removed.

| Run | Result | Report SHA-256 |
|---|---|---|
| Unchanged oracle, old gateway | 34/34, with the area streamed overflow listed as a known defect (edge 400) | `703b654f…4aba` (`runs/e2e-report-old-gateway.json`) |
| Corrected oracle | 34/34. The area streamed overflow is 413 `PAYLOAD_TOO_LARGE` answered by the gateway. The exact limit is 400 from the domain after one identity decision. A valid create and read return 200/200. | `df045e43…43c8` (`runs/e2e-report-fixed-oracle.json`) |

The gateway image was not rebuilt for the corrected run, because PR #4 changes only a test.

## Edge body-read stage: fixed, 25 November 2026

**Every site enumerated.** All `DependencyFailure` callers that read a body were found with `git grep` across
`internal/`. Routes decoding through `httpapi.DecodeObject`/`DecodeObjectLimit`/`BoundBody` answer read errors
themselves (400/413) and never emit a dependency diagnostic, so they cannot mislabel. Exactly four raw
`io.ReadAll(http.MaxBytesReader(...))` sites reported a failed read under a write stage:

- `internal/areas/saved_http.go` (create, archive, restore, and repair through the saved route);
- `internal/areas/replace_http.go`;
- `internal/areas/repair_http.go`;
- `internal/areapublication/http.go` (publish and withdraw).

**Change.**

- New `httpapi.AreaRequestBodyRead` stage, logged as operation `area_mutation`, stage `request_body_read`. Each of
  the four sites switches to it on a read error, and the write stage stays for everything after the read.
- The replace and repair handlers now hold a `stage` variable instead of a hardcoded write stage.
- **Repair bug found by the new test and fixed.** A stream cut while the client was still connected returned 503
  `AREA_UNAVAILABLE` and logged `dependency_error`. It now returns the client's 400 `MALFORMED_REQUEST` with no
  dependency diagnostic, as saved and replace already did.

**Tests.**

- `TestAreaBodyReadFailuresAreNotLabelledAsTheWrite` (`internal/areas/body_read_http_test.go`) covers saved create,
  saved archive, replacement and repair. Each handler is tested with a dropped connection (499 and exactly one
  `request_body_read/context_canceled`) and with a cut stream (400 and no diagnostic). A write-failure control
  expects 504 and `area_revision_write/deadline_exceeded`.
- `TestPublicationBodyReadFailureIsNotLabelledAsTheWrite` covers publish and withdraw.
- The `telemetry_test.go` stage-list contract now includes the new stage.
- These are separate from the status tables because they assert the diagnostic stage contract, which those tables
  do not check.

**Red → green.** Logs are in `runs/body-read-stage/`.

- On the unchanged code, every dropped-connection case logged `area_revision_write/context_canceled` (publication:
  `area_publication_write`). Repair with a cut stream gave 503 with `dependency_error`.
- With the fix: 9/9 subtests pass, plus the publication test.
- Mutation M1 (setting the read stage before the read, so it stays for the write) turned the control red with
  `request_body_read/deadline_exceeded`. It was restored from a pre-mutation copy.

**Gates.**

- `go test -race` passed for areas, areapublication, platform/httpapi, edge, identity and `cmd/...`.
- `go vet ./internal/... ./cmd/...` and `go vet -tags integration` passed for areas and areapublication.
- `make contracts-test` and `make contracts-check` passed.
- Native regression `scripts/arearevisions/probe.py` (owned disposable PostGIS, run
  `evidence/P08/revision-runs/20261125T024652.990250Z`) returned `passed_area_revisions`. It covered
  TestNativeAreas, TestNativeAreaGeometry, TestNativeAreaRevisions (whose lock-timeout case still asserts
  `area_revision_write` for a genuine write failure) and TestNativeAreaPublication, with 0 owned containers left.
  The first attempt failed before running anything because the worktree lacked `.tools/go`; that log is retained as
  `native-arearevisions-attempt1-missing-toolchain.log`.
- I did not rerun the Compose E2E. The change only relabels a diagnostic and corrects one repair status, and the
  unit and native tests cover both directly.

## 401 after a "cancelled area write": root-caused and fixed, 25 November 2026

The PR 28 record reported that two of three creates sent straight after a cancelled area write got 401, with Java
"domain authorization" reporting `domain`/`request`/`refused` (example `e8836bfb750e0a0d774c45af72a1c6be`). **Both parts of
that reading were wrong.** The cancelled write was unrelated, and Java did not refuse anything.

**What the retained logs show.** These come from the PR 28 session transcript, as captured at the time.

- Request `e8836bfb…`, the mutant E2E's final valid create, logged `validate response completed` and
  `resolve actor_admission completed`. Then, 872 ms after the request started, it logged `domain request refused` and
  `request_completed status=401 code=OTHER_ERROR`.
- The trunc probe's exact-limit 10,000,000-byte chunked create got `401 AUTHENTICATION_REQUIRED`.
- `domain`/`request`/`refused` is the edge's own summary for any response of 400 or above
  (`internal/identity/java_relay.go`, the `wrap` deferred diagnostic). It is not a Java answer.

**Cause, read in source.**

- Java's current-session decision is valid for at most 1 s. IdentityService enforces this with
  `MapsIdentityProperties.decisionLifetime` ≤ 1 s; the edge enforces it with `decisionLimit` = 1 s.
- The edge subtracts `clockSkew` = 250 ms (`java_client.go`), so a principal expires about 750 ms after Java's check.
- Body domains resolved identity before reading the body and wrote with that principal.
- `access.Store.begin` and `commit` (and `SavedHandler`'s own pre-write check) return `ErrUnauthenticated` for an expired
  principal, and the domains map that to 401. I enumerated every `ErrUnauthenticated` return on the area write path. For a
  resolved, provisioned subject, the expiry checks are the only 401 source; the rest require an empty subject.
- So any create whose upload, decode or wait after Resolve exceeded about 750 ms was told to sign in again. A large or slow
  upload is enough, and so is a busy edge after the 10 MB cases.
- The 5-minute idle limit was checked as an alternative cause and is not it: that run lasted about 26 s.

**Reproduced with the controlling variable.** The probe is `harness/probe_decision_lifetime.py`, run on the owned stack
`maps-review-gwoverflow`. Each trial sends one valid ~200 KB area create, chunked, with a valid key: once unthrottled, and
once with `curl --limit-rate 100K` (about 2 s).

| Edge image | Fast | Slow (~2 s) | Report SHA-256 |
|---|---|---|---|
| `sha256:327c2713…` (unchanged `48e989682`) | 200, 1 commit (3/3) | **401 `AUTHENTICATION_REQUIRED`, 0 commits (3/3)**; edge: resolve completed → domain refused → 401 `OTHER_ERROR`, the same signature as `e8836bfb…` | `ef570a8d…da58` (`runs/decision-lifetime/report-before-fix.json`) |
| `sha256:41b6a9f2…` (this fix) | 200, 1 commit (3/3) | **200, 1 commit (3/3)**; edge: resolve → `renew relay_recheck completed` → 200 | `d5a2054a…c045` (`runs/decision-lifetime/report-after-fix.json`) |

**Fix.**

- **Identity boundary** (`internal/identity/java_relay.go`).
  - `wrap` counts reads of the request body.
  - `Resolve` still takes one decision per request. When the body has been read since that decision, the first `Resolve`
    afterwards takes one fresh decision for the same relay (`currentRelay`). That decision must name the same subject and
    session.
  - The renewal happens once per request. It is not charged to the actor quota, and Origin/CSRF stay bound to the first
    decision.
  - If the session ended during the upload, the request fails closed.
  - The decision lifetime and revocation latency are unchanged. Diagnostics record the renewal as operation `renew`
    (`docs/development/TELEMETRY.md`).
- **Domains.** Every Java-guarded body domain now takes the identity for its write after the body read. The production
  domains are areas `SavedHandler` (after the decode, just before the write), metadata, savedroutes, roads and delivery
  grants. Areas replace, repair and publication are test-wired only and received the same change. In metadata, reads
  resolve up front and mutations resolve once after the body, so the existing one-identity-per-request matrix still
  holds.
  - Relations (`current(r)` after the decode) and routing controls (resolve after `BoundBody`) already did this.
  - A full listing of body readers found no other Java-guarded writer.

**Tests**, each separate from existing coverage for the reason given.

- `TestJavaResolveRenewsOnceAfterTheBodyUpload` (`internal/identity/java_test.go`) covers the renewal contract.
  - With no body read, one decision is taken.
  - A 1.1 s upload gets exactly one fresh, unexpired decision for the same subject, charged to the quota once, and is
    not renewed again after a second read.
  - A session ended during the upload is refused.
- `TestJavaGuardComposesSavedAreaTransportWithoutHeaderAuthority` extends the existing Java-over-mTLS saved-area
  composition.
  - Its assertion now expects exactly two decisions per mutation.
  - A new case uploads a valid create over 1.1 s and expects 200.
  - The fake `Create` now refuses an expired principal, as `access.Store.commit` does.
- `TestBodyDomainsResolveIdentityAfterTheUpload` (`internal/edge/post_upload_identity_test.go`) is a Go AST check over the
  ten body-domain files. Every body read must be followed by an identity resolve in the same function, or be wrapped by a
  helper that resolves.
  - It exists because the savedroutes, roads and delivery write paths have only native DB tests, and no unit fake can
  record which identity a write received.
  - Its first run flagged routing controls. The checker was wrong there: the flagged read was a re-decode of a body
  already buffered before a resolve. I refined the rule, and the production code is unchanged.

**Seen to fail.** The logs are in `runs/decision-lifetime/`.

- M2 removed the renewal in `Resolve`. The slow-upload and session-ended subtests and the composition test went red.
- M3 removed the saved-area post-upload resolve, and the composition test went red.
- M4 removed each of the eight domain re-resolves in turn, and the source check went red naming that file 8 of 8 times.
- Every file was restored from a pre-mutation copy and compared byte for byte (CP-055).

**Gates** (preflight: the affected packages and their importers, the native suites owning each changed write domain, and
the real-chain probe plus E2E on the already-running owned stack; about 10 minutes expected).

- `go test -race` passed for identity, areas, areapublication, metadata, savedroutes, roads, delivery, relations,
  routingcontrols, edge, platform/httpapi and `cmd/...` (32 packages).
- `go vet ./internal/... ./cmd/...` passed, as did `go vet -tags integration` for the changed packages.
- `make contracts-test` and `make contracts-check` passed.
- Native PostgreSQL suites:
  - `scripts/arearevisions/probe.py` returned `passed_area_revisions` (`evidence/P08/revision-runs/20261125T045423.691611Z`).
  - `scripts/implementation/probe_metadata.py` returned `passed_metadata_contracts` (`evidence/P10/contract-runs/20261125T045511.321287Z`).
  - `scripts/implementation/probe_saved_routes.py` returned `passed_saved_routes`
    (`evidence/P10/saved-route-runs/20261125T045533.187169Z`). Its `TestNativeSavedRoutes` drives the real HTTP `Handler`;
    17 subtests passed.
  - `scripts/implementation/probe_roads.py` returned `passed_road_bindings`
    (`evidence/P10/road-runs/20261125T045604.628042Z`), including `TestNativeRoads/SelectionHTTPAuthorityPinsExactScopeAndStrictWire`,
    which drives the changed road HTTP handler.
  - The native probes left 0 owned containers.
- Metadata's and area revisions' native suites test domain methods, not the HTTP handlers changed here. Unit tests and the
  source check cover those handlers.
- The corrected Compose E2E on the fixed edge passed 34/34 (`317e6537…b554`, `runs/decision-lifetime/e2e-report-after-fix.json`).

**Residual, recorded rather than fixed.**

- If Java becomes unavailable between the two decisions, the domains' `resolve` closures return nil and the client gets
  401, not 503.
- A write that itself takes longer than about 750 ms after the fresh decision (for example, waiting on a lock up to
  `lock_timeout` = 3 s) still fails closed with 401.
- Both are consequences of the one-second decision and the shared `ErrUnauthenticated` mapping across about 38 domain
  files. Changing them would change status semantics across every domain, beyond this fix.

The PR 28 record is left unchanged; this section supersedes its "create right after a cancelled area write" finding.

## Counts

No original procedure closed. Counts are unchanged.

## Applicable pitfalls

- CP-058 (recurrence, entry updated): attribute each refusal to its hop, send the headers a route checks before
  its body read, and confirm where a log stage is assigned before reading it as progress.
- CP-055: the gateway mutation was restored from a pre-mutation copy, and `git status` was checked afterwards.
- CP-001: admission before identity stays header-only. This was unaffected and passes in the E2E. The renewal reads
  nothing before identity: the domains still read the body after the first decision.
- CP-059 (new): take a short-lived authority decision after client-paced work. It also records that `domain`/`refused` is
  the edge's summary, not Java's answer.

Gateway fixture extracts, with the full-log SHA-256 prefixes, are in `runs/gateway-fixture-summary.txt`.
