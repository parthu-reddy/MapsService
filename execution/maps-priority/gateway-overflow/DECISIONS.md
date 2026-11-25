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

## Remaining (not done here)

- **401 after a cancelled write.** The PR 28 record also reported creates refused with 401 right after a cancelled
  area write. It was not investigated here. In this run's valid create after the overflow cases, the create succeeded.

## Counts

No original procedure closed. Counts are unchanged.

## Applicable pitfalls

- CP-058 (recurrence, entry updated): attribute each refusal to its hop, send the headers a route checks before
  its body read, and confirm where a log stage is assigned before reading it as progress.
- CP-055: the gateway mutation was restored from a pre-mutation copy, and `git status` was checked afterwards.
- CP-001: admission before identity stays header-only. This was unaffected and passes in the E2E.

Gateway fixture extracts, with the full-log SHA-256 prefixes, are in `runs/gateway-fixture-summary.txt`.
