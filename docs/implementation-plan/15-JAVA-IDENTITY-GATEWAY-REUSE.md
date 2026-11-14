# Reuse the existing Java identity and API gateway

Current integration design revision 5, 4 November 2026. This revision integrates
the user-supplied shared practices and actual CommonLibrary source into the
existing Java-reuse decision.

## Current detailed plan

Use [the complete implementation plan](../integration/java-identity-gateway/00-IMPLEMENTATION-PLAN.md)
and [Java-agent response template](../integration/java-identity-gateway/09-JAVA-AGENT-RESPONSE.md).
They define current architecture, decision records, requirement IDs, delivery
batches and evidence. Proposed wire and deployment choices require a documented
contract between the owning agents.

The inspected Java repositories are IdentityService, ApiGateway and
IdentitySigning under /Users/parthureddy/Documents/Food Delivery.nosync.
CommonLibrary and its actual module dependencies are reused where appropriate.
Use the [14 November integration branch workflow](20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md)
to implement and test required cross-repo changes and submit them to the Java
agent for review. Go remains responsible for Maps domains, and TypeScript for
the browser.

## Detailed requirement folders

The [34 individual pairs](../integration/java-identity-gateway/requirements/README.md)
contain a Requirement and an Implementation folder for every ID. Their coding
plans refer to current Java/Maps source and the supplied shared practices.
The [engineering/security baseline](../integration/java-identity-gateway/12-ENGINEERING-AND-SECURITY-BASELINE.md)
describes the applied SOLID principles, microservice boundaries and security
references.

## Architecture and authority

Browser requests enter Java ApiGateway. Declared public Maps delivery retains
its independent route. The browser adapter holds the Java credential server-side
behind an opaque cookie. Exact gateway browser routes delegate authentication
to the guarded Go adapter; the legacy bearer filter cannot resolve this cookie.
Each protected operation resolves current Java
authority through the agreed authenticated contract, then Go checks current
Maps approvals and resource grants.

The current reference proposal uses an internal current-validation endpoint,
scoped service authentication and explicit human credential/session input.
CommonLibrary's internal Feign calls create SERVICE identity and clear the
human tuple. That behavior must be included in the endpoint design.

The shared HMAC tuple and service identity can support Java mesh behavior,
subject to the reviewed peer/scope policy. Maps needs agreed audience,
freshness, current account/session validity and request/result binding.
A scoped signed assertion is an assessable alternative.

The 34 requirement IDs remain in
[the register](../integration/java-identity-gateway/10-REQUIREMENT-REGISTER.md).
D01 through D10 in the detailed plan record the choices to freeze.

## Existing components and scope

| Responsibility | Existing owner or implementation |
| --- | --- |
| Account creation, OTP/challenges, credentials and person sessions | Java IdentityService |
| External routing, coarse credential checks and trusted forwarding | Java ApiGateway |
| Shared Java signature verification, caller propagation and test helpers | IdentitySigning and compatible CommonLibrary modules |
| Browser credential relay and Go trusted-principal adaptation | Maps adapter after contract agreement |
| Maps editor/publisher approval, resource grants and mutation invariants | Existing Go domains |
| Private rendering, current-resource checks and explicit recovery | Existing TypeScript browser |

The application reuses the established account/token/session authority and
generic Java gateway. The prior Keycloak/OIDC and fixed-principal fixtures
retain their historical engineering scope. They do not establish the combined
Java path.

Food Delivery roles, SERVICE identity and phone/email equality do not confer
Maps resource permission. Privileged actions need current Maps authority and
the agreed authentication-strength evidence.

## Stable work packages and dependencies

The original tracker entries, dependencies and execution status are retained.

| Work | Deliverable | Exact dependencies | Recorded status |
| --- | --- | --- | --- |
| P05-W01 | Integrate existing Java IdentityService and ApiGateway with Maps browser sessions and trusted principals | P03-W02, P03-W03 | in_progress |
| P05-W02 | Map verified Java identities to existing Maps ownership, grants and separate publisher permissions | P05-W01, P00-W02 | in_progress |
| P05-W03 | Integrate gateway identity with protected Maps API, tile, search, export, history, jobs and required machine access | P05-W02 | in_progress |
| P05-W04 | Compose Java gateway controls with existing Maps audit, CSRF/CORS and operation limits | P05-W02 | in_progress |
| P05-W05 | Verify combined Java identity/gateway and Maps revocation, account state, cache isolation and recovery | P05-W03, P05-W04 | in_progress |

Delivery batches refine execution inside those obligations. They do not replace
the dependency graph or mark a work package complete.

## Delivery sequence

1. J0 returns current capabilities, source/build identity, existing tests and all requirement assessments.
2. J1 freezes one schema, principal, internal trust, namespace, cookie, failure and time contract.
3. J2 implements and verifies ordinary current identity in the Java-owned services.
4. M1 wires the shared Go principal and existing Maps grants to that actual Java path.
5. J3 verifies browser/gateway root/subpath login, lifecycle, public transport and durable write recovery.
6. J4 verifies enabled privileged and independent-client scopes.
7. J5 verifies failures, rotation, replicas, caches/jobs and identity-aware recovery.
8. M2 executes remaining complete original procedures and reconciles evidence and progress.

Each batch has complete inputs, outputs and observable exit conditions in
[the delivery plan](../integration/java-identity-gateway/08-DELIVERY-AND-ACCEPTANCE-MAPPING.md).
Continue ready independent work while naming the exact unsupported variant.

Runtime integration proceeds when the owning agent supplies its usable
contract/build and the user's existing readiness sequence reaches that stage.

## Required reuse and integration decisions

Return selected module/JAR identities and actual effective configuration.
common-web brings servlet/Redis/Feign/ORM dependencies, so reactive Gateway
compatibility requires its own profile/startup review.

Reconcile inherited Feign timeouts with the proposed two-second total validation
budget and the existing Maps browser deadline. Prove the actual breaker name,
wrapped errors, number of attempts and cancellation.

Maps exact-command retries depend on transactional receipts. Assess a narrow
existing duplicate-filter bypass where needed and prove changed-actor/body/
precondition rejection. Keep current resource authorization in the domain
transaction.

Adapt shared logging/errors to Maps safe finite fields and trusted correlation.
Return current and Config Server routing/RBAC behavior, per-route quotas and
public asset byte/header semantics.

## Verification and original procedure handling

Use existing Java and Maps tests at their exact scope before expanding coverage.
JT-01 through JT-22 describe distinct trust, lifecycle, browser, domain,
failure and compatibility observations. The contract-test profile disables
some real security filters. Actual authentication needs the runtime chain.

P05-T001 through P05-T031 keep their original outcomes. OIDC-specific P05-T032
is conditional on selecting OIDC. The default Java OTP/session path still
proves challenge replay, session/account binding, safe returns and zero
unauthorized domain effects. Historical P05-T009/T010 remain at their recorded
fixture scope until fresh Java variants are verified.

Use isolated owned instances/accounts and measured resource budgets. Supply
safe commands, exact hashes, first failures, selective retries and cleanup.
Full production, source, rated-capacity, external TLS and operator assertions
retain their actual independent prerequisites.

## Current evidence and historical design

The source inventory records inspected files and the response template records
the Java agent's actual supported capabilities. A generated design or passing
component suite does not supply combined acceptance.

Earlier versions of this amendment and the detailed packet are preserved in
[the rewrite baseline](../../evidence/integration/java-plan-rewrite/20261104T041657.273387Z/before/).
Original source documents, scenario catalogues and checked history remain
owned by their existing records. The current plan makes no acceptance-count
change.
