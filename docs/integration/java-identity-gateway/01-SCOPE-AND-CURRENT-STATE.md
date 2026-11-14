# Scope, ownership and observed current state

## Ownership

| Owner | Responsibility |
| --- | --- |
| Java IdentityService | Stable account identity, sign-in/challenges, credential issuance and refresh, person sessions, revocation and account state |
| Java ApiGateway | External route policies, credential checks, header sanitation, authenticated downstream transport and safe forwarding |
| Java shared authentication/signing libraries | Existing cryptographic/session implementations, configuration and compatibility |
| Go Maps | Validate the agreed principal, maintain Maps actor approvals and resource grants, enforce domain invariants and transactional mutation audit/outbox |
| Maps browser | Shared sign-in entry, session display, cookie requests, public browsing and private representation cleanup |
| Operator | Adopt privileged policy, deployment origins, certificates, access and budget decisions, and independent incident rehearsal |

The Java roots are /Users/parthureddy/Documents/Food Delivery.nosync/IdentityService,
/Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway and
/Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning.
Inspect CommonLibrary and other shared dependencies where the actual build
requires them. Preserve existing Food Delivery compatibility.

Maps domain services remain Go and the browser remains TypeScript. Reuse the
existing Java account/session/gateway authority. Unrelated map-building Java code
is part of the Maps scope.

## Source observations on 4 November 2026

| Source | Observed behavior | Required assessment |
| --- | --- | --- |
| IdentityService AuthService token method | RS256 JWT includes UUID subject, phone, roles, sessionId, entitlement version ev, issued time and expiry bounded by absolute session expiry. This method does not set Maps issuer, audience or key-ID claims. | Explain how the final Maps verification path rejects cross-application credentials. |
| ApiGateway GlobalJwtAuthFilter | Checks an incoming legacy signed identity header before the normal token path. A query parameter named token is a credential fallback. The normal path uses entitlement and persisted-session checks. | Supply a Maps policy that excludes legacy/client-header and URL-token authority. Identify current checks reused. |
| ApiGateway PersonSessionVerifier | Validates the persisted session array, rejects duplicate IDs and invalid fields, distinguishes LOGIN and ADMIN and compares token expiry with absolute expiry. | Explain account state, missing-cache data, current time and outage behavior at the calling boundary. |
| IdentitySigning IdentityTokenService | HMAC-SHA256 covers userId, roles, phone, sessionId and issuedAt. It rejects absent and known development secrets. The payload lacks Maps audience, explicit expiry and request binding. | Supply the required Maps properties or an authenticated validation alternative. |
| Maps Session.tsx | Polls browser session state, performs bounded resource rechecks, hides private content on failure/account changes and uses same-origin cookies. | Preserve the user-facing contract through the final adapter. |
| Maps internal/identity | Existing opaque principal and historical OIDC/BFF fixture implementation. | Adapt this boundary to Java. Historical OIDC proof does not require Java to implement OIDC. |
| Maps internal/access | Identity is an in-process interface. Grants and actor approvals are checked transactionally. | Java establishes the actor. Maps decides current resource permission. |

Paths and hashes are in [the inventory](source-inventory.json). These are source
observations. Java-owner runtime execution is still needed.

## Existing Maps evidence and its limits

Maps has component/native fixture coverage for current grants, private overlay
cleanup, saved areas, exact export, road metadata, saved routes, same-account
uncertain-write recovery and public-link camera isolation. Its physical
PostgreSQL fixture restores lost grants/publication/control updates and replays
independently retained history while affected scopes remain fenced.

Those fixtures use mocked browser transport or fixed native principals at their
declared boundaries. The Java owner supplies actual authentication and current
session proof. Maps will execute the combined original journeys afterwards.

## Assess the current branch before implementing

Follow the [integration branch workflow](../../implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md).
The implementing agent checks the current supported capability, makes the
required branch changes and verifies the combined behavior for the procedure.

Record the current revision, relevant diff, service/runtime versions,
shared-library versions and exact tests inspected. Mark each source observation
confirmed, changed or unresolved. A changed implementation may already satisfy
a requirement. Link that proof before adding another path.

Read each Java repository's instructions before editing. Use separately owned
isolated fixtures. Report limits on starting them and the measured host budget.
