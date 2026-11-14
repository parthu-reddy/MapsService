# Verification, privacy and evidence delivery

Revision 5. Execute the observations below as part of the owning delivery batches.

## EV-01 Reuse existing tests and add distinct missing checks

Inspect Java identity/session/entitlement/signing/gateway tests before expanding
coverage. Map each requested assertion to a current test. Extend an existing
test where clear. Add a separate test for a distinct boundary, fault or useful
failure diagnosis. Return this selection and expected runtime before a heavy run.

The implementing agent proves component behavior on the branch builds and
runs the actual Java-to-Go-to-browser journeys for the affected Maps procedure.
Record exact branch SHAs and review results using the
[integration workflow](../../implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md).
A mocked response or fixed principal can support a component test while the
combined assertion stays pending.


### Reusable shared tests

Inspect FeignServiceIdentityTest, SecurityFilterChainRejectionTest,
IdentityFilterTest, IdempotencyFilterTest and EndpointAuthorizationCoverage.
Map their actual assertions to the current batch. Existing code/test names
provide candidate reuse, followed by exact version and outcome verification.

SecurityContextFilter and IdempotencyFilter are disabled under contract-test.
Generated schema/contracts need companion actual security-chain execution.
Measure profile startup with the selected shared modules and the real
auto-configuration exclusions. A persistence test cannot prove database-free
runtime startup.

Return installed and packaged shared JAR identities. Coordinate with the
owning Java agent so source mutation or install operations cannot contaminate
another build. Include measured JVM heap, non-heap and restart observations.

### Implementation boundary coverage and reuse

Map these assertions to existing tests before adding or expanding a suite. They
are mandatory parts of the JT cases below when their mode is enabled. Test names
identify reuse candidates; actual current runs establish support. A distinct
concurrency or one-connection test is justified when an existing fixture cannot
isolate that failure. Keep source, profile and runtime scope explicit.

| Owning requirements / JT | Required distinct observation | Existing coverage to inspect and reuse |
| --- | --- | --- |
| GW-01, GW-02 / JT-05,06,12,17 | Cookie-only guarded route; incidental credentials on public requests during identity outage; route/method failure | GlobalJwtAuthFilterRevocationTest; Maps identity delivery integration and public transport fixtures |
| BR-03 / JT-09,11,14 | Held user-A verification does not stall B/logout; late result rejected; exactly one current check per request | internal/identity/bff_test.go, session_integration_test.go and delivery_integration_test.go |
| BR-06 / JT-08,09,13 | Polling cannot accidentally extend idle/challenge freshness; many scopes fit whole-cycle deadline or clear | apps/web/src/Session.tsx consumers; tests/e2e/session-recovery/recovery.spec.ts and private-projection journeys |
| BR-05 / JT-08,09,12 | Lost logout request/response, delayed refresh, reload and polling preserve explicit sign-out intent | Existing BFF logout tests and rendered session recovery journey |
| MC-02 / JT-16 | Canonical alias sharing, two operations, two sessions, cookie path and multiple replicas | PrincipalKeyResolverTest, IpKeyResolverTest, Maps Controls admission tests and existing heavy-endpoint quota fixtures |
| ID-03 / JT-03,07,08,14 | Decision age across queue/commit, revoke on each side of validation, expired principal and lost reply | access/access_test.go and identity permissions/delivery integration fixtures |
| MC-01 / JT-16,18,19 | Current initiating-user delegation, old jobs after revoke/PITR, local client migration, one-connection execution and failed outer quota commit | internal/delivery/jobs.go consumers; internal/identity/delivery_integration_test.go and native fixtures |
| PM-02, BR-07 / JT-03,09,15 | Weak publisher create/edit denial plus ordinary editor; MFA challenge expires before commit without renewal by token refresh | access/access_test.go weak_publisher and identity BFF MFA/time cases |
| FL-01, GW-05 / JT-11,19,20 | Invalid-user traffic cannot open dependency breaker; pool/body deadlines, cancellation and public traffic under private saturation | Java real-breaker hop tests and Maps identity/HTTP admission tests |
| GW-05 / JT-16,17,19 and original P14 gates | All adopted per-endpoint/browser/error targets, complete offered workload and current artifact scope | Original OG28 validation and retained P14 evidence; extend affected harness only |


## Required observation matrix

| Test ID | Actual stimulus | Required observation |
| --- | --- | --- |
| JT-01 | Valid credential and current actor/session | Exact authority/subject/session/audience verified; one current decision shared only within this request |
| JT-02 | Wrong issuer/audience/algorithm/signature/key | Denied before protected domain work; caller-requested audience alone cannot establish credential eligibility |
| JT-03 | Expiry/not-before/skew boundaries | Before/equality/after follows time policy, including decision age and challenge expiry across queue/commit |
| JT-04 | Duplicate/mistyped/missing security fields and oversized input | Finite typed refusal within limits |
| JT-05 | Forged/duplicate headers, legacy signature, URL credential | Cannot establish Maps principal, bypass the delegated-cookie guard or combine conflicting credential kinds |
| JT-06 | Direct Go/internal validation call from an untrusted peer | Denied by service authentication |
| JT-07 | Replayed/stale result or request-context mismatch | No accepted principal or domain effect; a prior request/job decision cannot authorize new work |
| JT-08 | Logout, revoke, disable and entitlement change | Current denial within propagation/in-flight policy; local and Java logout acknowledgement remain distinct |
| JT-09 | Refresh and absolute session expiry | No resurrection or actor/absolute-lifetime/challenge expansion; passive polls follow adopted idle policy |
| JT-10 | Key rotation and certificate faults across replicas | Only documented keys/peers accepted |
| JT-11 | Identity/Redis/database outage and restart | Bounded protected failure; expected denials do not open the dependency breaker; public resources remain available |
| JT-12 | Root and subpath actual browser sign-in/logout | Actual cookie-only login, Origin/CSRF, namespace, root/subpath migration and failed-logout/reload closure |
| JT-13 | Two actors, grant/revoke and late replies | No cross-actor or stale representation; many resource scopes finish within the poll budget or clear |
| JT-14 | Real area/route/road/metadata write with lost reply | Exact keyed retry under current original actor, one effect; late/canceled replies do not imply rollback |
| JT-15 | Publisher absent/stale/insufficient challenge | Weak publisher refused every mutation under current policy; separate ordinary editor verified; freshness bounds commit |
| JT-16 | Scoped client variants and heavy endpoint limits | No identity/alias/options/session/rotation/connection/replica quota bypass; worker and current user delegation distinct |
| JT-17 | Public GET/HEAD/OPTIONS/range/conditional/compression | Exact bytes/headers and credential behavior; incidental credentials cannot add public identity dependencies |
| JT-18 | PITR before revoke/withdrawal, then missing history | Closed scopes until current identity and Maps authority reconcile |
| JT-19 | Warm cache, queued work and killed serving instance | Current job/delegation/resource checks, one-connection progress and commit-failure safety; no stale response or duplicate acknowledged write |
| JT-20 | Sensitive canaries through all real logs/errors/metrics | No credentials, private content or high-cardinality identity labels |
| JT-21 | Existing Food Delivery suite under default profile | Declared existing contract remains compatible |
| JT-22 | Exact runtime/image/library inventory and supply-chain gate | Reproducible identities, findings visible, no implicit waiver |

Return Java-only, combined service and rendered-browser results separately.
For each test, link the owning test body, command and actual outcome. An
unavailable mandatory fixture is an explicit gap.

## EV-02 Isolated runtime

Use separately owned instances/accounts/key material and bounded database/Redis
namespaces. Return loopback/internal endpoint roles, dependency versions, startup,
readiness and teardown commands. Avoid live Food Delivery accounts and services.

Provide a safe test-only way to create two users, revoke/disable a session,
rotate keys and fail a dependency. State the development-profile fence and how
the production profile prevents these controls from being exposed. Keep OTPs
and credentials out of committed resources and ordinary logs.

Serialize heavy multi-service/browser suites within measured host capacity.
Retain exact labels/ports/volumes and clean only owned fixtures on completion or
normal cancellation. Preserve first failures, numbered retries and forensic
outputs. Never use global cleanup or stop unrelated applications.

## EV-03 Evidence package

Provide relative file paths and SHA-256 for contracts, schemas, source/config
inputs, built binaries/images, raw results and test artifacts. Preserve first
failures and connect a selective retry to its original attempt.

The result summary must contain the requirement/test IDs, passed/failed/blocked
state, scope, current limitations, UTC start/finish, toolchain and exact command.
Use placeholder configuration schemas and environment variable names. Deliver
actual secret material only through the approved runtime mechanism.

List evidence for compatibility, freshness, cancellation, outage, restart,
rotation and negative authority checks. A green CI total alone cannot prove
these boundaries.

## EV-04 Logs and privacy

Changed failure boundaries emit operation, fixed stage, safe error class,
elapsed time and trusted request/run correlation. Avoid raw exception text,
tokens, OTPs, cookies, private geometry/metadata, phone/email, URLs with
coordinates/search, SQL arguments and connection strings.

Use finite metric labels. Actor/session/resource IDs must not become labels.
Return the retention/access policy and evidence of canary checks across Java,
gateway access logs, Go, browser, traces and crash paths. Deliberately retained
test diagnostics also need credential redaction.

## EV-05 Supply chain and architecture

Return IdentityService, ApiGateway and shared-library SBOMs, dependency
versions, JVM/JDK/runtime image identities, supported architecture and current
findings disposition. Include build/plugin dependencies and the intended
Maps-profile configuration. Reviewed licenses and support evidence must be
bound to exact releases. Unknowns stay visible.

Mandatory unresolved critical/high issues block launch unless the adopted
exception process explicitly owns them. Return actual approval references for
any exception. Image platform metadata needs a distinct functional runtime
test. Local emulation and native production execution have different scopes.

Caddy in the Maps container inventory is separate from Java ApiGateway.
Maps image findings do not supply Java's SBOM. Java's SBOM does not clear
database, tile, routing, build or search image findings.
