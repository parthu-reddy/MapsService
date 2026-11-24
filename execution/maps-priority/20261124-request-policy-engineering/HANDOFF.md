# Maps request-policy engineering — 24 November 2026

Upstream `refs/heads/main` and the fresh MapsService checkout both resolved to
`05a0854d6ccce1f8628748e8ae4c2d1fb7fd3025`. The [frozen ledger](FROZEN-LEDGER.json)
has SHA-256 `2ccb975c0f16bbfee0b8400f92783c6f895914b6314bdb9909e1fc2ddcb8e98d`.
The live ledger and active batch bytes are unchanged: **462/507 scoped,
123/168 delivery, 45 open; zero new acceptance passes**. [PLAN.json](PLAN.json)
contains the original criteria, hashes, prereqs, coverage preflight and per-ID
exclusion decisions. The pinned plan validator ran in plan-only mode, exited 0
and retained `batch_complete: false`.

| ID | Code changed | New / reused test evidence | In-process assertion | Remaining original criteria and blocker |
|---|---|---|---|---|
| P05-T028 | `areas.AdmitSavedBody`, `areas.AdmitEditorBody`, `identity.JavaAdapter.GuardWithBodyAdmission`; mounted by `edge.HandlerWithAreasAndRoutingSearch`. | New `TestJavaGuardAreaBodyAdmissionPrecedesAuthority`; reused `TestJavaGuardComposesSavedAreaTransportWithoutHeaderAuthority` with the same saved-area admission used by the edge, and unchanged `TestControlsStreamingBodyBoundaries`. | Editor raw/gzip bodies at inclusive boundaries, saved create/replace overflow, unchanged saved encoding policy; overflow has `413 PAYLOAD_TOO_LARGE`, no Java decision or downstream handler call, private no-store and correlation. Permitted editor bytes arrive intact and decoded; anonymous input still cannot reach the handler. | All five verbatim original lines below remain unverified as full criteria. The fixture cannot establish Gateway/proxy admission, every product route/actor, actual parser/worker telemetry or durable state. |

The new test calls the production Go guard and area admission callbacks using
an in-process mTLS protocol fixture and an instrumented downstream handler.
The reused saved-area test runs the real saved-area HTTP handler and verifies
a successful mutation and one current decision with the existing fake repo.
Neither test runs the actual Java authority producer. The
[Go AST trace](go-call-trace.txt) independently enumerates caller expressions;
the reviewed chain is the mTLS edge in `cmd/maps-edge`, area mux, admission
callbacks, `BoundBody`, then `Resolve` → current relay → Java client `validate`,
then CSRF and domain processing. It is a syntactic inventory, not a
type-resolved Java/Gateway trace. Existing Gateway/Identity contracts remain
unchanged; no dependency clone was necessary for this Go-owned correction.
Saved mutations still disallow `Content-Encoding`. The editor accepts its
existing representations; the guard bounds both bytes on the wire and bytes
after decoding. The peer check, active-request budget, read deadline and local
Origin check run before body admission. Guard, domain and SQL authority
contracts remain in place after admission. No route-wide default was added.

### Verbatim P05-T028 criteria still open

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use compressed and uncompressed bodies at L−1, L and L+1 byte limits.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.
- Submit each with known parser/worker instrumentation.
- Within-limit requests proceed only with valid permission; excess bytes return 413 PAYLOAD_TOO_LARGE before costly parsing; no truncation occurs.

The reference is the existing [OG05 procedure](../../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t028)
and its [owning evidence audit](../../../docs/testing/acceptance-audit/2026-10-27/owners/OG05.md#p05-t028).
The audit lists `TestNativeMutationControls` as historical scoped proof and
explicitly requires combined ingress and every exposed path. No dedicated
current composed command for this original was found; the original manual
invocation and its logged prerequisites above are retained verbatim. This
session did not plan, schedule or perform that work.

### Gates and first failures

Exact commands, exits, durations, counts, source identities and hashes are in
[CHECKPOINT.json](CHECKPOINT.json). First, the test failed to compile because
the fixture counter is `int32`, not `int64`. After correcting the fixture,
the unfixed guard produced nine failing subtests, including raw/gzip and
saved-area overflow with `status=204 domain=1 authority=1` instead of
`413/0/0`. The final guard passed all eleven subtests. The red run deliberately
left the new guard callback unused, equivalent to the prior ordering; that
state is not left in the checkout.

| Gate | Result |
|---|---|
| Focused Go race regression | Exit 0; 1 method, 11 subtests passed (7 s shell wall). |
| Affected Go race suites | Exit 0; 5 packages, 85 methods and 219 subtests passed; 4 opt-in methods skipped (31 s). |
| Affected `go vet` | Exit 0 (28 s). |
| `make contracts-test` | Exit 2; 15/16 tests passed. P00-T013 and the recorder require the absent `evidence/P00/P00-W01/manifest.json`. No receipt was promoted. |
| `make contracts-check` | Exit 0; no reported consistency errors. |
| Acceptance validator plan-only + unit suite | Exit 0 for each; valid engineering plan with no completion, 9 unit tests passed. |
| `make doctor` | Exit 2; `docker info` exceeded the eight-second timeout. Doctor did not start a service. |
| TypeScript / Java | Not run; no changes. |

### Working trees

MapsService is the only changed repository, with unstaged and uncommitted
changes in `MapsDependenciesClones.nosync/MapsService`. The
[stat](CHANGES.stat.txt) includes the untracked Go file. SHA-256 of the
binary-format diff for the seven source/test/documentation files is
`07cd132034692ffe3132fcf0d4977b49cffeac88c7aaad218b7b17a52d69014e`.
The execution record is hashed separately in `FILES.sha256`. The existing
review checkout was not edited. No commits, pushes, PRs, merges, or deployments
were performed.
