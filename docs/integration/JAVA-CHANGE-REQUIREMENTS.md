# Java changes for Maps integration — review required

28 October 2026. **No Java source, configuration or running service has been
changed by this Maps continuation.** The user will review Java change requests
here. Continue independent Maps implementation in Go and TypeScript. Java
implementation remains after independent Maps work and requires the user's
review of these requirements; no approval is inferred from this document.

Reuse the existing Food Delivery IdentityService, ApiGateway and IdentitySigning.
Do not create a Maps account system, token issuer, refresh/session authority or a
second generic gateway. Existing Food Delivery behavior must remain under its
own compatibility tests. A dedicated isolated Maps deployment/profile is the
proposed integration environment; no live Food Delivery instance is authorized.

| ID | Observed current source | Required Maps outcome for review | Status |
| --- | --- | --- | --- |
| JAVA-MAPS-01 | `IdentityService/.../service/AuthService.java`, `token(...)` emits subject, phone, roles, sessionId, entitlement version, issued/expiry dates; it does not emit Maps issuer/audience/key-ID claims. | Agree one versioned trusted contract. If Maps consumes JWTs, add/configure stable issuer, exact Maps audience and signing key ID, restrict the algorithm and define accepted key rotation/revocation. Tokens intended for another application must fail at the trusted boundary. An authenticated validation endpoint is an alternative to extending token claims. Go will not mint identity tokens. | Needed; unreviewed |
| JAVA-MAPS-02 | `ApiGateway/.../filter/GlobalJwtAuthFilter.java` accepts an incoming shared IdentitySigning header and has a query-token fallback. Its legacy HMAC payload is userId/roles/phone/sessionId/issuedAt. | Give Maps a separately scoped authenticated downstream contract; reject direct or spoofed backend identity, legacy/cross-application assertions and URL tokens on Maps routes. Strip all client identity headers before propagation. Bind short-lived assertions to the Maps audience and request context, with expiry/freshness, replay policy, allowed keys and rotation; alternatively validate through an authenticated endpoint. Preserve existing Food Delivery routes unless separately approved. | Needed; unreviewed |
| JAVA-MAPS-03 | The gateway currently checks Redis blacklist, entitlement version and persisted person sessions via `PersonSessionVerifier`; only positive revocations are cached. | Reuse those checks in the agreed Maps path. Define current account-disable handling, bounded dependency failure, token/session refresh, logout/revoke behavior and the exact maximum revocation interval. Identity/cache failure must deny private operations while the public map remains usable. Do not duplicate session state in Maps. | Verify/wire existing behavior; extensions only if missing |
| JAVA-MAPS-04 | Existing administrator sessions use the ADMIN OTP purpose; inspected JWT claims do not communicate a reviewed authentication-strength assertion. | Confirm which existing challenge satisfies the Maps publisher/operator MFA policy. If missing, extend the existing identity owner with a verifiable strength/step-up contract. Food Delivery ADMIN or an OTP purpose alone must not grant Maps publisher/editor/operator authority. Current Maps resource approvals remain authoritative in Go. | Policy and contract review needed |
| JAVA-MAPS-05 | Existing Java authentication uses `/api/v1/auth/*`; Maps has historical Go OIDC/BFF routes with the same namespace. | Adopt explicit Maps public/protected routes and browser-adapter ownership at root and `/maps-service/`. Reuse Java OTP/session/refresh/logout behind server-held credentials, Secure/HttpOnly cookies and existing Maps CSRF/origin controls. Resolve route collisions before mounting. Preserve asset CORS/MIME/cache/range/conditional semantics, request limits, timeouts and safe correlation. | Route/configuration review needed |
| JAVA-MAPS-06 | Each codebase has identity/session/gateway tests; no combined Java+Go Maps result is established. | Execute isolated combined tests for audience/key/header spoofing, expiry/rotation/replay, current sessions/accounts, grant revocation, cache isolation, outage/restart and both browser hosting paths. Retain first failures and distinguish prerequisite reuse from actual combined execution. | Pending after approved changes and independent Maps completion |

## Proposed contract decisions for the user's review

1. Choose scoped JWT verification with explicit issuer/audience/key IDs, or an
   authenticated validation/assertion endpoint using existing Java authority.
2. Confirm dedicated isolated Maps instances of the existing Java services and
   their public/private origins, route prefixes and authenticated Go transport.
3. Confirm session/revocation freshness and the privileged authentication policy.
   Keys, tokens, passwords and DSNs must remain outside this document.

The Maps agent can prepare Go/TypeScript adapters, exact source/build inventories
and isolated test fixtures after the contract is agreed. These do not authorize
Java edits or production deployment. Source/India, operator/deployment, the full
private version matrix and production acceptance remain open.

Inspected source roots:

- `/Users/parthureddy/Documents/Food Delivery.nosync/IdentityService`
- `/Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway`
- `/Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning`

The owning plan is `docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md`.
The user's latest instruction controls: report proposed Java changes here and
let the user check them; do not implement them in Java.
