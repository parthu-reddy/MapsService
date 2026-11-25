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

## Remaining (not done here)

- **Edge telemetry.** The edge logs a cancelled body read under `area_revision_write`, so logs cannot tell a read
  cancel from a write cancel. A distinct body-read stage in `internal/areas/saved_http.go` (and in its siblings, if they
  share the pattern) would close the gap. This is a MapsService change and is not made here.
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
