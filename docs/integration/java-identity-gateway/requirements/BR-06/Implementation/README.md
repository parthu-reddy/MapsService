# BR-06 Implementation — Freshness and rendered data

## Implementation target

Private maps, forms and pending results disappear when current access cannot be verified, and old asynchronous work cannot populate a new actor's view.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J2, J3. Contract decisions
D04 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [Session.tsx](</Users/parthureddy/Documents/MapsService.nosync/apps/web/src/Session.tsx>) | Current Maps browser refresh/generation and cleanup behavior |
| [access.go](</Users/parthureddy/Documents/MapsService.nosync/internal/access/access.go>) | Current Maps actor/resource authorization interface and transaction boundary |
| [revisions.go](</Users/parthureddy/Documents/MapsService.nosync/internal/areas/revisions.go>) | Current Maps area mutation, revision and durable receipt path |
| [IdempotencyFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/filter/IdempotencyFilter.java>) | Redis duplicate marker and narrow route bypass behavior |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Separate passive verification, server-observed activity and credential refresh; preserve explicit relay and challenge lifetime limits.
3. Inventory scope calls/bytes and deduplicate only equivalent actor-generation/resource/revision/action probes within the same poll cycle.
4. Bound probe fan-out and queue time within the existing five-second poll and three-second whole-cycle deadline; clear affected state on failure.
5. Preserve direct-denial, hidden/offline, stale-response and exact-command recovery behavior while testing idle expiry and resume bursts.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Passive checks, activity and freshness

SessionController.refresh currently performs GET session followed by Promise.all
on every registered scope. BFF.current updates lastRead on success, including
that passive poll. Therefore the historical five-minute idle threshold is not a
five-minute user-inactivity limit for a visible polling tab. Java AuthService
refresh also calls SessionRegistry.touch and rewrites the session collection.
Keep validation, activity accounting and credential refresh separate.

For D04, document the inherited 15-minute relay absolute and five-minute idle
limits and any agreed change; do not silently replace them with Java's longer
person-session lifetime. Proposed passive session/resource probes do not extend
idle or challenge freshness. Define which server-observed explicit operations
count as activity; never trust a browser-supplied timestamp to extend lifetime.
Refresh is scheduled only when needed under the accepted expiry policy, with
bounded per-session coordination and no absolute-lifetime extension.

Inventory active scope registrations, per-scope requests and decoded payload
bytes. First remove equivalent probes within one poll cycle, using a key that
includes actor generation, exact resource/revision and action. Preserve all
unique grant assertions and wait for the shared result. Bound probe concurrency
and total queued scopes; shed or clear when the whole cycle cannot finish.
If a batch-current-access endpoint becomes necessary, design it separately with
strict size, per-item scope and partial-failure semantics. It is not an assumed
existing Java or Maps capability.

Jitter may only schedule checks earlier within the maximum five-second interval;
it must not extend the eight-second responsive-tab bound. Record oldest successful
verification age and retained private payloads during failures. Test many scopes,
slow queue acquisition, simultaneous visible tabs, resume bursts and idle expiry
while polling continues. Preserve hidden/offline and direct-denial cleanup.

## SOLID and design pattern application

Generation-based cancellation and an explicit UI/session lifecycle coordinate async work. Durable command receipt handling remains in the existing domain transaction.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [testing-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/testing-standards.md>)
- [organisation-access-and-transaction-guards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/organisation-access-and-transaction-guards.md>)
- [token-renewal-and-long-lived-connections-2026-10-05.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Frontend/token-renewal-and-long-lived-connections-2026-10-05.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [IdempotencyFilterTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/filter/IdempotencyFilterTest.java>)
- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- A delayed old response cannot restore private geometry or metadata after logout/account swap.
- Same-key uncertain-write retry reaches the durable receipt under the original current actor.
- Suspended browser limits are stated while server-side authorization remains current.

- Polling alone does not extend the adopted idle/challenge lifetime, and each unique scope finishes within the whole-cycle budget or clears.

Required fault checks

- Direct 401/403/404 or unverifiable resource state hides every registered projection.
- Offline actor replacement discards the old actor's command state.

- Many scopes, slow acquisition or resume bursts cannot silently exceed the responsive-tab clearing bound or reuse another generation.

## Performance and capacity acceptance

Account for five-second visible-tab polling and all registered resource probes. Any merging or jitter must retain the documented cleanup bound.

[Detailed performance implementation plan](../../GW-05/Implementation/PERFORMANCE-AND-CAPACITY.md).

## Compatibility and delivery controls

Record the active profile, resolved module/JAR or Go binary identity, route and
schema changes, timeout/cancellation budget and affected caller list. Keep the
default Food Delivery contract under its compatibility tests. A reactive
Gateway change must use compatible runtime components.

For a failed candidate, leave the dependent scope fenced, retain the first
failure and return a specific correction or supported alternative. Any runtime
rollback must retain current session/resource revocation and acknowledged
domain mutations. Use owned isolated fixtures and measured host resources.

## Evidence and readiness exit

Return source/configuration and artifact SHA-256, exact safe command, UTC
start/finish, nonzero named assertions, raw evidence, first failure/retry links
and remaining affected cases. Keep credentials in the approved runtime
mechanism. Report the actual capability status in the
[response form](../../../09-JAVA-AGENT-RESPONSE.md).

Exit is this requirement's verified behavior in the returned contract and
profile. Original work-package or full procedure completion also requires the
[delivery and acceptance mapping](../../../08-DELIVERY-AND-ACCEPTANCE-MAPPING.md).
