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

Both residual cases are fixed in the next section, which also replaces this section's renewal mechanism.

## Residual 401s: renewal at every currency check, 25 November 2026

The previous section left two cases: a Java outage between the two decisions answered 401, and a write that waited past
the decision failed. Both are now fixed, by replacing the once-after-upload renewal with renewal where currency is checked.

**Reproduced first** (`harness/probe_residual_401.py`, owned stack `maps-review-gwoverflow`, IdentityService `60793156`,
ApiGateway `fc27ad5`, clean trees). Each trial sends a valid ~200 KB area create.

- `control`: no interference.
- `lockwait`: an owned admin session holds `EXCLUSIVE` on `spatial.actor_authorities` for 1.4 s, so the write's
  actor-row `FOR SHARE` waits past the decision.
- `outage`: a ~2 s upload, with the owned IdentityService container stopped 0.6 s in and restarted afterwards.

| Edge image | control | lockwait | outage | Report SHA-256 |
|---|---|---|---|---|
| `sha256:895e3d01…` (`8efca369d`, before) | 200, 1 commit (3/3) | **404 `NOT_FOUND`, 0 commits (3/3)** | **401 `AUTHENTICATION_REQUIRED`, 0 commits (3/3)** | `ece7f50d…bb84` (`runs/decision-renewal/report-before-fix.json`) |
| `sha256:c0728470…` (first attempt) | 200, 1 (3/3) | **404 `NOT_FOUND`, 0 (3/3)**; no `renew` event | 503, 0 (3/3) | rows retained in `runs/decision-renewal/probe-after-fix.log` |
| `sha256:734a74e8…` (this fix) | 200, 1 (3/3) | **200, 1 commit (3/3)**; edge: `renew relay_recheck completed` | **503, 0 commits (3/3)**; edge: `renew current_authority dependency_unavailable` | `e3d8604d…7e86` (`runs/decision-renewal/report-after-fix.json`) |

The lock-wait case was predicted from source to be 401. The real chain answered **404**: `access.allowed` treats an
expired actor as having no permission, and `denied` reports that as not found. The first attempt renewed at the start of
`access.Store.begin`, before begin's own actor-row lock wait, and so still answered 404. That attempt's report file was
overwritten by the second run. Its per-row results are kept in `probe-after-fix.log`.

**Fix.**

- `access.Current(ctx, p)` (`internal/access/access.go`) returns `p` while its decision is valid. Otherwise it takes one
  fresh decision through the optional `access.Renewer`.
  - The renewal must keep the same issuer and subject, must not lose MFA, and must be unexpired. Any of those failing is
    `ErrUnauthenticated`.
  - A principal that cannot renew is `ErrUnauthenticated`. The renewer's own error is returned unchanged, so an
    unreachable Java stays `ErrUnavailable` (503).
- **Java principal** (`internal/identity/principal.go`).
  - `Principal.Renew` runs `currentRelay` for the same relay and session.
  - The renewed decision is shared by every copy of the principal, and a still-valid renewal is reused.
  - It is not charged to the actor quota again.
  - At most four renewals are allowed per decision; a fifth is `ErrUnavailable` (a Maps looping fault, not an ended
    session).
  - `Resolve` returns the latest decision, and `AuthorizeMutation` renews too.
- **Transaction stores.**
  - `access.Store.begin` renews before and after its actor-row read. `authorize`, `pageWhere` and `commit` renew.
  - `releases` and `catalogue` begin and commit renew in the same way.
- **Other currency checks** now go through `Current`:
  - area overlay and `SavedHandler`;
  - delivery person jobs, and the initiator at delegated-job commit;
  - graph-upgrade `List`;
  - map admission;
  - relations, both up front and in the pre-commit check (now `func(context.Context) error`). Relations maps
    `ErrUnauthenticated` to 401 and everything else to 503.
- **Removed:** the previous section's mechanism.
  - Body-read counting in `wrap`, and `renewAfterUpload`.
  - The eight domain post-upload re-resolves, reverted to `48e989682`.
  - The `internal/edge/post_upload_identity_test.go` source check.
  - Renewal at the check covers the upload case: the slow-upload probe still passes on this image
    (`runs/decision-renewal/slow-upload-report.json`, `f106aa05…3a31`: fast and slow both 200 with 1 commit, 3/3).
- **Kept as job-lifetime bindings,** not currency checks: catalogue job `identity_expires`, delivery `enqueue`, and
  graph-upgrade `delegated_until`.

**Tests**, each separate from existing coverage for the reason given.

- `TestCurrentRenewsOnlyAnExpiredDecisionForTheSameActor` (`internal/access/current_test.go`) covers the policy rows
  directly: renewal down, ended, nil, other subject or issuer, lost MFA, and still expired.
- `TestDecisionExpiryIsCheckedOnlyThroughCurrent` is a Go AST check over `internal/` and `cmd/`. Binding a principal's
  expiry from `Authority()`, or comparing a transaction actor's `a.expires`, fails it, except at the named binding sites.
  Each site in that list must still exist.
- `TestAllowedRunsOnARenewedActor` checks two things:
  - every `allowed` caller renews first in the same function;
  - `begin` renews after its last database read.
  The second check was added because the first passes even when the wait is inside `begin`.
- `TestJavaDecisionRenewsThroughAccessCurrent` (`internal/identity/java_test.go`) replaces the upload-renewal test. It
  covers four cases:
  - a valid decision is reused;
  - an expired one is renewed once, with one quota charge, shared by copies and by `Resolve`;
  - an ended session is 401;
  - an unreachable Java is `ErrUnavailable`.
- `TestJavaGuardComposesSavedAreaTransportWithoutHeaderAuthority` changes as follows:
  - fast mutations take one decision again;
  - the slow create renews once;
  - a new case stops Java during the upload and expects 503 with nothing written;
  - the fake repository now checks decisions through `Current`, as `access.Store` does.
- The relations native contract checks both mappings: 401 for an ended session and 503 for an unreachable authority.

**Seen to fail** (`harness/mutate_decision_renewal.py`, `runs/decision-renewal/mutations.jsonl`). Each mutation went red,
and each file was restored and compared by SHA-256.

- M1: a raw expiry check in `SavedHandler`.
- M2: a raw expiry check in `access` `commit`.
- M3: an outage reported as a sign-in.
- M4: no renewal in `Current`.
- M5: `begin` without its renewal after the actor read.

The first full set, run before M5's fix, is in `mutations-attempt1.jsonl`.

**Gates.** Preflight: the access layer is shared, so this ran the full module unit run, the native suites of every store
whose transaction checks changed, the real-chain probes and the E2E. About 25 minutes were expected.

- `go test -race ./...`:
  - **First run:** 79 ok and 2 failed (`runs/decision-renewal/go-test-race-attempt1.log`). The failures were
    `TestAreaAbuseBeforeNativeWorkOverHTTP` (client timeouts on area-editor validate/import) and
    `TestNativeDiskMonitorAndSafeErrors`. Neither touches the changed paths. Both passed when run alone
    (`retry-areas-abuse.log`, `retry-enginejobs.log`), so I classed them as host load.
  - **Final run** (with `-p 4`, after the `begin` change): 81 of 81 ok (`go-test-race.log`).
- `go vet ./...` and `go vet -tags integration ./...` passed; the first integration vet caught the relations native test's
  old predicate type.
- `make contracts-test` and `make contracts-check` passed.
- **Native PostgreSQL suites** (`runs/decision-renewal/native-summary.txt`):
  - area revisions (`evidence/P08/revision-runs/20261125T072140.984879Z`, final), delivery
    (`evidence/P05/delivery-runs/20261125T072240.302041Z`, final) and graph upgrade
    (`evidence/P13/rebinding-native/20261125T072352.787384Z`, final) passed on the final code;
  - releases (`evidence/P13/releases-native/20261125T070152.791325Z`) and catalogue
    (`evidence/P12/catalogue-native/20261125T070300.072636Z`) passed. Neither calls `access.begin`.
  - Relations failed on attempt 1, before any test, because this worktree had no `.tools/topology-oracle`. I symlinked
    the main checkout's environment, and it passed (`evidence/P07/relations-runs/20261125T070724.337298Z`).
- The owned Compose E2E passed 34/34 on `sha256:734a74e8…` (`runs/decision-renewal/e2e-report.json`, `0de3e7b3…275e`).
- `harness/stack.py down` left 0 containers, volumes and images. The temporary before-fix build worktree was removed.

**Remaining.**

- A request is still bounded by `javaOperationLimit` = 3 s, and its upload by the 2 s read deadline. Neither changed.
- A request that renews more than four times gets 503.
- No original procedure closed.

## Upload and processing limits: progress-based, 25 November 2026

The previous section left three fixed limits:

- ApiGateway ended every upload after 2 s;
- the edge gave a whole request, upload included, `javaOperationLimit` = 3 s;
- a request could renew its decision at most four times.

Area routes accept 10,000,000-byte bodies, so a valid 10 MB save needed about 40 Mbit/s. The user chose the
progress-based rule: refuse only after 2 s with no bytes, or below an average of 128 KiB/s; start processing budgets
after the body; take identity slots after the upload, with a separate cap on concurrent uploads.

**Real chain** (`harness/probe_progress_upload.py`, owned stack `maps-review-gwoverflow`, IdentityService `60793156`,
clean trees). Each row is a valid area create padded with JSON whitespace:

| Run | 6 MB unthrottled | 6 MB at 1 MB/s | 600 KB at 200 KB/s | 200 KB at 20 KB/s | Report SHA-256 |
|---|---|---|---|---|---|
| Before: ApiGateway `fc27ad5`, edge `6737b1789` | 200, 1 commit (2/2) | **408 / 499 at about 2.5 s, 0 commits (2/2)** | **408 at about 2.9 s, 0 (2/2)** | 408 / 499, 0 (2/2) | `15dca9c9…a58a` (`before-report.json`) |
| Attempt 1: ApiGateway `c7bc7f7`, edge with upload rule only | 200, 1 (2/2) | **504 `AREA_TIMEOUT` at 3.8 s, 0 (2/2)** | 200, 1 (2/2) | 408 `UPLOAD_TIMEOUT`, 0 (2/2) | `6eb48a68…6e95` (`after-attempt1-report.json`) |
| Attempt 2: plus domain processing budgets | 200, 1 (3/3) | 200, 1 (3/3) | 200, 1 (3/3) | 408, 0 (3/3) | `842234a6…db0e` (`after-attempt2-report.json`) |
| **Final code** (edge `sha256:44866ace…`) | 200, 1 (3/3) | **200, 1 commit (3/3), about 5.8 s** | 200, 1 (3/3) | 408 `UPLOAD_TIMEOUT`, 0 (3/3) | `824e5c99…cce7` (`after-report.json`) |

The trickle's client elapsed time (about 9.8 s) is curl finishing its own upload. The gateway refuses first: the edge
has no event for those rows. In the before run, the 499 rows were the edge seeing the body cut by the gateway.

**Attempt 1 found a third fixed limit.** The new `upload` event attributed the 504: `upload body/aborted` at 3.3 s,
then `area_mutation request_body_read deadline_exceeded`. Six body-reading handlers took their own
`context.WithTimeout(r.Context(), 2–5 s)` before reading the body:

- areas saved, replace and repair;
- areapublication;
- savedroutes writes;
- the routinggraph transport.

An AST pass over every request-context timeout found them. Three other sites take the timeout after the read, or
read no body, and are unchanged.

**Change** (edge):

- `internal/identity/java_upload.go`, `progressBody`:
  - 2 s without bytes (`uploadIdle`) or an average below 128 KiB/s (`uploadFloor`) gives 408
    `{"code":"UPLOAD_TIMEOUT"}`, claimed by the edge, so a later domain write is dropped.
  - During the upload, a request holds one of 32 upload slots (`maxUploads`; 429 when they are full), not an
    identity slot. At the end of the body it rejoins identity admission within 500 ms, or gets 429.
- `httpapi.MovingDeadline` (`internal/platform/httpapi/deadline.go`) is the request deadline. `JavaAdapter.wrap` starts
  `javaOperationLimit` at the end of the body. A body never read to its end is bounded by `uploadBackstop`
  (the slowest valid 10 MB upload) plus 3 s.
- `httpapi.ProcessingBudget` replaces the six domain timeouts. Each budget starts at the body's first read error
  (io.EOF included) or Close, and from now for a bodyless request.
- Renewal is spaced, not capped: each renewal waits until 250 ms (`renewalSpacing`) after the previous Java check. The
  request deadline bounds the total.
- A new diagnostic, `maps_identity operation=upload`, records `body/completed|too_slow|aborted`,
  `admission/overloaded` and `identity_rejoin/overloaded` (TELEMETRY).

**Change** (ApiGateway `c7bc7f7`, [PR #4](https://github.com/parthu-reddy/ApiGateway/pull/4), not merged):

- the same progress rule;
- `gateway.maps.concurrent-uploads`, which gives 429;
- every route sets `response-timeout: -1`, because Spring Cloud Gateway 4.1.4 counts the upload against it;
- the route's budget moves to `maps.processing-timeout`, started at the end of the body (504 `UPSTREAM_TIMEOUT`).

**Defects found by the gates, and fixed:**

- First full `-race` run: `requestDeadline` stored its timer after `time.AfterFunc` could already fire.
- Second full run, after moving the deadline to `httpapi`:
  - a dropped connection answered 400, not 499, because the parent's cancellation reached the deadline only through
    `context.AfterFunc`'s goroutine;
  - `Deadline()` hid the parent's deadline.
  - Existing area tests caught both (`TestAreaBodyReadFailuresAreNotLabelledAsTheWrite`,
    `TestSavedTransportBoundsConcurrentPrivateWorkAndRetainsParentDeadline`, `TestPublicationBodyReadFailureIsNotLabelledAsTheWrite`).
  - Both runs are kept (`go-test-race-attempt1.log`; the second run's failures are in this section).
- The timer-store mutation went green after the deadline test gained a `Deadline()` assertion, because that assertion
  takes the same lock before the timer fires. A `Done`-only case restored the guard.

**Seen to fail** (`harness/mutate_progress_upload.py`, `runs/progress-upload/mutations.jsonl`, `bb6bc8fa…7d4f`). All 16
went red and were restored by SHA-256:

| Mutation | What it reintroduces | Caught by |
|---|---|---|
| E1 | the upload keeps its identity slot | `TestJavaUploadIsBoundedByProgressNotByATotal` |
| E2 | processing timed from the request start | `TestJavaUploadIsBoundedByProgressNotByATotal` |
| E3 | no upload floor | `TestJavaUploadIsBoundedByProgressNotByATotal` |
| E4 | the old 4-renewal cap, exactly | `TestJavaRenewalIsSpacedNotCapped` |
| E5 | a domain write after the edge refusal | `TestJavaUploadIsBoundedByProgressNotByATotal` |
| E6 | no `upload` event | the upload event assertions |
| E7 | unlocked timer store | `-race` |
| E8 | a domain fixed timeout | `TestNoHandlerTimesItsUploadWithAFixedTimeout` |
| E9 | the budget timed from the request start | `TestProcessingBudgetRunsFromTheEndOfTheBody` |
| E10 | parent cancellation seen only asynchronously | `TestMovingDeadlineStartsOnce`, area body-read test |
| E11 | the parent deadline hidden | `TestMovingDeadlineStartsOnce`, saved transport test |
| G1–G5 | the gateway's fixed 2 s, no floor, budget from the start, no upload cap, response-timeout 3000 | gateway tests |

Earlier attempts are kept:

- `mutations-attempt1.jsonl`: the first E4 was not faithful and stayed green;
- `mutations-attempt2.jsonl`: E1–E9 and G1–G5, before the deadline fixes;
- `mutations-attempt3.jsonl`: E7 stayed green, as described above.

**Gates on the final code:**

- `go test -race -count=1 -p 4 ./...`: 81 of 81 ok (`go-test-race.log`, `ded831b4…fcae`).
- `go vet ./...` and `go vet -tags integration ./...` passed.
- `make contracts-test` and `make contracts-check` passed.
- ApiGateway `mvn -o test`: 147/147.
- On the owned stack with the final edge:
  - the body-admission E2E passed 34/34 (`e2e-report.json`, `ed8fe070…ae84`);
  - `probe_residual_401.py`: control 200, lockwait 200, outage 503, each 3/3 (`3df8daba…3e14`);
  - `probe_decision_lifetime.py`: fast and slow both 200, 3/3 (`5382e5d3…5f48`).
  - Each probe was also run on attempt 2, with the same results (the `*-attempt1.json` files).
- `harness/stack.py down` left 0 containers and volumes, and the extra edge image tags were removed.
- **Native suites** (`native-summary.txt`):
  - area revisions (`evidence/P08/revision-runs/20261125T092813.987228Z`), delivery
    (`evidence/P05/delivery-runs/20261125T092935.711146Z`) and routing graph
    (`evidence/P09/graph-runs/20261125T093252.628769Z`) passed. The routing graph needed a second attempt after linking
    the main checkout's `.tools/pyosmium`.
  - **Area saved: not passed.** Its Go native tests passed (`TestNativeAreas`, `TestNativeAreaGeometry`), but the
    browser stage could not start in this worktree.
  - **Directions: not run to a test.**
  - Both suites read chains of untracked historical receipts from the main checkout (`evidence/P02`, `P06`, `P09`,
    `.tools/P09/profiles`). Linking one exposed the next, so I stopped after three attempts and removed the links.
  - Saved-route writes stay covered by the `savedroutes` unit tests and the E2E saved-route cases.
  - These two suites are environment-blocked, not passed.

**Remaining.**

- The area-saved browser stage and the directions suite need a run from a checkout with the historical receipts.
- The upload cap and floor are per edge and per gateway replica. They are not measured under real client mixes.
- No original procedure closed.

## Counts

No original procedure closed. Counts are unchanged.

## Applicable pitfalls

- CP-060 (new): bound a client-paced upload by progress, start processing budgets after it at every layer that owns a
  timer (hops and domain handlers), keep a custom context's parent semantics, and re-run a mutation after any change to
  its test.

- CP-059 (recurrence, entry updated): renew a short decision where currency is checked and keep its error class; renew
  after the last wait that precedes a policy check; predict a status from the real chain (source predicted 401, the probe
  showed 404).
- CP-058 (recurrence, entry updated): attribute each refusal to its hop, send the headers a route checks before
  its body read, and confirm where a log stage is assigned before reading it as progress.
- CP-055: the gateway mutation was restored from a pre-mutation copy, and `git status` was checked afterwards.
- CP-001: admission before identity stays header-only. This was unaffected and passes in the E2E. The renewal reads
  nothing before identity: the domains still read the body after the first decision.
- CP-059 (new): take a short-lived authority decision after client-paced work. It also records that `domain`/`refused` is
  the edge's summary, not Java's answer.

Gateway fixture extracts, with the full-log SHA-256 prefixes, are in `runs/gateway-fixture-summary.txt`.
