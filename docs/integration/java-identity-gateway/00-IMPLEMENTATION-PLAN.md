# Java IdentityService and ApiGateway integration plan for Maps

Revision 5, 4 November 2026.

Execution workflow updated 14 November 2026. Follow the
[cross-repository branch and review workflow](../../implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md)
when a procedure requires a change outside Maps.

This document is the complete execution plan. Follow its delivery sequence and
use the linked Requirement and Implementation folders for each boundary's
schemas, source references, detailed behavior and tests. All design obligations
are incorporated here and in those folders. The implementing agent inspects the
current branch contract and may implement compatible changes in the integration
branches. Record proposed decisions for review and coordinate producer and
consumer contracts through their linked PRs.

Required outcomes are mandatory. Named endpoint paths, transport mechanisms and
wire fields identified as proposed remain negotiable until D01–D10 are agreed.
Existing code is a reuse candidate; only returned current evidence establishes
that it satisfies the integration. Runtime integration and rated performance
remain pending.

## 1 Intended behavior and ownership

Public maps, postal information and enabled public routing remain available
without signing in. A person signs in through the existing Java identity service
and receives an opaque Maps browser cookie. Private reads and writes require a
current Java identity and current Maps resource permission. Sign-out, account
change, expiry, revocation or unverifiable authority closes affected private UI
and operations. Public delivery keeps its independent contract.

Maps domains remain Go and the browser remains TypeScript. Reuse the existing
Java account, OTP, token, person-session and generic gateway capabilities. Do
not create a second account/token service or replace the gateway.

| Owner | Responsibility |
| --- | --- |
| Java IdentityService owner | Account/challenge/credential/person-session lifecycle, current validation, privileged evidence and supported client/delegation modes |
| Java ApiGateway owner | Exact route policy, header sanitation, transport, coarse admission, trusted forwarding and public dependency separation |
| Java shared-library owner | IdentitySigning and compatible CommonLibrary authentication, client, configuration and testing modules |
| Maps Go adapter owner | Opaque-cookie relay, authenticated validation client, strict principal conversion, current request context and local relay lifecycle |
| Maps domain owner | Actor approval, resource ownership/grants, revisions, publication/control state, quotas, jobs, durable receipts and audit/outbox |
| Maps browser owner | Session display, sign-out intent, private cleanup, current-resource probes and explicit uncertain-write recovery |
| Operator/policy owner | Deployment origin, credential custody, privileged policy, funded capacity and independent operating evidence |

Any implementing agent may change the four authorized repositories on
`codex/maps-production-integration` and exercise those commits in owned
fixtures. The Java agent reviews the resulting PRs. The responsibility table
defines which component owns a decision at runtime. Production deployment
and default-branch merges follow their existing authorization.

Use [the source inventory](source-inventory.json) for exact inspected paths and
hashes, [the reuse assessment](11-EXISTING-PRACTICES-AND-COMMONLIBRARY.md) for actual
shared-library behavior and [the engineering baseline](12-ENGINEERING-AND-SECURITY-BASELINE.md)
for SOLID, patterns and protocol guidance. The three user-supplied reference
folders inform the design within current repository/user authority.

## 2 Architecture and authentication ownership

```mermaid
flowchart LR
  B[Maps browser] --> G[Java ApiGateway]
  G -->|Declared public route| P[Public Maps delivery]
  G -->|Delegated browser route and trusted peer| A[Go browser and principal adapter]
  A -->|Authenticated current validation| I[Java IdentityService]
  A -->|Request-local verified principal| M[Go Maps domain APIs]
  M --> D[Current Maps grants and domain state]
```

The proposed browser adapter can share the existing Go edge process. It retains
Java credentials server-side. The gateway's existing bearer filter does not
resolve that opaque cookie. Configure exact delegated browser routes before the
legacy internal-signature and optional bearer branches; the guarded Go adapter
performs current user validation on those routes. Delegation is an explicit
protected-route policy, never a blanket public allowlist.

| Route class | Gateway handling | Authentication and authorization owner |
| --- | --- | --- |
| Declared public Maps assets/APIs | Exact methods/paths, sanitation, bounded anonymous admission, public backend | No user validation; public data/release policy remains Maps-owned |
| Protected browser Maps | Exact delegated route, pre-auth admission and trusted peer forwarding | Go resolves cookie with Java current validation, then Maps grants |
| Sign-in/session/logout | Exact adapter namespace and operation-specific abuse/transport limits | Adapter lifecycle, including pre-login and local logout states |
| Independent client | Separate route and credential kind; reject mixed cookie/bearer input | Frozen Java/client contract plus Maps scope |
| Internal authority/admin/engines/databases | No public route except explicitly reviewed safe health projection | Authorized internal peer and owning operation policy |

Public routes do not acquire optional identity calls when an expired cookie or
unrelated Authorization header is present; sanitize those values before their
public upstream. Credential-bearing query parameters remain refused. Protected
routes close if the adapter guard or trusted peer authentication is unavailable.

An alternative gateway-owned cookie/assertion design is acceptable only when
D01/D04/D05 consistently replace relay and validation ownership and prove its
current-state, scope, replay and failure properties. Implement one selected path.

Three distinct contexts must survive composition:

| Context | Meaning | Authoritative source |
| --- | --- | --- |
| Calling service | This peer may invoke this internal operation | Scoped service authentication and endpoint ACL |
| Human/client | Current subject, session/client scope, audience, expiry and strength | Java current validation |
| Maps resource permission | This actor may perform this operation on the current resource | Maps actor/grant state in the domain transaction |

CommonLibrary internal Feign calls replace the human signed tuple with SERVICE.
Carry the end-user credential or protected session reference separately from
service authentication. SERVICE or an unsigned user ID cannot identify the human.

## 3 Contract decisions and deliverables

Freeze these decisions before dependent adapter coding. Each record needs the
selected option, rationale, owner, schema/config version, constraints, tests and
consumer acknowledgement. Compatible alternatives retain all required outcomes.

| ID | Proposed starting point | Required decision/output |
| --- | --- | --- |
| D01 | Authenticated current-validation endpoint | Supported credential types, reuse methods, actual current checks and chosen wire contract |
| D02 | Configured authority plus immutable Java user UUID | Formatting, immutability, deletion/recreation, migration and browser actor comparison |
| D03 | Scoped mutual TLS on gateway→Go and Go→identity | Peer identities, trust roots, credential coexistence, endpoint authorization and rotation |
| D04 | Go opaque-cookie relay | Store/replica model, data protection, generation, lifetimes, activity/refresh and local/upstream logout states |
| D05 | Proposed {base}api/v1/maps-session/* namespace | Exact root/subpath routes, authentication owner, filter order, cookie migration and collision resolution |
| D06 | Whole validation call at most two seconds within remaining operation budget | Success latency allocation, queue/pool limits, call counts, current-decision age, in-flight revoke semantics and errors |
| D07 | Explicit verified challenge/strength/freshness | Supported factors, challenge/session binding, freshness expiry and existing publisher action policy |
| D08 | Existing scoped Java client capabilities | Issuance/revoke, audience/scope, job delegation, canonical quota ownership and existing Maps-local client transition |
| D09 | Independently durable current security authority | History continuity, recovery generations, credential invalidation and scoped unknown-history reapproval |
| D10 | Small compatible module set and isolated Maps profile | Resolved JARs/images, effective properties, startup, resources, test controls and compatibility |

Deliver versioned schemas, non-secret request/response examples, exact route
matrix, configuration schema, isolated fixture commands and capability assessment
for all [34 requirements](10-REQUIREMENT-REGISTER.md). Use the
[Java-agent response template](09-JAVA-AGENT-RESPONSE.md). An unsupported mode names
its affected original variants and safe alternative; it does not block unrelated
ordinary-editor work. Changes after freeze require a compatibility diff and
mapping to affected callers/tests.

## 4 Current identity validation and principal lifetime

Owning requirements: [ID-01–ID-06](02-PRINCIPAL-AND-TRUST-CONTRACT.md).

### 4.1 Request, authority and strict response

Proposed operation: POST /internal/maps/v1/session/validate. Authenticate and
authorize the adapter caller independently of the human credential. Supply exact
contract version, configured Maps audience and unpredictable operation nonce;
the credential travels in the selected protected field/header. Reject redirects.

Java verifies the accepted credential and current account, person-session,
revocation and entitlement state using its existing authority. The requested
audience is a validation context, not proof of issuance for Maps. The inspected
Java token method does not emit the proposed Maps issuer/audience/key-ID profile.
D01/D03 must specify which credentials Java accepts for Maps and reject unrelated
ones; echoing the requested audience is insufficient.

| Proposed result | Required meaning |
| --- | --- |
| version, nonce | Supported version and exact operation binding |
| active | All required current checks completed successfully |
| authority, audience | Configured authority and enforced Maps validation scope |
| subject, session_id | Immutable subject and the credential's current bound person session |
| issued_at, expires_at, checked_at | Defined UTC precision/skew/equality; checked_at follows completion of required current checks |
| authentication | Verified strength, challenge time/freshness and bound session semantics |

Agree required/optional fields, duplicate-key and unknown-field rules, content
type, byte limits and finite failure schema. Omit phone/email/general roles unless
an explicit requirement needs them. Go checks peer identity, schema, nonce,
authority/audience, subject/session binding and time bounds before creating a
principal. Browser headers or JSON never construct that principal.

For the synchronous endpoint, keep the expected nonce in the local request context
and accept only its matching response before expiry/cancellation. No distributed
nonce database is implied. A transferable signed assertion instead needs explicit
algorithm/key policy, issuer/audience, canonical request binding, expiry and
replica/restart replay handling. The existing shared HMAC tuple cannot be assumed
to provide these properties; a verifier holding its mesh secret can also mint it.

### 4.2 One decision per request and the in-flight boundary

Create one immutable, unexported request context containing verified actor/session,
relay generation, current-check metadata and deadline. Principal resolution and
Origin/CSRF checks consume that same request context. Count the actual validation
calls; do not add gateway, mutation-guard or projection duplicates. A separate
request, explicit retry or queued job needs its own current decision. Authenticated
key metadata may be cached under rotation policy; positive account/session
decisions are not cached across requests.

Freeze maximum decision age at domain admission and commit, replica revocation
visibility and the permitted already-admitted interval. Java validation and a Go
commit are separate transactions. Do not promise zero post-revoke commits without
a protocol proving that ordering. New requests after authoritative revocation
visibility fail; in-flight operations follow the agreed freshness/deadline rule.
A stronger requirement needs an explicit fencing/acknowledgement protocol before
that scope is enabled.

Set Principal expiry to the earliest credential/person-session expiry, relay
expiry, agreed decision-freshness bound and remaining operation lifetime. When
privileged strength is carried, also cap it at verified challenge-freshness expiry.
Use monotonic elapsed time locally and agreed bounded UTC skew across services.
Complete Java calls before taking Maps row locks or database connections. Reject
old decisions after queue waiting; revalidate outside the transaction if needed.
Maps still locks current actor/grant state and checks principal expiry at commit.

### 4.3 Results and failures

| Outcome | Required behavior |
| --- | --- |
| Current and permitted identity | Continue to Maps resource authorization |
| Inactive/revoked/disabled/expired | Deny private work and clear affected UI |
| Wrong peer/audience/key, stale/replayed result or malformed contract | Refuse principal before domain work with finite error |
| Dependency unavailable | Private operation unavailable; no stale positive fallback |
| Bounded admission exceeded | Explicit overload with agreed retry guidance |
| Insufficient strength | Preserve the actual action policy; never infer publisher write access |

Expected inactive/denied decisions are completed answers, not dependency-breaker
failures. Preserve Maps existence-masking 404 behavior. Cancellation cannot undo
an already committed mutation; its lost reply remains an uncertain outcome.

## 5 Browser relay, cookies and concurrency

Owning requirements: [BR-01–BR-04](03-BROWSER-AND-SESSION-LIFECYCLE.md),
[BR-03 implementation](requirements/BR-03/Implementation/README.md).

The current Maps caller uses {base}api/v1/auth/*, colliding with Java's namespace.
J1 freezes the replacement and root/subpath rewrites before either owner changes
paths. Update OpenAPI and generated TypeScript callers together. Java's controller
supplies existing OTP/session/refresh/admin/logout schemas and safe test controls.
The historical Go BFF is OIDC-specific, process-local and does not store a Java
credential relay; reuse its security properties through an explicit adapter.

Sign-in starts at the permitted same-origin adapter, completes the Java challenge,
and creates/rotates the opaque cookie and relay generation. Cookies remain Secure,
HttpOnly, with explicit SameSite, host/path and lifetime. Reject duplicate/invalid
cookies and fixation. If root/subpath coexist on one host, choose noncolliding
cookie names/scope; Path alone does not isolate same-origin applications.
Production transport is HTTPS. Keep credentials out of URLs, redirects, Referer,
browser storage, errors and logs. Return paths remain under the configured base,
rejecting external/scheme-relative/encoded escapes.

Store the cookie-to-credential mapping with bounded protected storage, TTL,
eviction, restricted access, encryption/key custody and rotation. Hashing the
opaque cookie can protect its lookup key; hashing a needed bearer credential
cannot replace protected credential storage. Choose shared relay storage with
atomic generation checks or explicit process-local restart/replica sign-in loss.
Restored relay bytes cannot establish current Java authority.

Implement relay resolution in this order:

1. Under a short lock/atomic read, snapshot cookie-keyed state, credential reference,
   generation and expiry.
2. Release the lock before HTTP pool, Java, Redis or database waits. The existing
   BFF.current holds its global mutex across AccountActive; do not copy that shape.
3. Validate the snapshotted credential within the operation's whole-call deadline.
4. Compare generation and current local state before accepting the result. Logout,
   refresh replacement, actor swap, expiry or recovery makes a late result unusable.
   Never recreate a missing relay from that result.
5. Construct the immutable request context and reuse it for principal/CSRF checks.
   Coordinate refresh per session with bounded waiters and compare/update.

Inspect pruning/eviction cost before changing data structures. Existing local
1,024-session/256-pending limits are not a capacity rating. Exhaustion or eviction
requires bounded refusal/reauthentication, never stale authority.

BrowserSession retains available/authenticated/mfa booleans, and authenticated
subject, UTC expires_at and session-bound CSRF (current schema length 43). Compare
configured authority plus immutable subject for actor isolation. If same-subject
session replacement needs a public generation marker, expose only an opaque
noncredential marker through an agreed schema change. CSRF requires exact configured
PublicOrigin and the session-bound proof for cookie mutations; test missing,
hostile, duplicate and other-session values. Public wildcard asset CORS and private
credentialed CORS remain separate.

## 6 Refresh, passive polling and sign-out

Owning requirements: [BR-05](requirements/BR-05/Implementation/README.md),
[BR-06](requirements/BR-06/Implementation/README.md).

### 6.1 Lifetime and passive checks

The historical relay has 15-minute absolute and five-minute idle defaults.
BFF.current updates lastRead on every successful lookup, so passive polling can
keep the existing idle timer alive. Java refresh calls SessionRegistry.touch.
D04 explicitly defines which server-observed actions count as activity; passive
status/resource verification is proposed to remain read-only for idle and
challenge freshness. Never trust a caller timestamp to extend lifetime.

Refresh only when needed under the accepted expiry policy. It remains bound to
the same actor/person session and relay generation, with no absolute-lifetime or
challenge-age extension. Do not substitute Java's longer person-session lifetime
for the relay limits without the recorded contract change.

Visible responsive tabs check every five seconds and have one three-second
session-plus-resource deadline, giving the existing eight-second clearing bound.
SessionController currently performs session fetch then Promise.all for registered
scopes. Inventory all actual calls and bytes. Deduplicate only equivalent probes
inside that poll cycle using actor generation, resource/revision and action;
await their actual results. Bound fan-out/queues. If the full cycle cannot finish,
hide affected private state. A future batch-access API requires its own bounded
schema and per-item authorization/failure policy.

Jitter can schedule earlier within the maximum five-second interval, never extend
the bound. Hidden/offline hooks clear immediately; suspended processes cannot
promise timers. Server authorization remains independent of UI polling, and
already-delivered bytes cannot be recalled. Direct denial, delayed responses,
styles/remounts and restored drafts retain generation/current-resource checks.

### 6.2 Sign-out state machine

Use active, sign_out_pending, locally_signed_out and signed_out_confirmed states.
Set explicit sign-out intent before aborting and clearing private work. Polling,
visibility change, delayed refresh, reload or back/forward cache must not silently
reopen private UI. Only deliberate fresh sign-in can clear that intent. A persisted
intent flag/cross-tab notification, if used, contains no credential/private data
and supplies no authority.

Distinguish local UI clearing, server relay invalidation and confirmed Java
person-session revoke. Validate local cookie generation, Origin and CSRF without
requiring an available Java response. Atomically invalidate relay state/generation
and expire the cookie, then perform the owned Java session-specific logout. Return
local acknowledgement separately from upstream confirmation. Define a bounded,
protected reconciliation/retry reference if Java is unavailable; another session
is affected only by explicit logout-all.

Refresh/logout have one winner in the relay store. A late refresh cannot recreate
state; Java separately proves refresh-versus-revoke ordering across instances.
If the logout request never reached the relay, browser UI stays closed and reports
unconfirmed sign-out. It cannot claim an HttpOnly cookie or remote Java session
was invalidated. Preserve an explicit retry path for the original logout.

### 6.3 Uncertain writes and account changes

Forward exact method/body/idempotency key/If-Match unchanged. A lost reply may
follow a committed write. Keep the exact command hidden for its original actor
where current Maps policy permits, and offer explicit current-authorized retry or
local discard. Preserve its durable receipt; a new actor never inherits it.
Sign-out/account-switch cleanup follows each existing projection's policy. Never
replay mutations automatically at the gateway or silently under a new actor.

## 7 Maps authorization, privileged actions and audit

Owning requirements: [PM-01–PM-03](05-PERMISSIONS-AND-MACHINE-CLIENTS.md),
[BR-07](requirements/BR-07/Requirement/README.md).

Java establishes the current identity; Go retains actor approval and resource
read/edit/export/history/grant/revoke/publish authority. A Food Delivery ADMIN,
SERVICE identity, role string or phone/email match grants no Maps permission.
Historical actor migration needs an explicit reviewed mapping and authorization.
Parent/child reads and current grants remain in their owning transaction.

Current access.allowed requires MFA for every publisher mutation, including
create/edit, and the historical BFF has its own privileged-subject constraint.
Preserve this policy. Ordinary editor integration can proceed separately; a weak
publisher does not automatically gain ordinary write scope. Changing that action
matrix later is an explicit Maps policy change with tests.

Java ADMIN OTP purpose alone does not prove the agreed MFA semantics. Return
actual factor strength, challenge time, freshness, session binding and expiry.
Map only verified evidence to mfa and cap principal lifetime at challenge freshness.
Token refresh does not establish another challenge. Test create/edit/grant/revoke/
publish/withdraw separately at freshness boundaries, with grants and absent/stale/
replayed/other-session strength.

Maps owns locked authorization, keyed commands, immutable revisions, receipts and
transactional audit/outbox. Refusal before domain work has zero unauthorized effects.
A generic Redis duplicate marker is not a durable receipt. Narrowly bypass an
interfering shared filter only after exact domain replay protection is verified,
including actor/body/precondition mismatch and lost-reply cases.

## 8 Independent clients, jobs and quota ownership

Owning requirements: [MC-01](requirements/MC-01/Implementation/README.md) and
[MC-02](requirements/MC-02/Implementation/README.md).

Return supported human non-browser, service/operator and anonymous client modes.
Each enabled protected mode has explicit issue/rotation/revoke authority,
audience, identity kind, scope, expiry and resource mapping. Unsupported modes
remain inactive with their original variants identified. A service credential
never becomes an unrestricted human editor.

Current delivery.jobs stores issuer/subject/MFA/expiry, reconstructs jobIdentity
and rechecks Maps grants. It does not perform current Java session validation;
its machine path uses Maps-local credential/client tables. D08 must explicitly
migrate or fence that path when adopting Java authority.

Authenticate the worker and validate a Java-supported scoped delegation or
protected current-session reference before execution. Stored attribution or a
prior active=true result supplies no enduring authority. Perform external checks
outside domain locks, then check job/resource/recovery generation inside the
transaction. Unknown/revoked/expired scope cannot execute. Result download checks
the requesting current actor, current grant and result epoch again.

Current withMachine retains a transaction/client-row lock while work opens another
pool checkout. Refactor shared-database machine/grant/job work into one transaction,
or document a short bounded quota reservation with explicit overcount, rollback
and final security-fence semantics. Inner job and outer quota commits are not
atomic as currently composed. Prove one-connection progress and commit failures;
do not enlarge pools to hide the dependency or hold them while calling Java.

Quota keys use verified authority/subject or client plus a canonical operation
group. Root/subpath aliases share the same intended budget; distinct operations
stay separate. Physical gateway route IDs, token rotation, sessions, options or
additional connections cannot create extra allowance. The proposed cookie path
has no verified user at gateway ingress: apply coarse pre-auth connection/body/
IP/global admission there, then Go actor/cost admission after current validation.
Do not add duplicate Java checks solely to populate a gateway user key.

Return whether existing Go Controls are process-local and how replicas preserve
the total adopted limit. Use shared limits or a measured explicit partitioning
policy. MC-02 applies to browser J3 and independent-client J4. Verify alias/session/
rotation/replica bypass, trusted client-IP handling, finite 429 and cancellation.

## 9 Gateway transport, deadlines and dependency failure

Owning requirements: [GW-01–GW-05](04-GATEWAY-AND-TRANSPORT.md),
[FL-01](requirements/FL-01/Implementation/README.md).

The route matrix must include exact external/upstream method/path, authentication
owner, backend peer policy, canonical quota group, body/response limits, deadline
and cache policy at root and /maps-service/. The route inventory contains schema
candidates; actual handler mounts must be proved. Avoid catch-all exposure.

Strip externally supplied identity/signature/session/fingerprint headers before
policy decisions. Reject duplicate/conflicting credentials and encoded-path
ambiguity, legacy signature bypass, credential query fallback and direct backend
peers. Define OPTIONS and canonical method/path behavior in the same route policy.
Host/Forwarded/X-Forwarded values cannot choose upstream, authority, audience or
callback origin. Use configured public HTTPS origin/base and bounded trusted
cross-hop correlation.

Preserve public GET/HEAD/OPTIONS, byte ranges/If-Range, ETag/304, compression,
Content-Type/Encoding/Vary, complete style/glyph/sprite URLs and release IDs.
Private responses remain no-store and current-grant isolated. Immutable retained
public assets do not authorize withdrawn mutable publication or revoked private
content. Safe links omit private selection/camera state.

| Layer | Required budget relationship | Evidence |
| --- | --- | --- |
| Browser freshness cycle | Session fetch plus all probes/decode within three seconds | Actual timeout, oldest check age and private cleanup |
| Go operation | Earliest caller/operation deadline | Identity, domain and response work fit together |
| Java validation | Proposed whole-call ceiling two seconds, clipped by remaining budget | Admission/acquire/DNS/TLS/check/body/decode all included |
| Downstream calls | Actual connect/read/attempts within validation budget | Winning settings, attempts and cancellation |
| Gateway | Bounded admission/forwarding/result delivery | Slow acquisition/body, disconnect and resource release |

The two-second failure ceiling is not a successful-request latency allocation.
D06 freezes measured success p95/p99 inside adopted end-to-end targets. Shared
500 ms connect/2,000 ms read/three-second limiter defaults need a scoped effective
override or documented alternative. Config Server/imported defaults can supersede
local values. Verify actual breaker IDs and client versions; route/global timeout
units differ and a negative route timeout can disable a global limit.

Expected inactive/denied/insufficient-strength responses do not trip a global
dependency breaker. Classify unavailable dependencies, malformed trusted responses
and overload separately; inspect wrapped failures. Count real attempts across
Feign, load balancer, gateway and application. No transparent mutation retry;
any permitted read retry has finite attempts inside the original deadline.

Keep reactive event loops free of blocking network/database work. Reuse configured
HTTP clients/pools; bound acquisition, connections, queues and any required executor.
Reserve public-serving capacity during private saturation. A shared Redis rate
limiter requires an explicit bounded outage policy; route separation alone does
not establish public independence. Test invalid-credential floods, cache loss,
circuit recovery and cancellation while valid-user/public work continues.

## 10 Shared Java code, SOLID and compatibility

Select the smallest compatible existing module set. Keep controllers thin, service
peer authentication distinct from human validation and domain authorization, and
small typed contracts between Java and Go. Ports/adapters fit transport boundaries;
a browser facade and explicit lifecycle states fit relay behavior. Use transaction/
receipt/outbox patterns for Maps changes. Add abstractions only for actual variation
or test boundaries, preserving substitution of failure/time/cancellation semantics.

| Reuse candidate | Required adaptation/verification |
| --- | --- |
| IdentitySigning and service interceptors | Scoped caller trust; separate human credential; no mesh-HMAC assumption at Go |
| Verified caller request attribute | No stale thread context, missing caller or mixed tuple propagation |
| HeaderConstants and DTO conventions | Strict generated cross-language schema, bounded fields and duplicate rejection |
| CommonSecurityConfig and endpoint guards | Real runtime default-deny coverage; cookie CSRF remains at the browser boundary |
| IdempotencyFilter | Exact method/path composition with durable Maps replay |
| Configuration/resilience | Winning properties, actual breaker, finite attempts and safe denial classification |
| Logging/errors | Safe fixed codes, trusted correlation and redaction through all layers |
| common-test | Reuse actual endpoint/resource-binding tests and nonzero named assertions |

common-web includes servlet/Redis/Feign/ORM dependencies; ApiGateway is reactive.
Do not import incompatible servlet machinery. Prove database-free startup under
the actual auto-configuration exclusions where required. Contract-test disables
some real filters, so generated contracts need companion runtime security tests.
Record resolved installed/packaged JAR hashes; source alone cannot identify an
older SNAPSHOT build. Preserve default Food Delivery compatibility.

The general organisation policy has cached/stale operational behavior and SERVICE
allowance; Maps current identity/grants do not inherit them. Reuse strict checks
and transaction patterns within the Maps contract. JVM heap sizing must include
measured non-heap, direct buffers, threads, GC and RSS inside the shared budget.

## 11 Performance and capacity acceptance

Use the complete [performance requirement](requirements/GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md)
and [measurement plan](requirements/GW-05/Implementation/PERFORMANCE-AND-CAPACITY.md).
All twelve adopted latency rows, payload/cache boundaries, additional browser
budgets and error limits remain in the owning workload contract.

The adopted small pilot is 20 dynamic operations/s, 200 logical tiles/s and 25
concurrent interactive sessions on the target four cores, 24 GB RAM and 200 GB
disk. Dynamic rates are postal 6/s, route 5/s, search/geocode/POI 4/s, area/metadata
reads 3/s, writes 1/s and bounded advanced work 1/s. Logical tiles, browser HTTP,
archive range reads and cache/origin traffic are different populations. Browser
tabs/polling, login/refresh, jobs and recovery add separately measured demand.

Measure actual validations per operation plus visible tabs divided by the
five-second interval multiplied by session/resource validation calls. For example,
25 tabs with six protected probes plus one session check imply 35 validations/s;
three protected reads and one write add four more. This 39/s illustration assumes
those probes and single validation per request; it is not measured capacity.

Measure component cost, paired full-path distributions, cold/warm/hotspot cases,
poll bursts, all queues/pools and shared Java/Go/DB/cache/engine/log/build resources.
Use open arrivals and scheduled-versus-sent/completed/dropped accounting. Keep
successful/denied/overloaded/failed/canceled distributions separate, retain sample
counts, and aggregate compatible histograms rather than averaging percentiles.

The original smoke is 425 tiles/50 postal/20 routes/5 writes per second for 60
seconds with zero 5xx assessed honestly. Dynamic unexpected-5xx/timeout fraction
must be below 0.005; correctness/ACL errors and lost acknowledged writes are zero.
Build isolation also requires zero normal-traffic 429, at most 20% p95 increase
and all absolute endpoint targets. Stress shedding has its own declared window.

P14-T004/T005/T006/T007/T017/T018/T020/T021/T023 retain exact original smoke,
30-minute rated, stress/recovery, eight-hour soak, cache failure, build interference,
scaling, cost and changed-input criteria. P13-T011 stays in its existing deferred
issue queue. A short component result cannot close these originals.

Browser targets include first usable viewport p75 3,000/p95 5,000 ms under the
adopted network/CPU profile and mobile frame p95 33 ms. Include login-to-editable,
poll cost, long tasks, retained memory and public startup during private outage
at both hosting paths. Reuse prior proof only if exact final inputs/scope match.
Monthly availability and RPO/RTO objectives require separate evidence. Capacity
remains unrated until actual declared-environment gates pass.

## 12 Rotation, replicas, recovery and rollback

Owning requirements: [FL-02 and RC-01–RC-04](06-FAILURES-AND-RECOVERY.md).

Return key/certificate rollout, overlap, emergency retirement, verifier cache,
clock and mixed-version behavior. Verify current logout/disable/revoke visibility
on every gateway/identity/adapter replica. Wrong/unknown/retired keys, expired peers,
corrupt configuration and unavailable authority close private access.

After point-in-time restore, protected scopes start closed. Reconcile independently
durable current Java account/session/key/entitlement history with Maps grant,
publication/control withdrawal and graph-binding state. Replay ordering, integrity,
retention and continuity must cover acknowledged changes beyond the restore point.
Invalidate relay/cache/job generations across all serving instances. Old credentials
and queued prior decisions fail; only verified scopes may reopen.

When history is unavailable, use an existing independently authenticated administrator
capability for explicit resource/scope approval under the adopted policy. Record
actor, challenge, scope, generation, expiry, reason, audit and cancellation. No
unchecked global recovery flag or second admin identity store. Unknown scopes stay
closed while independently verified scopes can reopen.

Measure incident point, chosen recovery point, lost acknowledged writes, data
restore time and security-reconciliation time separately. Local drills are not
production RPO/RTO ratings. Rollback uses an exact compatible artifact/profile,
stops new affected work, drains/cancels owned requests and preserves acknowledged
writes plus current revocation/grants. No schema downgrade or credential revival
is implied.

## 13 Delivery sequence and readiness exits

Follow [the delivery mapping](08-DELIVERY-AND-ACCEPTANCE-MAPPING.md), preserving
stable P05-W01–W05 dependencies and original scenario criteria.

| Batch | Input and owner | Required exit |
| --- | --- | --- |
| J0 | Implementing agent, current branch source/tests and this packet | All 34 capabilities, source drift, shared modules and exact unsupported scopes assessed |
| J1 | Producer and consumer contracts, J0 | One versioned contract covering D01–D10, mounted-route ownership, time/freshness, relay, quotas and action policy |
| J2 | Implementing agent, J1, Java PR review | Current validation, two actors, trust/negative checks, revoke/refresh/failure consistency, component cost and default-profile compatibility |
| M1 | Maps owner, usable J2 build | Strict request-local principal, relay concurrency, bounded current decision and actual Java-to-Go current-grant proof |
| J3 | Both owners, J2/M1 | Actual browser login/refresh/logout, passive checks, failed-sign-out states, alias/actor quotas, root/subpath, public transport and uncertain-write recovery |
| J4 | Both owners, supported challenge/client contract | Publisher policy/freshness, independent-client scope and current job delegation with local-client/pool transition |
| J5 | Both owners, J3 and applicable J4 | Rotation, replica/partition/cache/job/PITR behavior and verified/unknown-history scope recovery |
| M2 | Maps owner and required Java/operator evidence | Full original acceptance, exact-current performance/security evidence and reconciled remaining obligations |

Before each batch, record ready dependencies, full original assertions if targeted,
existing coverage and exact-current reuse, changed files, owned fixtures, measured
headroom and expected runtime. Group compatible changes; serialize heavy suites
within host limits. A partial mode remains visibly unfinished while ready modes
continue. At an original delivery boundary, run the repository's acceptance
preflight/finish process and reconcile ledger, owning checklist and progress.

## 14 Verification, evidence and handoff

[JT-01–JT-22](07-VERIFICATION-AND-EVIDENCE.md) cover current success and strict trust,
malformed/forged/expired inputs, in-flight revocation, logout/refresh races, public
independence, quota aliases, current job delegation, weak/stale privilege, lost
replies, recovery, privacy, default-profile compatibility and supply chain.

Reuse existing tests and fixtures before adding distinct cases. Required concurrency
checks include held A verification while B/logout progresses, one current check
per request, full polling deadlines, failed logout with reload, one-connection job
progress and invalid-user traffic that cannot open a dependency breaker. Test
actual Java/Go/browser composition; generated contracts, mocks and fixed principals
retain their separate scope.

Return exact commands, UTC times, source/config/JAR/binary/image hashes, nonzero
named assertions, raw results, first failures and selective retries. Record
operation/stage/safe cause/duration and trusted correlation. Never expose tokens,
OTPs, cookies, arbitrary exceptions, private geometry/metadata, raw query URLs,
phone/email or SQL arguments. Actor/session/resource values are not metric labels.
Use isolated fixture credentials and retain them only through the approved runtime
mechanism. Clean owned fixtures on completion/cancellation and preserve failures.

Return Java SBOMs, dependency/JDK/runtime/platform identities, license/support and
finding dispositions. Mandatory unresolved security issues retain the adopted
launch gate; no implicit waiver. Maps container findings and Java findings remain
separately owned. External DNS/TLS and independent operator rehearsal need their
own evidence. Production readiness does not follow from documentation or ordinary
identity integration.

Use the response template for procedure-specific changes to document the
supported contract, exact tested branch revisions, build/fixture commands and
review handoff. OIDC-specific P05-T032 remains conditional on choosing
OIDC; the default Java OTP/session design still requires challenge replay,
actor/session binding, safe return paths and current denial. Original completion
counts change only when complete original procedures pass.
