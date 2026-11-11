# Existing practices and CommonLibrary reuse assessment

Reviewed on 4 November 2026 after the user supplied CommonMistakesDocumentation,
CodingPracticesAcrossAllServices and CommonLibrary.

The supplied documents inform design. Statements such as build commands,
mandatory library rules and deployment procedures are assessed in their original
service context. The user's current request authorizes this review and the Maps
handoff improvement. The Java owner should evaluate reuse against current code
and the Maps requirements identified below.

## Design changes supported by this review

| Area | Existing implementation or lesson | Recommended Maps integration design | Requirement IDs |
| --- | --- | --- | --- |
| Internal service authentication | FeignSecurityInterceptor supplies SERVICE identity for internal calls, using existing IdentitySigning | Reuse an approved Java service-authentication mechanism where its threat model fits. Validate the end user's credential as a separate input with current session/account checks. | ID-02, ID-03, ID-05, MC-01 |
| Caller propagation | Verified request attributes carry the current signed caller through Feign circuit-breaker work | Reuse that request-scoped pattern for Java forwarding. Include reused-thread and anonymous-after-authenticated tests. | ID-05, BR-05, EV-01 |
| Gateway rules and limits | Local RBAC previously diverged from Config Server rules. Rate-limit keys need route identity. | Return effective routing/RBAC/configuration and prove both root/subpath matching. Scope buckets by route plus verified client/user identity. | GW-01, GW-02, GW-05, MC-02 |
| Timeout and fallback | Imported configuration overrides local copies. Feign-generated breaker names can miss configuration. | Return effective per-hop settings and measured fallback/cancellation. Reconcile them with the proposed two-second current-validation budget and Maps caller deadline. | ID-03, GW-05, FL-01 |
| Idempotency | Shared Redis duplicate guard can return 409 before a durable operation replays its receipt | Preserve Maps transactional receipts and exact retry keys. Assess the existing method/path bypass only for endpoints whose durable protection is demonstrated. | BR-06, GW-05, PM-03 |
| Authorization | Shared endpoint coverage guards and strict membership-check patterns already exist | Reuse Java endpoint guards and strict failure semantics. Keep Maps approvals and current resource grants in Go. | PM-01, PM-02, EV-01 |
| Observability | Shared tracing accepts inbound B3 IDs. Some shared filters log identity/path/error fields. | Define the external sanitation boundary, trusted correlation and finite redaction rules. Prove actual Java/Go canary behavior. | GW-04, EV-04 |
| Packaging and startup | Library has distinct core/web/persistence/messaging/test modules. Past broad scanning broke database-free services. | Select the smallest compatible modules. Verify reactive Gateway dependencies separately and test the real profile's auto-configuration. | EV-02, EV-03, EV-05 |

## 1 Service identity and end-user identity need separate validation

The current FeignSecurityInterceptor checks whether its URL contains /internal/.
For that path it emits a signed SERVICE principal and clears the previous
signed user tuple. ServiceIdentityRequestInterceptor always does that. For other
calls it propagates the verified caller tuple when present, otherwise it creates
SERVICE identity. The current-request attribute takes precedence over a
potentially stale thread-local caller.

The proposed Maps validation endpoint has an internal path. Its implementation
must authenticate the calling adapter and independently validate the user token
or server-held session reference. A successful SERVICE check establishes
permission to call validation. The active result must name the validated human
subject/session. A user ID supplied in ordinary request JSON cannot establish
that result.

The Java owner should specify a dedicated credential field or protected header
that survives the existing interceptor behavior, exact schema validation and
audience/session/account checks. An authenticated reference to an existing
person session is another possible design if its lookup, ownership, freshness
and authorization are defined. The other agent should report the supported path.

The current shared HMAC secret is a mesh credential. Services that can verify
with it can also generate signatures. Its existing payload omits Maps audience,
expiry and request binding. Assess the risk of distributing it to Go and
consider the existing authenticated-validation design or a scoped assertion.
Header constants, input clearing and request-scoped Java propagation are useful
reusable parts while the final Maps trust contract is agreed.

[Feign interceptor source](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/FeignSecurityInterceptor.java>). [Explicit service interceptor](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/ServiceIdentityRequestInterceptor.java>).


## 2 Select modules by the consuming application

CommonLibrary is a Maven module family. Its parent artifact is a POM. Current
modules include common-core, common-web, common-persistence, common-messaging,
common-storage and common-test. The Java agent should report which actual
artifacts each service consumes and the resolved shared-library/JAR hashes.

common-web includes servlet web/security, Redis, Feign, circuit-breaker and
Spring ORM dependencies. ApiGateway currently declares reactive Gateway support
and identity-signing separately. Assess any dependency addition against its
reactive application context before importing servlet security configuration.
Go consumes the agreed wire contract and implements its own narrow verifier.

Existing CommonLibrary README/architecture examples use older descriptions,
including PreAuthFilter. Current code contains SecurityContextFilter and
IdentityFilter. Use the source inventory and active configuration for precise
wiring.

Inspect auto-configuration imports and required beans. The documented shared
audit startup incident shows why H2-backed startup tests cannot establish that
a database-free runtime will boot. Keep the proposed adapter's dependency
surface explicit and provide actual-profile startup proof.

[Module declaration](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/pom.xml>). [Web dependencies](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/pom.xml>). [Startup incident](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/business-platform-audit-database-free-startup-2026-10-03.md>).


## 3 Configuration and timeout values must reflect the running profile

The current platform-defaults resource documents Config Server overriding the
imported platform file, which overrides the importing service file. It sets
Feign connect/read defaults of 500/2000 milliseconds, disables load-balancer
retry and sets a three-second default time limiter. Resilience retry settings
also exist. Their presence does not prove a particular method uses them.

Those values exceed the proposed two-second total validation budget when
combined. The Java owner should supply the effective configuration and either
a supported scoped override or a measured alternative budget. Include the
actual generated breaker identity, wrapped-exception classification,
cancellation, hidden retries and dependency-unavailable result.

A timeout fallback must preserve unknown identity as unavailable. An empty
membership result or a broad SERVICE identity must not produce an active user
session. Profile overrides belong at the layer that actually wins precedence.

[Current defaults](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/resources/config/platform-defaults.yml>). [Resilience lessons](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/resilience-and-timeouts.md>).


## 4 Keep durable Maps retry semantics reachable

IdempotencyFilter currently keys Redis by application name and Idempotency-Key,
stores PROCESSING with a 24-hour expiry and refuses an existing key with 409.
It deletes on an unhandled exception or 5xx. It has an existing method/path
bypass facility for operations with durable transactional idempotency.

Maps relies on same-account retries returning the persisted receipt for the
same method, body, key and revision precondition. A generic pre-handler duplicate
refusal would prevent that recovery. If any Java adapter with this filter sits
on the Maps mutation path, the Java owner should select the existing narrow
bypass or an equivalent documented composition. Preserve mandatory Maps
transactional protection and prove changed-body, changed-actor, concurrent and
lost-reply cases. A Redis duplicate marker alone does not store the domain
receipt or establish its ownership.

[Duplicate-filter implementation](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/filter/IdempotencyFilter.java>).


## 5 Reuse authorization tests with the right trust scope

EndpointAuthorizationCoverage already checks Java endpoint authorization
annotations and includes resource-parameter binding checks. FeignServiceIdentityTest
and SecurityFilterChainRejectionTest provide relevant signature/context test
families. Inspect and extend their unique assertions before adding another suite.

The shared organisation policy has a strict current lookup method and a separate
five-second fresh cache with a 60-second stale grace for listed operational
permissions. Its general can method also allows ROLE_SERVICE. Those are explicit
Food Delivery semantics. Maps private identity validation and resource grants
must follow their own current-denial requirements. Reuse strict-check and
transaction patterns only where the resulting behavior satisfies the Maps case.

A contract-test profile disables SecurityContextFilter and IdempotencyFilter
through their profile annotations. Generated contract tests can prove DTO and
endpoint behavior, while actual security-chain tests must activate the real
authentication filter. Include endpoint-by-endpoint positive and negative
coverage. Zero selected tests or a mock filter's empty 200 cannot establish
authentication.

[Coverage helper](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-test/src/main/java/com/fooddelivery/common/test/EndpointAuthorizationCoverage.java>). [Strict and cached policy source](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/organisation/DefaultOrganisationAccessPolicy.java>).


## 6 Correlation, error envelopes and privacy need explicit adaptation

MdcLoggingFilter accepts X-B3-TraceId and clears MDC in finally. The security
filter currently logs request URI, user/role fields and malformed issuedAt text.
GlobalExceptionHandler returns several exception messages and logs raw
exception messages on multiple paths. These behaviors require review against
the Maps finite-code, private-content and credential logging contract.

Reuse shared logging/tracing infrastructure with a reviewed external
sanitation rule, bounded trusted correlation and approved failure fields.
Request identity and Maps authority are separate from trace identity.
Review 100-percent trace sampling for the intended profile and recorded budget.

Return an agreed error projection for inactive, denied, unavailable, overload
and malformed validation. Preserve the distinct HTTP status and safe finite
code. A familiar ApiResponse wrapper alone cannot establish those semantics.
Verify the JSON mapper's strictness and numeric/time types with generated
contracts and the actual Go decoder.

[Correlation filter](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/filter/MdcLoggingFilter.java>). [Shared error handler](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/exception/GlobalExceptionHandler.java>).


## 7 Reusable incident and verification practices

Gateway RBAC synchronization and route-key collisions are directly relevant.
The Maps route must match effective route and RBAC rules, survive prefix
rewriting and use the intended quota resolver. The existing bearer filter does
not resolve the proposed opaque cookie; implement the exact delegated policy.
Distinct operations need separate bucket namespaces, while root/subpath aliases
of one operation share a canonical quota group. Gateway pre-auth and Go verified
actor admission have separate responsibilities. See
[GW-01](requirements/GW-01/Implementation/README.md) and
[MC-02](requirements/MC-02/Implementation/README.md).

Record the exact shared artifacts used by the built services. A current source
tree and an older installed SNAPSHOT JAR can produce different behavior.
Coordinate shared-module builds and mutations with the owning agent. Pin
source, generated schema and packaged artifact identities.

The documented JVM memory incident demonstrates that heap percentage alone
does not establish a safe container budget. The Java owner should measure
heap/non-heap, queues and restart counts in the isolated integration fixture.
The diagram and documentation review do not replace this runtime evidence.

[RBAC synchronization incident](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/ApiGateway_RBAC_Sync.md>). [Route and quota lessons](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/waiter-dining-api-gateway-2026-10-30.md>). [JVM memory incident](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/jvm-container-memory-2026-10-12.md>).


## 8 Maps adapter reuse boundaries

Inspect the actual Maps call graph before reusing session or job helpers.
BFF.current holds a global mutex across AccountActive; principal and mutation
resolution can call it separately. Implement short snapshot locks, external
validation without a held lock and a generation comparison, then one immutable
verified context shared by that exact request. See [BR-03](requirements/BR-03/Implementation/README.md).

Passive session lookups update idle activity in the historical BFF, while the
browser polls and concurrently validates registered resource scopes. Separate
passive checks, activity and refresh; bound fan-out inside the full freshness
cycle. Failed logout also needs explicit sign-out intent and local/upstream
invalidation states so polling or late refresh cannot reopen private UI. See
[BR-05](requirements/BR-05/Implementation/README.md) and
[BR-06](requirements/BR-06/Implementation/README.md).

Queued delivery jobs reconstruct stored issuer/subject/MFA/expiry and currently
use a local machine credential path. They need current Java delegation and an
explicit client transition. Remove nested pool acquisition in machine/job work
with the selected transaction/reservation protocol. See
[MC-01](requirements/MC-01/Implementation/README.md).

The actual Maps publisher policy denies all mutations without MFA. Preserve it
and cap privileged authority at verified challenge freshness. A separate ordinary
editor remains its own supported mode. See [PM-02](requirements/PM-02/Implementation/README.md).

## Java-agent return requested

Use the CommonLibrary section in the response template. For each proposed
reuse, identify exact module/class, current version/JAR hash, resulting security
behavior, affected callers, effective profile settings and existing tests.
State whether the library is usable directly, needs an owned scoped adapter,
needs a change, or cannot satisfy that boundary. The original 34 requirement
IDs remain the assessment keys.

The review inspects documentation and source. Runtime support and the final
wire contract await the Java owner's evidence and agreement.
