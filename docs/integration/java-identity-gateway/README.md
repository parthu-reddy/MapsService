# Maps identity and gateway integration

Revision 5, 4 November 2026.

Start with the [detailed implementation plan](00-IMPLEMENTATION-PLAN.md).
Follow it in order for architecture, contract decisions, request/session flows,
performance, delivery batches and observable exit criteria. The behavior and
implementation details are incorporated into their owning sections and requirement
folders. There is no separate review document to apply.

The plan uses the existing Java IdentityService, ApiGateway and shared security
components, with a narrow Maps adapter and current resource authorization in Go.
The implementing agent assesses existing capabilities and implements needed
producer and consumer changes with exact branch verification. Follow the
[integration branch workflow](../../implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md)
for Java-agent review and evidence handoff.

## Requirement and Implementation folders

Use the [34 requirement pairs](requirements/README.md). Each stable ID
contains exactly a Requirement folder and an Implementation folder. The first
describes the detailed steps, diagram and acceptance examples. The second
identifies actual code, existing practices, SOLID/pattern choices, ordered
implementation and verification.

The [engineering and security baseline](12-ENGINEERING-AND-SECURITY-BASELINE.md)
records the shared design rules and consulted primary guidance.

## Documents

| Document | Purpose |
| --- | --- |
| [00 Detailed implementation plan](00-IMPLEMENTATION-PLAN.md) | Complete design and execution sequence |
| [01 Scope and current state](01-SCOPE-AND-CURRENT-STATE.md) | Ownership, inspected code and existing evidence |
| [02 Principal and trust](02-PRINCIPAL-AND-TRUST-CONTRACT.md) | Stable identity, service caller, user credential and current validation |
| [03 Browser sessions](03-BROWSER-AND-SESSION-LIFECYCLE.md) | Opaque cookies, namespace, CSRF, lifecycle and private-state recovery |
| [04 Gateway transport](04-GATEWAY-AND-TRANSPORT.md) | Route policy, effective configuration, limits, retries and public assets |
| [05 Permissions and clients](05-PERMISSIONS-AND-MACHINE-CLIENTS.md) | Resource authority, privileged scope, independent clients and durable mutations |
| [06 Failure and recovery](06-FAILURES-AND-RECOVERY.md) | Outages, rotation, replicas, PITR and scope reapproval |
| [07 Verification](07-VERIFICATION-AND-EVIDENCE.md) | JT-01 through JT-22, reusable tests, fixture ownership and evidence |
| [08 Delivery and acceptance](08-DELIVERY-AND-ACCEPTANCE-MAPPING.md) | J0 through M2, deliverables and original procedure mapping |
| [09 Java-agent response](09-JAVA-AGENT-RESPONSE.md) | Capability/decision/evidence return template |
| [10 Requirement register](10-REQUIREMENT-REGISTER.md) | All 34 stable assessment IDs |
| [11 Shared source assessment](11-EXISTING-PRACTICES-AND-COMMONLIBRARY.md) | Code-backed reuse choices and concrete constraints |
| [Individual pairs](requirements/README.md) | All 34 Requirement and Implementation folder pairs |
| [12 Engineering and security baseline](12-ENGINEERING-AND-SECURITY-BASELINE.md) | Applied SOLID principles, patterns, architecture compatibility and primary security guidance |
| [Source inventory](source-inventory.json) | Inspected source/reference identities |
| [Route inventory](route-inventory.json) | Extracted existing/candidate OpenAPI operations |
| [Requirement data](requirements.json) | Machine-readable assessment and delivery mapping |

## How to use the packet

Required outcomes describe behavior Maps must retain. Proposed designs identify
the starting architecture and negotiable wire choices. Observed source describes
the exact files in the inventory. Runtime support needs returned test evidence.

1. Read the complete implementation plan and the applicable Requirement/Implementation pairs.
2. Assess actual source and tests; fill all 34 requirements and D01–D10 in the response template.
3. Freeze the smallest supported ordinary-editor contract, including routes, lifecycle, budgets and failure behavior.
4. Execute J2, M1 and J3 with exact-current artifacts; then enable only supported J4/J5 modes.
5. Complete original M2 acceptance at its full scope and return evidence plus exact remaining variants.

Link actual schemas, effective configuration, packaged artifacts and tests.
Unsupported modes need exact affected variants and compatible alternatives.
Implementation and rated performance require actual runtime evidence.

Earlier JAVA-MAPS-01 through JAVA-MAPS-06 remain traceability aliases.
[The main reuse amendment](../../implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md)
and [historical handoff](../JAVA-CHANGE-REQUIREMENTS.md) point here for the current
design. Prior versions are retained in the documentation rewrite evidence.

## Identity and gateway performance

The [performance acceptance](requirements/GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md)
and [implementation/measurement plan](requirements/GW-05/Implementation/PERFORMANCE-AND-CAPACITY.md)
cover identity overhead, polling demand, pools, event-loop work, JVM/non-heap,
latency budgets and the complete original performance gates.
