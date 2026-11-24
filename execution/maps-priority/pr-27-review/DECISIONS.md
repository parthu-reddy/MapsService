# PR 27 review — 24 November 2026

Reviewed head `5012defa4a504a94f1ad742aaa1f93dcb202db9e` against upstream
`main` `05a0854d6ccce1f8628748e8ae4c2d1fb7fd3025`. The submitted
[engineering record](../20261124-request-policy-engineering/HANDOFF.md) stays
byte-for-byte as submitted. Its `FILES.sha256` seal still holds. This file
records what the review found and changed.

## Finding: the submitted admission read bodies before identity

The submitted `AdmitEditorBody` / `AdmitSavedBody` called `httpapi.BoundBody`,
which reads the whole body into memory (and gzip-expands editor bodies) before
`JavaAdapter.Resolve`. A probe test at the submitted head, using the existing
`adapterFixture` and a byte-counting body, observed:

| Ordering | Anonymous 10,000,000-byte editor POST |
|---|---|
| `main` (no admission) | 401, **0** body bytes read, no Java call (cookie stage) |
| Submitted PR 27 | 401, **10,000,000** body bytes read first |

Reading the source also shows that this read ran before the per-handler
concurrency permits. On `main`, those permits bounded body reads: `EditorHandler`
has `slots` capacity 2, and `SavedHandler` has `slots` capacity 2. Before the PR
only signed-in requests reached a body read. After it, the only bound was the
identity admission budget (`admitted`, capacity 64). That allowed about
64 × 10 MB raw (plus the same again after gzip expansion) of buffering from
clients that had not signed in.

## Decision: header-only pre-authority admission (user choice)

- `internal/areas/admission.go`: before identity, admission refuses a declared
  `Content-Length` above `RequestBytes` (413 `PAYLOAD_TOO_LARGE`) and a
  saved-area `Content-Encoding` (415). It never reads the body.
- Overflow that headers cannot reveal (a body without `Content-Length`, or gzip
  expansion) is refused by the existing domain handlers. That refusal happens
  after one authority decision, inside their 2-slot permits, and before any
  parsing (`http.MaxBytesReader` in `EditorHandler` and `SavedHandler`, then
  `Decode`/`DecodeImport` expanded caps).
- `internal/identity/java_relay.go`: the doc comment now states that the
  admission callback must not read the body.
- Trade-off accepted: a streamed overflow from a signed-in session costs one
  Java decision before its 413. Requiring `Content-Length` was the alternative
  and was not chosen.

## Tests

`TestJavaGuardAreaBodyAdmissionPrecedesAuthority` is replaced by two tests in
`internal/identity/java_area_contract_test.go`:

- `TestJavaGuardAreaAdmissionIsHeaderOnlyBeforeAuthority` (11 cases). Every
  refusal before the domain handler consumed 0 body bytes. Admitted bodies
  reach the handler unread and byte-identical, with their encoding header kept.
  Anonymous within-limit and streamed-overflow requests return 401 with 0 bytes
  read and no Java call. Declared overflow returns 413 with no Java call. The
  saved gzip 415 is unchanged.
- `TestJavaGuardAreaBodyOverflowRefusedByHandlerBeforeParsing` (6 cases). Real
  `EditorHandler` and `SavedHandler` run behind the production guard. A raw
  streamed body 1 MiB over the limit and a gzip body that expands past the
  limit each return 413 after exactly one Java decision, with at most
  `limit+1` wire bytes consumed. Raw, streamed and gzip documents at exactly
  the limit parse without truncation: with a nil validator, a document that
  fully decoded reaches `VALIDATION_UNAVAILABLE`.

Each guard was seen to fail before it was trusted:

| Reintroduced defect | Result |
|---|---|
| Submitted buffering admission restored | 6 subtests fail (e.g. "refusal before the domain handler consumed 10000000 body bytes") |
| Admission callback not called by the guard | 5 subtests fail (declared overflow 204/1/1, saved gzip 204) |
| `EditorHandler` `MaxBytesReader` removed | streamed overflow fails: 11,048,576 bytes consumed vs bound 10,000,001 |
| `SavedHandler` `MaxBytesReader` removed | saved streamed overflow fails: read=11,048,576 |

The first version of the streamed-overflow cases used a body only one byte over
the limit and stayed green with the editor cap removed. The body was enlarged
to `limit + 1 MiB`, and the cap removal then failed as recorded above.

## Gates on the reviewed fix (pinned `go1.27.3 darwin/arm64`)

| Gate | Result |
|---|---|
| `go test -race -count=1 ./internal/identity/ ./internal/areas/ ./internal/edge/ ./internal/platform/httpapi/` | all 4 ok |
| `go vet ./internal/identity/ ./internal/areas/ ./internal/edge/` | ok |
| `make contracts-test` | passed, 16/16, run `evidence/P00/runs/20261124T063244.787211Z` (local, gitignored) |
| `make contracts-check` | passed, no errors |

First failure retained: on the submitted head, the same race command once
failed `TestAreaAbuseBeforeNativeWorkOverHTTP/validate/vertices/length=true`
with a 5 s client timeout. Run alone it passed twice on the PR head and twice on
`main`, and it passed in the full rerun above. It does not route through the
changed code and is recorded as an existing load-sensitive timing test.

`make contracts-test` exited 2 in the submitted record because `evidence/` is
gitignored and fresh checkouts lack `evidence/P00/P00-W01/manifest.json`. For
this review it was copied read-only from the host workspace (SHA-256
`f57a1a60288d27872e17978c1c7b236ace164b1d43d55731a3cb937dc338c7b4`). The runner
only reads that file.

## Scope and counts

Only P05-T028 has code changes. It stays open, as do the other 14 batch
targets. Counts are unchanged: **462/507 scoped, 123/168 delivery, 45 open**.
Diff of the review fix: [review-fix.diff](review-fix.diff), SHA-256
`66111f595b9896f5470ecf7f6c144ecbdbda9c4302bd4d23ab090464f81d250f`.
