# PR 25 backend and procedure review

## Disposition

**Hold the merge pending current full-stack verification.** The review found
and fixed a reproducible concurrent PostgreSQL retry-hint defect and a
credential-free Identity transport-readiness defect. It also tightened the
outage and forwarded-origin assertions. No new original-procedure passes are
claimed from this review's component checks.

The submitting branch is `codex/maps-p05-p03-nine`; the repair branch is
`review/pr-25-backend`, created directly from its submitted head
`68ba3e1ebf7efb29b44f5d58dab52ce5c3fd055a`.

Applicable prevention rules: CP-001, CP-002, CP-006, CP-009, CP-018, CP-023,
CP-046, CP-048, CP-050 and CP-051. Existing evidence is retained unchanged.

## 1. Concurrent Retry-After was not the refusing row's reset

The original `INSERT ... ON CONFLICT ... WHERE ...` correctly enforced the
quota, but its sibling CTE read used the statement snapshot. When an admission
waited on a previously uncommitted insert, PostgreSQL could refuse against the
committed conflict while the sibling read could not see it. The fallback
reported 60 seconds, not the actual window.

The repair keeps the conflicting row locked in a transaction and reads its
reset with a second statement, then commits before returning. A refused
attempt still leaves `used` unchanged; admission limits and window policy are
not relaxed. Database failure still fails closed.

Coverage review: the existing native relay test races 40 requests but only
checks a subsequent, non-concurrent retry hint. The browser test makes 61
sequential requests. The new distinct native test observes the actual
PostgreSQL lock wait before releasing the conflicting insert.

`scripts/testing/relay_admission_native.py` (originally
`review_pr25_admission.py`) runs that test on a socket-only
disposable PostgreSQL cluster using the real relay migration and `maps_relay`
role. It does not use project or production credentials. Its baseline overlay
does not edit the working tree.

- Baseline named failure:
  `evidence/reviews/pr25-admission/20261118T021025.647382Z/regression.log`
  reported `retry=60 expected=37 used=1 failed=false`.
- Fixed native race run:
  `evidence/reviews/pr25-admission/20261118T021129.439161Z/report.json`;
  final formatted source:
  `evidence/reviews/pr25-admission/20261118T021745.905470Z/report.json`.
- Local native engine: PostgreSQL 17.5, not the original ARM64 PostGIS 18.6
  image. This proves the SQL race/fix on this engine, not the composed
  acceptance procedure or production compatibility.
- CI now runs this regression explicitly, rather than silently skipping it
  when the ordinary Go suite lacks a native DSN.

## 2. TLS success alone was not Identity application readiness

The original probe completed a TLS handshake without observing the
application's peer decision. In TLS 1.3, client-side handshake completion
alone does not prove acceptance by the remote application. A live TLS listener
returning `PEER_DENIED`, `UNAVAILABLE` or unrelated content was considered ready.

The repair sends no credential, cookie or request body. It requires the exact
versioned JSON `405 METHOD_NOT_ALLOWED` reply from a GET to the existing
`/internal/maps/v1/validate` operation. Identity checks its enabled state,
operation and mTLS peer before producing this refusal. Response reads remain
bounded and cancellation is honored. Redirects, other statuses, missing
fields, wrong MIME, compression and partial responses are not ready.

Coverage review: the existing TLS lifecycle test was extended for application
failure and recovery. A separate response-contract table covers malformed,
wrong-version and unauthorized peer replies, with a separate cancellation case.
The old implementation fails the new named response-contract assertions:
`evidence/reviews/pr25-readiness/baseline-red.log`.

**Contract limit:** this is Identity application/peer transport readiness,
not a successful person-session decision or Identity's own database/cache
health. Those dependencies remain owned by Identity's health checks and by
actual protected requests. The edge also checks its relay and areas databases.
This does not establish complete routing/release/production readiness.

The submitted P03-T008 observations showed edge readiness 200 during both
Identity and Identity-database outages. The test passed when *any* observed
component was unhealthy. It now requires edge 503 for stopped Identity and
Maps database, while separately requiring the owning health failure for an
Identity-database outage. It still requires protected operations to fail
closed and edge readiness to recover. These changed browser assertions have
not been rerun on the composed stack here.

## 3. Forwarded-header probes could pass without exercising the boundary

The original P03-T010 loop accepted transport errors and responses masked by
the Gateway's admission limiter. Its retained report contains 429 responses.
The repair paces requests and rejects 429 for every variant. Except explicitly
unconfigured ingress Host variants, each probe must now return an actual HTTP
response rather than a transport error. The rendered sign-in check remains
the same-origin authentication-flow control.

No new assertion requires an HTTP redirect from this OTP application, which
does not need one. If an endpoint does redirect, its target still must match
the existing configured-origin assertion.

## 4. Backend review beyond the changed SQL and probe

Reviewed the affected Java client/relay resolution and refresh paths, current
grant checks exercised by the shared actor fixture, server readiness composition,
the credential substitution tool, procedure producers and receipt recorder.
The JWT fixture is an explicit privileged fault injector in an owned environment,
not a product issuance path. Existing issuer, audience, key, time and grant
enforcement are backend behavior already exercised by the submitting fixtures;
adding unrelated duplicate application services is not required.

The submitting verification pins IdentityService
`d964ac8ca045ac91b7361a667bfae6beb9b58be5` (PR 4) and ApiGateway
`99344d3135fcb172d69148883badf63382ad305e` (PR 3). Inspected the linked
credential-verifier diagnostics/time/key handling and CORS normalization
changes, including the existing finite-error response and mTLS peer checks
used by the repaired probe. Both dependency PRs were still open at review
time. Their branch evidence must not be described as default-branch or
deployed behavior. No dependency PR was merged by this review.

P05-T007's equality-at-clock-boundary statements rely on the named Java tests,
not these elapsed-time browser cases. P05-T009 tests restart-based key rotation,
not hot reload. The review found no confirmed credential disclosure or
authorization bypass; these limits are not claims that all variants were
independently reexecuted.

## Verification preflight and remaining gate

Selection: the distinct native SQL conflict, affected Go identity/readiness/
server race suites, all-package compilation, repository contracts, and E2E
TypeScript compilation in CI. Native SQL should take seconds after the Go
race build; affected Go suites take seconds. No unchanged full native/browser
campaign is represented as a new run.

Local results on the repair branch:

- Exact declared Go 1.27.3 downloaded with checksum verification enabled.
- `go test -race ./internal/identity ./internal/platform/readiness
  ./internal/platform/server ./cmd/maps-edge -count=1`: passed.
- `go test ./... -run '^$' -count=1`: passed (compilation, not a full test run).
- `go test -tags integration -run '^$' ./...`: passed (integration compilation).
- `go vet ./...`: passed.
- `python3 scripts/dev/repository_guard.py`: passed.
- `python3 -m unittest discover -s tests/foundation -q`: 75 tests, two skipped.
- `make contracts-check` and `git diff --check`: passed.
- Changed E2E TypeScript is checked explicitly by the updated hosted workflow;
  its full Java/Go browser execution remains pending as described below.

The submitted receipt finish check passed at 462/507, 123/168 and 45 open, and
15 direct supporting references matched their recorded hashes before edits.
Those are **submitted historical results**, not verification of the repaired
source. Do not regenerate the nine receipts from component results or change
their historical byte hashes.

The full-stack harness depends on uncommitted `.tools` fixture inputs,
privately built images/JARs, related dependency checkouts and absolute paths
under the original owner's macOS `MapsDependenciesClones.nosync` directory.
This imported Linux checkout has none of the original containers/images.
It cannot honestly reproduce the P03/P05 Chromium acceptance reports as-is.
The repaired source, strengthened tests and actual linked Java versions must
be rerun on that owned composition (or an equivalently provisioned, verified
isolated composition), followed by source-bound evidence review, before merge.

No original acceptance count delta was added, no production action was taken,
and no signed-in UI or full-stack browser behavior was verified in that initial
component-check phase.

## Final handoff status

The later portable fixture produced partial browser results, not acceptance.
`PORTABLE-FIXTURE.md` (removed in the final review below; see git history)
recorded the exact evidence directories, the confirmed
shared-client sign-in quota collision, the unresolved earlier setup 401, and
the replacement one-procedure runner usage. The user stopped testing and
delegated verification to another agent. Final runner changes are untested;
no merge recommendation or new acceptance credit is issued.

## Final review and merge decision (2026-11-23)

**Merge.** This review kept the fixes above, replaced the readiness probe and
removed code that is not production code. Everything below was then rerun on
the owned composition against the exact commits being merged.

Changes in `8f1d140`:

- Readiness now calls a dedicated Identity operation. IdentityService
  `3e7c80a` adds `GET /internal/maps/v1/ready` for the allowed mTLS peer only:
  no credential, store, cache or log line, and an exact
  `{"version":1,"ready":true}` body. The edge requires exactly that. The 405
  probe on `validate` worked, but it logged a refusal and counted a
  METHOD_NOT_ALLOWED metric in Identity on every readiness tick. Pointing the
  probe back at `validate` turns both readiness tests red.
- Removed: the Replit and agent-memory files, the portable `pr25_fixture`
  harness, its test, its profile hooks in `maps_session.py` and the P05 spec,
  and the build-script options only that harness used.
- Removed: the half-applied amd64 engine variant. Saved routes and profile
  candidates still seal against the single `EngineImage`, so an amd64-sealed
  bundle would be refused downstream.
- The admission runner is now `scripts/testing/relay_admission_native.py`.

Java heads: IdentityService `60793156` (PR 4; merges main, 285 tests pass) and
ApiGateway `28d3a6eb` (PR 3; merges main, 142 tests pass).

Owned-fixture runs, all on MapsService `8f1d140` with those Java heads.
Images were rebuilt from clean heads.

| Run | Procedures | Result |
| --- | --- | --- |
| `20261123T175705` (first) | P05-T005/6/7/13/27 | Failed in shared setup: the publisher's "Open road selector" stayed disabled past the 6 s click limit (session not yet rendered authenticated). No service diagnostics in that window; web code unchanged since PR 25. Retained. |
| `20261123T180515` (selective retry) | P05-T005/6/7/13/27 | 5/5 passed |
| `20261123T175737` | P05-T008 | Passed |
| `20261123T175849` | P05-T009 | Passed |
| `20261123T180118` | P03-T008, P03-T010 | Passed, with the strengthened owning-component and paced, no-429 assertions |
| `20261123T181051` (regression) | P05 shared group, XC-T021, P08 | 23/24. P05-T012 hit the Gateway's shared sign-in quota (429). This matches the PR 25 baseline `20261117T160014`. |
| `20261123T181828` (isolated regression) | P05-T010/12/25 | 3/3 passed |

P05-T030's new analysis-matrix positive control passed in the regression group.

- Native admission: `TestActorAdmissionConcurrentInsert` passed on a
  disposable PostgreSQL 17. With the submitted `java_store.go` overlaid it
  failed with `retry=60 expected=12`.
- CI on `8f1d140` passed twice. The admission step ran
  `relay_admission_native.py` and exited 0.

No acceptance-count change: the nine PR 25 receipts stand at 462/507, 123/168
and 45 open. This run re-verifies them on the merged sources.
