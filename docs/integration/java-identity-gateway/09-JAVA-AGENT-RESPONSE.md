# Response template for the Java agent

Revision 5. Complete this template against the implementation plan and paired folders.

Copy this file into your return folder and fill it in. Preserve requirement IDs
from [the register](10-REQUIREMENT-REGISTER.md). Reference files rather than
pasting credentials or long raw logs.

## 1 Current implementation

| Item | Return |
| --- | --- |
| Assessment date and owner | To fill |
| IdentityService revision and relevant dirty diff | To fill |
| ApiGateway revision and relevant dirty diff | To fill |
| Shared signing/CommonLibrary revisions | To fill |
| JDK, Maven, runtime and deployment architecture | To fill |
| Current contract/schema version | To fill |
| Existing tests inspected and reusable proof | To fill |
| Differences from source-inventory.json | To fill |

## 2 Requirement assessment

Use one of existing_verified, existing_unverified, can_implement,
supported_with_constraints, cannot_support, needs_decision or not_applicable.
For not_applicable, explain the boundary and remaining affected variant.

| Requirement ID | Status | Existing implementation/test | Proposed work or alternative | Constraint/reason | Evidence | Delivery dependency |
| --- | --- | --- | --- | --- | --- | --- |
| [ID-01](requirements/ID-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [ID-02](requirements/ID-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [ID-03](requirements/ID-03/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [ID-04](requirements/ID-04/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [ID-05](requirements/ID-05/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [ID-06](requirements/ID-06/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [BR-01](requirements/BR-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [BR-02](requirements/BR-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [BR-03](requirements/BR-03/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [BR-04](requirements/BR-04/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [BR-05](requirements/BR-05/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [BR-06](requirements/BR-06/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [BR-07](requirements/BR-07/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [GW-01](requirements/GW-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [GW-02](requirements/GW-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [GW-03](requirements/GW-03/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [GW-04](requirements/GW-04/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [GW-05](requirements/GW-05/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [PM-01](requirements/PM-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [PM-02](requirements/PM-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [MC-01](requirements/MC-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [MC-02](requirements/MC-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [PM-03](requirements/PM-03/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [FL-01](requirements/FL-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [FL-02](requirements/FL-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [RC-01](requirements/RC-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [RC-02](requirements/RC-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [RC-03](requirements/RC-03/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [RC-04](requirements/RC-04/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [EV-01](requirements/EV-01/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [EV-02](requirements/EV-02/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [EV-03](requirements/EV-03/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [EV-04](requirements/EV-04/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |
| [EV-05](requirements/EV-05/Requirement/README.md) | Pending | To fill | To fill | To fill | To fill | To fill |

For each row, consult its sibling Implementation folder and identify current
support, the smallest compatible code change and actual evidence. The complete
[folder index](requirements/README.md) and
[engineering/security baseline](12-ENGINEERING-AND-SECURITY-BASELINE.md)
provide the design references.

## 3 Chosen identity contract

| Decision | Return |
| --- | --- |
| Validation endpoint, assertion or direct scoped JWT plus current check | To fill |
| Exact API schema and version | To fill |
| Authority, audience and stable subject mapping | To fill |
| Service authentication on both internal hops | To fill |
| Credential and person-session binding | To fill |
| Account, session, entitlement and revoke checks | To fill |
| Positive/negative cache semantics and maximum stale acceptance | To fill |
| Algorithms, keys, overlap, emergency revoke and skew | To fill |
| Request/result size, deadline, concurrency and cancellation | To fill |
| Nonce/request binding and replay rules | To fill |
| Typed inactive/unavailable/error examples | To fill |
| Accepted credential types and enforced Maps audience eligibility, including current legacy-token limits | To fill |
| Current-decision age, principal expiry, replica visibility and in-flight revoke/commit boundary | To fill |
| Request-local nonce/result reuse and validation count; assertion replay rules if chosen | To fill |

## 4 Browser and gateway contract

| Decision | Return |
| --- | --- |
| Browser adapter owner | To fill |
| Root and subpath route table | To fill |
| Resolution of /api/v1/auth/* collision | To fill |
| Cookie ownership, attributes, storage and rotation | To fill |
| Login/OTP/refresh/logout request and response schemas | To fill |
| CSRF/origin/CORS/return-path rules | To fill |
| Header sanitation and direct-backend prevention | To fill |
| Public map dependency separation and asset behavior | To fill |
| Safe forwarded context and cross-hop correlation | To fill |
| Mutation retry/idempotency and operation limits | To fill |
| Authentication owner and exact filter order for public, delegated cookie, lifecycle, client and internal routes | To fill |
| Relay snapshot/unlock/validate/compare-generation and protected store/replica behavior | To fill |
| Passive poll versus activity/refresh, scope fan-out and whole-cycle deadline | To fill |
| Local/upstream logout acknowledgement, bounded failure retry, reload/cross-tab and late-refresh behavior | To fill |
| Canonical operation quotas across aliases, cookie-path actor admission and distributed total cap | To fill |

## 5 Supported actors and limitations

State which test actors can be created, by which isolated command, and what
current lifecycle controls are available. Explain privileged strength and
independent-client limitations. Return the existing publisher action matrix,
verified factor/challenge time and freshness-to-principal-expiry mapping. Ordinary
editor capability must be assessed separately from weak-publisher writes.

For jobs, return current initiating-user delegation, separate worker scope,
execution/download checks, local Maps credential migration and the transaction
or bounded-reservation protocol that avoids nested pool acquisition. Name any
permanent unsupported capability and
its compatible alternative or still-blocked original procedure.

## 6 Recovery and operations

State restart persistence, replica invalidation, outages, rotation and PITR
security-history guarantees. Explain unknown-history reapproval and who can
perform it. Include exact startup/readiness/fault/teardown commands, bounded
ports/resources and approved secret file roles without actual secret values.

## 7 Evidence index

| Requirement/test IDs | Command | Result/scope | Source/config hashes | Raw artifacts and SHA-256 | First failure/retry | Remaining gap |
| --- | --- | --- | --- | --- | --- | --- |
| To fill | To fill | To fill | To fill | To fill | To fill | To fill |

Include Java-only and actual combined execution separately. Supply default
Food Delivery compatibility proof, SBOM/license/support/architecture findings
and rejected/accepted candidate identities with explicit gate decisions.

## 8 Ready for Maps integration

List the exact contract/version and smallest ready scope, commands to start it,
two-actor fixtures, revoke/disable controls, expected outcomes and known limits.
List changes that Maps must make after contract agreement. Identify the next
Java-owner work and any actual user-only decision with its reason.

## 9 Existing CommonLibrary and practices assessment

| Decision | Return |
| --- | --- |
| Selected CommonLibrary modules/classes and resolved JAR hashes | To fill |
| Reactive ApiGateway compatibility and servlet module boundaries | To fill |
| SERVICE caller authentication and separate human credential validation | To fill |
| Shared HMAC trust scope and alternative for the Go boundary | To fill |
| Current request attribute and asynchronous caller propagation | To fill |
| Effective Config Server/platform/service configuration and timeout budget | To fill |
| Durable Maps idempotency replay through any shared duplicate filter | To fill |
| Strict current authorization versus cached/stale policy | To fill |
| Trusted correlation, safe error projection and log privacy changes | To fill |
| Existing tests reused and actual runtime-security profile evidence | To fill |
| JVM/non-heap measurements and packaged artifact identity | To fill |

[Inspected reuse candidates and constraints](11-EXISTING-PRACTICES-AND-COMMONLIBRARY.md).

## 10 Contract decisions and delivery status

| Decision | Selected option and reason | Constraint or alternative | Owner | Evidence |
| --- | --- | --- | --- | --- |
| D01 | Pending | To fill | To fill | To fill |
| D02 | Pending | To fill | To fill | To fill |
| D03 | Pending | To fill | To fill | To fill |
| D04 | Pending | To fill | To fill | To fill |
| D05 | Pending | To fill | To fill | To fill |
| D06 | Pending | To fill | To fill | To fill |
| D07 | Pending | To fill | To fill | To fill |
| D08 | Pending | To fill | To fill | To fill |
| D09 | Pending | To fill | To fill | To fill |
| D10 | Pending | To fill | To fill | To fill |

| Batch | Ready capability/build | Actual test scope | Remaining assertion | Next owner |
| --- | --- | --- | --- | --- |
| J0 | Pending | To fill | To fill | To fill |
| J1 | Pending | To fill | To fill | To fill |
| J2 | Pending | To fill | To fill | To fill |
| M1 | Pending | To fill | To fill | To fill |
| J3 | Pending | To fill | To fill | To fill |
| J4 | Pending | To fill | To fill | To fill |
| J5 | Pending | To fill | To fill | To fill |
| M2 | Pending | To fill | To fill | To fill |

Use [the implementation plan](00-IMPLEMENTATION-PLAN.md) and
[delivery definitions](08-DELIVERY-AND-ACCEPTANCE-MAPPING.md) for the meaning
of each decision and batch. A proposed or implemented capability needs its own
actual evidence before the corresponding runtime assertion is marked verified.

## 11 Performance return

| Measurement or decision | Return |
| --- | --- |
| Agreed successful current-validation p95/p99 allocation within endpoint budget | To fill |
| Failure cutoff, queue/pool/acquire limits and parent cancellation | To fill |
| Actual validations and Redis/SQL calls per protected operation | To fill |
| Session polling, registered resource probes, login/refresh and resume bursts | To fill |
| Full operation and paired Java boundary p50/p95/p99/max | To fill |
| Offered, admitted, completed, dropped/unsent, rejected and canceled work | To fill |
| Reused HTTP clients, keep-alive/TLS and cold key/connection behavior | To fill |
| JVM heap/non-heap/GC/event-loop and shared deployment headroom | To fill |
| Stampede, overload, outage/recovery and replica-loss observations | To fill |
| Exact artifact/configuration/workload identities and original gate scope | To fill |
| All adopted endpoint/browser/error/correctness targets and 20-dynamic-rps/200-logical-tile-rps/25-session pilot accounting | To fill |
| Expected-denial breaker classification, acquisition/body/whole-call deadline and public resource/limiter independence | To fill |

[Performance requirements](requirements/GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md).
