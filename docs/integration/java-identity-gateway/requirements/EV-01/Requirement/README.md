# EV-01 Requirement — Reuse existing tests and add distinct missing checks

## Outcome

Every distinct security and integration assertion has relevant existing or new evidence, with real runtime filters exercised where needed.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J0, J1, J2, M1, J3, J4, J5, M2.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [EV-02](../../EV-02/Requirement/README.md), [EV-03](../../EV-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Map each requirement and risk to current Java/Maps test bodies.
2. Identify unique assertions and compatible exact-current prerequisites.
3. Select the smallest affected regression plus required original gates.
4. Run real security chains and combined requests at their proper layer.
5. Record nonzero assertions, failures, retries and remaining variants.

## Flow diagram

```mermaid
flowchart TD
  N1["Map each requirement and risk to current Java/Maps test bodies"]
  N2["Identify unique assertions and compatible exact-current prerequisites"]
  N3["Select the smallest affected regression plus required original gates"]
  N4["Run real security chains and combined requests at their proper layer"]
  N5["Record nonzero assertions, failures, retries and remaining variants"]
  N1 --> N2
  N2 --> N3
  N3 --> G{"Required conditions verified"}
  G -->|Yes| N4
  N4 --> N5
  G -->|No or unavailable| R["Refuse the dependent result and retain the exact remaining condition"]
```

The diagram is the required behavior flow. Exact protocol, component and
configuration choices are defined by the agreed contract.

## Detailed contract constraints

Inspect Java identity/session/entitlement/signing/gateway tests before expanding
coverage. Map each requested assertion to a current test. Extend an existing
test where clear. Add a separate test for a distinct boundary, fault or useful
failure diagnosis. Return this selection and expected runtime before a heavy run.

The Java owner first proves its actual contract and component behavior. Maps
then wires the returned contract and runs actual Java-to-Go-to-browser journeys.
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

## Required observation matrix

| Test ID | Actual stimulus | Required observation |
| --- | --- | --- |
| JT-01 | Valid credential and current actor/session | Exact authority/subject/session/audience verified |
| JT-02 | Wrong issuer/audience/algorithm/signature/key | Denied before protected domain work |
| JT-03 | Expiry/not-before/skew boundaries | Before/equality/after follows documented time policy |
| JT-04 | Duplicate/mistyped/missing security fields and oversized input | Finite typed refusal within limits |
| JT-05 | Forged/duplicate headers, legacy signature, URL credential | Cannot establish Maps principal |
| JT-06 | Direct Go/internal validation call from an untrusted peer | Denied by service authentication |
| JT-07 | Replayed/stale result or request-context mismatch | No accepted principal or domain side effect |
| JT-08 | Logout, revoke, disable and entitlement change | Current denial within documented propagation bound |
| JT-09 | Refresh and absolute session expiry | No resurrection or actor/lifetime expansion |
| JT-10 | Key rotation and certificate faults across replicas | Only documented keys/peers accepted |
| JT-11 | Identity/Redis/database outage and restart | Protected failure, public map independent, bounded resources |
| JT-12 | Root and subpath actual browser sign-in/logout | Correct cookie, return origin, CSRF, route ownership and cleanup |
| JT-13 | Two actors, grant/revoke and late replies | No cross-actor representation or stale permission |
| JT-14 | Real area/route/road/metadata write with lost reply | Exact keyed retry under current original actor, one acknowledged effect |
| JT-15 | Publisher absent/stale/insufficient challenge | Privileged refusal, ordinary editor scope preserved |
| JT-16 | Scoped client variants and heavy endpoint limits | No identity/path/options/connection quota bypass |
| JT-17 | Public GET/HEAD/OPTIONS/range/conditional/compression | Exact bytes/headers and declared credential behavior |
| JT-18 | PITR before revoke/withdrawal, then missing history | Closed scopes until current identity and Maps authority reconcile |
| JT-19 | Warm cache, queued work and killed serving instance | No stale private response or duplicate acknowledged write |
| JT-20 | Sensitive canaries through all real logs/errors/metrics | No credentials, private content or high-cardinality identity labels |
| JT-21 | Existing Food Delivery suite under default profile | Declared existing contract remains compatible |
| JT-22 | Exact runtime/image/library inventory and supply-chain gate | Reproducible identities, findings visible, no implicit waiver |

Return Java-only, combined service and rendered-browser results separately.
For each test, link the owning test body, command and actual outcome. An
unavailable mandatory fixture is an explicit gap.

## Observable acceptance examples

- No required endpoint is covered only by a total-count threshold.
- A missing/forged identity fails through the real filter chain.
- Zero selected tests and a mocked filter's empty 200 cannot count as authentication proof.

## Failure and recovery examples

- Input drift makes the run ineligible for current reuse.
- A failing first attempt remains visible when a selective retry passes.

## Result the other agent must return

State existing_verified, existing_unverified, can_implement,
supported_with_constraints, cannot_support, needs_decision or not_applicable.
Give the exact reason, current source/test evidence, supported alternative and
the affected acceptance example for any limitation.

Link actual non-secret schemas, time/error rules and passed/failed/blocked
results. The [Java response form](../../../09-JAVA-AGENT-RESPONSE.md) contains
this stable ID and the associated decision rows.

[Implementation plan](../Implementation/README.md) ·
[Requirement index](../../README.md)
