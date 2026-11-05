# Java current identity runtime — review supplement

4 November 2026. User-authorized continuation of the supplied revision-5 Java
identity/gateway plan. This implementation is on `codex/java-maps-current-identity`;
the original dirty Maps checkout and main branch remain untouched.

Java remains the sole human account/OTP/scoped-token/person-session authority.
The Go edge adds a strict mTLS consumer, encrypted Postgres browser relay,
generation fencing and lifecycle endpoints. `JavaAdapter.Guard` provides one
immutable current decision and CSRF check to a trusted in-process domain adapter.
It does not create Maps grants or replace resource transaction authorization.
Use Guard or Wrap on the trusted dispatcher; unwrapped Resolve fails closed.
The adapter bounds executing requests at 64 and upstream calls at 16 with no
queued transport acquisitions; canceled handlers remain counted until exit.

The detailed selected wire/decisions, all 34 capability assessments, phased
checklists, actual validation and remaining original exits are in
[the companion documentation PR](https://github.com/parthu-reddy/RandomDocuments/pull/6).
Java changes are in [IdentityService #2](https://github.com/parthu-reddy/IdentityService/pull/2)
and [ApiGateway #1](https://github.com/parthu-reddy/ApiGateway/pull/1).

## Runtime configuration

Start the existing `maps-edge` executable with `MAPS_JAVA_IDENTITY_CONFIG` pointing
to a reviewed external config matching
[the secret-free example](../../../config/identity/java-adapter.example.json).
Do not set historical `MAPS_IDENTITY_CONFIG` simultaneously. Choose base `/` or
`/maps-service/` consistently with the public browser/gateway deployment. Configure
the same exact authority/audience and the authorized adapter/gateway URI SANs.

To try all of this on one machine, `python3 scripts/dev/local_identity_stack.py up`
builds the working trees and starts the real server stack with its own disposable
IdentityService, PostgreSQL and Redis containers. Generated keys stay in
`.tools/local-identity`, `otp --phone <number>` prints the current sign-in code
because nothing delivers SMS locally, and `down` removes everything. Docker must be running. In a checkout without
`.tools/go`, pass `--go` and set `GOMODCACHE` to a module cache holding the
dependencies. It is ARM64 only, because the pinned images are.

The listener requires native verified client TLS; there is no plaintext fallback.
Private key/DSN/AES files must be protected regular files with no world access or
group write. Relay AES material is exactly 32 random bytes encoded as unpadded
base64url with no newline. Keep it outside the repository and database backup.
Use an existing least-privilege login capable of SET ROLE maps_spatial. Migration
0032 is an explicit operator migration, never an application-start hook. Network
Postgres connections and every network fallback require verified server TLS;
literal loopback/Unix fixtures may use the local boundary. Connections require
the current schema and a primary server, with bounded pool/acquisition/SQL work.

The edge serves `/api/v1/maps-session/{session,otp,login,logout-proof,logout,
logout-status,activity,refresh}` only through the authorized gateway. It keeps
Java credentials server-side. Shared relay rows survive process changes; pending
logout cannot become active after a replica change. A denial-only browser flag
preserves sign-out intent across reload/tabs; it cannot supply authentication.

Default public-only edge reports identity unavailable without contacting Java or
Redis. The historical OIDC browser fixture builds explicitly select
`VITE_MAPS_AUTH_MODE=oidc-fixture`; the product browser uses Maps lifecycle by default.

See [the session lifecycle review corrections](REVIEW-FIXES.md) for the subsequent
concurrency and logout-recovery fixes and their scoped validation.

## Validation and limits

Run affected Go checks with the pinned toolchain, `-race`, and `-mod=readonly`.
`scripts/testing/java_relay.py --go /path/to/pinned/go` owns/disposes its native
PostGIS fixture. `scripts/e2e/maps_session.py` and `--base /maps-service/` run the
rendered OTP/session-choice/logout lifecycle using controlled HTTP responses.
`node --experimental-strip-types --test scripts/testing/browser_scopes.mjs`
checks ignored cancellation/fan-out bounds. Java's TLS test invokes the compiled
Go `TestJavaProducerContract` executable for real producer/consumer validation.
See the companion evidence for commands, counts, input hashes and first failures.

The default edge still leaves private domain/editor adapters unmounted. The
existing area candidate validator explicitly requires synthetic coverage in
`internal/areas/validation.go`; wiring that as an admitted production validator
would be incorrect. Current admitted domain composition and complete original
grant/retry/projection/browser journeys remain open. No source, actor approval,
release or privileged capability was activated by these changes.

Phone OTP is not MFA. Publisher/operator, independent bearer and machine ingress
remain unavailable in this contract. There is no independent anti-rollback
security-history/reapproval implementation. Relay storage-key overlap, explicit writer
switch, bounded re-encryption and retirement are covered in
[KEY-ROTATION.md](KEY-ROTATION.md); actual operator rollout remains a gate. After
restoring identity/Redis/relay/authorization state, keep affected private scopes
closed until the owning recovery protocol proves current history. Deployment,
certificate rotation/failover, clock offset, rated capacity, privacy/accessibility
and operator acceptance remain required. `production_ready=false`.

## Original acceptance and observations

`execution/java-identity/CURRENT-BATCH.json` preserves all 22 original target
procedures, assertions and exact dependency edges with a frozen ledger snapshot.
Preflight validates; zero acceptance passes were added. The existing execution
campaign and its status were not overwritten. Component tests are narrower than
those product procedures.

Applicable pitfalls: CP-001, CP-009, CP-016, CP-017, CP-018, CP-023, CP-033,
CP-037 and CP-044. First failures were preserved: slow servlet timer enforcement,
pre-encoded gateway test URL construction, browser launch restriction, disposable
Postgres temporary-socket readiness, and missing historical evidence in the clean
clone. Their fixes/limits are in the companion validation record. This is an
implementation record, not a completion-only unit lessons claim.

The clean-checkout CI regression inputs are now committed as small provenance-bound
historical test fixtures. They remain isolated from canonical operational evidence
and keep the original corruption/native-hash assertions. All 15 local CI stages
passed after retaining a cold-compilation timeout and giving only compilation
stages a finite 300-second budget. Hosted logs print safe named stage outcomes. An upload-only-safe-summary workflow
patch is retained beside this document; the GitHub login refused workflow updates
without the workflow permission. Raw private subprocess logs are not uploaded.

The explicit native authority variant now drives production Java migrations/JPA/
transactions/Redis adapters through actual HTTPS, using a restricted runtime role.
The real Go relay joins it for OTP/login/current/passive/refresh/logout and
second-adapter persistence. Notifications and unused entitlement/audit ports are
fixture doubles; the gateway request boundary is in-process. The complete clean
Java run passed 268 tests with no skips; unchanged Gateway clean verification is
101 tests. Current validation and exact reuse/source hashes are in the companion
ready-work evidence. None of this mounts private domain projections or closes
original product procedures.

Hosted safe diagnostics identified a terrain capacity test that combined 16
complete PNG renders with its scheduling assertions. Its fixture now uses one
precomputed actual PNG and a blocked internal renderer, retaining 16 successes,
the 17th 429/Retry-After and recovery, plus peak executing=2. Actual rendering/
pixel tests retain the real renderer; the production two-second deadline is
unchanged. Shared CI explicitly uses two CPUs/two concurrent compilation tasks.
All 15 local CI stages pass on this source. Earlier hosted failures are retained.

## Review-fix delivery, 5 November 2026

The dedicated relay capability is `maps_relay`, never `maps_spatial`. Bootstrap
and existing migration 0032 are edited in place because this integration is not
in production. Recreate any earlier integration `maps` relay database and its
dedicated `relay_runtime` login with only the new capability; preserve all
IdentityService/Food Delivery databases and unrelated Maps resources.

Undecryptable or invalid pending rows are marked with a finite quarantine cause
and excluded from active load/reconciliation. Valid rows in the same leased
batch still progress. Quarantine never claims upstream logout, and fixing keys
does not automatically reopen that row. The cursor closes before per-row marking
so a one-connection pool cannot deadlock. Reopening after unknown security history
remains an independent operator gate.

The Java call retains its two-second deadline. An adapter operation has a separate
three-second budget, matching the existing gateway budget and clipped by caller
cancellation; current-decision and domain authority checks are unchanged. Safe
logs and the authorised Java mTLS hop share a generated correlation. Maps login
sends only coarse browser/OS/product labels; no raw user agent or persistent
device ID. Shared session slots and explicit replacement are retained.

Scoped native/race/unit/model checks and mutation results are in the companion
NewServerAndLocalStack review records. Browser rendering, configured route graphs,
private domain mounting and Oracle/operator/source acceptance remain unfinished.
No original acceptance evidence or missing receipt was rewritten.
