# Reuse the existing Java identity and API gateway

**Current ownership clarification — 2 November 2026:** [Amendment18](18-IDENTITY-ONLY-JAVA-BOUNDARY.md) restricts only IdentityService/ApiGateway and their shared authentication code/configuration/services to the other agent. Independent Java map-building tools/profiles and their tests are authorised here. Language alone is not a procedure blocker. Source-review and long-validation deferrals remain separate; identity/gateway integration remains at the end.

**Decision:** direct user instruction, 27 October 2026. This amendment controls
identity and gateway implementation scope in the main plan. It does not change
the separate research supplemental plan or activate protected functionality.

Use these existing codebases as the identity and gateway components:

- `/Users/parthureddy/Documents/Food Delivery.nosync/IdentityService`
- `/Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway`

Their shared `IdentitySigning`, `CommonLibrary` and deployment/configuration
contracts are dependencies to reuse, not code to copy into MapsService.
Maps domain APIs remain Go; the browser remains TypeScript. The Go maps edge
retains map orchestration, release discovery and domain adapters behind the Java
gateway. It is not a second general gateway or account/token authority.

## Work removed from the active Maps scope

| Earlier assumption or duplicate work | Revised disposition |
| --- | --- |
| Select and operate a new Maps identity provider/Keycloak installation | Removed. Reuse Java IdentityService; retain the existing Keycloak fixture and proof as historical engineering assets. |
| Build Maps-owned accounts, registration, OTP delivery, credential recovery or a second identity database | Excluded from Maps implementation. Reuse the Java service's supported account and authentication capabilities; any missing capability belongs to its existing owner. |
| Implement a second token issuer, refresh service, session blacklist or account-disable registry | Removed from Maps scope. Reuse Java identity/session authority and gateway checks; Maps only validates the agreed identity contract and maintains resource grants. |
| Build another general API gateway, route registry or global JWT/role filter in Go | Removed. Configure/extend ApiGateway; retain map-specific orchestration and resource authorization. |
| Require OIDC provider discovery, Authorization Code/PKCE/callback implementation for every deployment | Removed as an unconditional prerequisite. The default integration uses the existing Java OTP/JWT flow through a server-side adapter. OIDC is conditional on a later explicit protocol choice. |
| Rebuild provider login/MFA/session-management screens inside the map UI | Removed. Reuse existing identity flows where available and add only the Maps entry, return, session-status and private-state recovery UI needed for integration. |

This removes duplicate implementation obligations, not source, security or
authorization requirements. Existing public-map functionality and private-route
fences remain in place until the combined path has passed its applicable gates.

## Responsibilities and the integration boundary

| Owner | Responsibility |
| --- | --- |
| Java IdentityService | Account identifiers, OTP/authentication, token issuance/refresh, account state, person sessions, logout and revocation. Reuse its organization facilities where applicable. |
| Java ApiGateway | External routes, declared public access, gateway authentication/session checks, stripping untrusted identity headers and authenticated downstream propagation. |
| Go Maps edge and domains | Verify the gateway identity contract; map stable authority plus user UUID to principals; enforce current editor/publisher approval, resource ownership/grants, quotas and atomic domain audit/outbox. |
| TypeScript browser | Public browsing, entry to shared sign-in, Maps session status, consent and private-state cleanup/recovery. No durable browser token storage. |

Intended request boundary: browser or independent client → Java ApiGateway → Go
Maps edge/domain APIs and public asset delivery. Identity operations use the
existing Java IdentityService. The gateway may route public assets directly when
their transport and privacy contracts are preserved. Engines/databases and
protected Go endpoints remain internal; anonymous access cannot bypass grants.

The existing Java login returns a signed JWT. Its token builder currently emits
subject, phone, roles, session ID, entitlement version and issued/expiry times;
it does not currently emit the Maps issuer/audience/key-ID contract. The gateway
uses Redis session/entitlement checks and a shared HMAC identity-header format.
Neither mechanism alone proves Maps-specific audience, replay protection,
privileged authentication strength or compatibility with the Go OIDC client.

Before enabling private routes, freeze a versioned adapter contract specifying
the authenticated gateway transport, stable authority namespace/user UUID,
Maps audience, session ID, expiry/freshness, allowed algorithms/key rotation,
revocation and account-disable behavior. Reuse/extend the Java verifier/signer
or expose an authenticated validation endpoint; do not invent a second issuer.
Plain `X-User-*` headers or possession of a phone number never establish identity.
Credentials must remain server-side behind Secure/HttpOnly cookies with CSRF and
origin checks. Preserve the existing tested browser protections during adaptation.
The Java gateway's query-token fallback is not an accepted Maps browser flow.

Food Delivery roles, including `ADMIN`, do not automatically confer Maps editor,
publisher or source-review permissions. Current Maps resource grants remain
authoritative. Existing Java administrator OTP is not assumed to satisfy the
Maps privileged-MFA policy; record actual authentication strength and integrate
the required challenge in the existing identity service when missing.

## Revised work packages and dependencies

Reuse stable P05-W01–W05 IDs and their original dependency edges. Their new
deliverables appear in the tracker and OG05 plan. Their old accepted scopes and
manifests remain historical proof; they do not prove the Java integration.
All five are reopened as `in_progress`, with implementation deferred by the
existing maps-first schedule. This is a scope revision, not a failed old run.

| Existing work | Remaining responsibility after reuse |
| --- | --- |
| P05-W01 | Integrate the Java identity/gateway contract, route namespaces, browser adapter and privileged authentication strength. |
| P05-W02 | Reuse Maps grants and map verified Java principals to Maps editor/publisher approval; preserve tenant/actor isolation. |
| P05-W03 | Connect protected domain/representation/job/machine adapters to the gateway identity boundary; prove no bypass. |
| P05-W04 | Compose existing gateway controls with Maps CSRF/CORS, payload/operation quotas, correlation and atomic audit/outbox. |
| P05-W05 | Verify the combined logout, revocation, account-disable, outage, key-rotation and private-state recovery path. |

P03 foundation evidence remains valid within its original scope; no duplicate
gateway scaffold is commissioned. New deployment/wiring acceptance belongs to
P05-W01 and the existing P06-W06, P13-W05 and P15 hosting/recovery gates.
Protected overlays, areas, metadata, saved routes and administration consume the
same shared Maps principal adapter instead of implementing login again.

## Next identity integration batch: nine bounded steps

Planning and source inspection are authorized now. Runtime identity integration
continues after the recorded maps-stage review permits that stage; this amendment
does not silently alter that scheduling decision.

1. **Contract inventory — P05-W01:** pin exact Java/shared-library/config versions,
   existing API schemas, claims, session rules and reusable test evidence. Record
   source/build hashes and compatibility gaps; do not infer runtime readiness.
2. **Gateway routes — P05-W01 / P06-W06:** add a Maps deployment profile with exact
   public/protected paths and root/subpath behavior. Resolve collisions between
   Java `/api/v1/auth/*` and existing Go auth routes before routing. Preserve
   CORS, MIME, compression, ranges, conditional requests, immutable cache policy,
   release pins, forwarded-origin rules, deadlines and request correlation.
3. **Trusted principal — P05-W01:** implement one narrow Go adapter to the agreed
   Java contract. Prove spoofing, cross-application tokens, stale/replayed headers,
   unknown keys and direct-backend access fail closed. Name the source of current
   session/account validity and its bounded failure behavior.
4. **Browser authentication — P05-W01:** reuse Java OTP/login/logout/refresh and
   supported privileged step-up through a server-side browser adapter. Preserve
   clean URLs, opaque cookies, CSRF, fixed return locations and session rotation.
   Do not add a second account store, credential issuer or token refresh policy.
5. **Maps authority mapping — P05-W02:** reuse current resource-grant stores and
   transaction guards. Map stable Java identities explicitly; Food Delivery roles,
   email/phone equality and client fields cannot grant Maps privileges.
6. **Protected product adapters — P05-W03:** wire areas/overlays, metadata, saved
   routes, history/export, jobs and publishing to that same principal and current
   grants. Reuse existing machine-client controls; add issuance integration only
   when an actual caller requires it and the Java service supports the contract.
7. **Controls and logs — P05-W04:** assign gateway and application control owners,
   retain early wire limits and operation quotas, and correlate safe failures
   across Java/Go. Preserve atomic Maps mutation audit/outbox/idempotency.
8. **Combined recovery — P05-W05:** verify logout/revoke/disable/key rotation,
   stale entitlement, dependency outage, restart and private-cache/UI cleanup;
   public map browsing must remain independent of login availability.
9. **Hosting and acceptance — P05-W05 / P06-W06 / P13-W05 / P15:** execute the
   affected native and rendered contracts against isolated Java+Go fixtures,
   exact versions and both supported hosting paths. Extend existing suites;
   retain first failures and explicit physical/device/deployment gaps.

## Validation reuse and conditional procedures

Reuse Java AuthService, session, revocation, entitlement, RBAC and header tests;
Maps permissions/delivery/control/session suites; independent-hosting asset/header
checks; and existing identity/recovery browser journeys. Inspect bodies and exact
input/build hashes before reusing a result. Source inspection and test names
are not proof the combined integration passes.

The original scenario catalogue is retained byte-for-byte for traceability.
P05-T001–T031 retain their security/domain outcomes with Java/Go boundary-specific
fixtures. In particular issuer/audience/key rejection must be proved at the
chosen trusted adapter, even if the current Java token format needs an extension.
P05-T032's OIDC callback/PKCE/nonce procedure is **conditional**, not a mandatory
task for the default OTP/JWT deployment. Execute it only if OIDC is selected.
For the default flow, P05-W01 still requires OTP replay, browser/session/account
binding, approved return locations and absence of unauthorized grant/outbox
effects. Historical P05-T009/T010 passes remain in their original fixture scope;
fresh Java-path variants remain pending.

Existing provider-internal Keycloak tests are historical protocol coverage and
need not run for every Java integration change. Retain unique Maps assertions,
actual Java session/Redis failure cases and end-to-end combined-path checks.

## Decisions and resources still needed before deployment

Code locations are provided and inspected. No repeat upload is requested.
The adapter design and isolated fixtures are agent-owned preparation. Before
deployment, decide whether to use shared running accounts or separate instances
of the same Java services; select origins/routes, supported versions, session
and privileged-MFA policies, key custody and deployment/resource budgets.
These are recorded with exact outputs in OG05 HumanResponsibility. No credentials
belong in plan files, and this plan does not authorize changes to live Food
Delivery services or production access.

## Progress and count semantics

The removal ledger describes responsibilities removed, not six completed work
packages. Stable package IDs, original scenario definitions and old evidence are
retained. Reopening changed P05 acceptance can increase the recorded open-package
count even though duplicate implementation scope has been removed. Checklist
totals are overlapping obligations, not an effort estimate. Source/India, DEM,
physical-device, operator and production gates remain unchanged.

The previous 62–108 engineer-week estimate is a historical whole-project estimate,
not a remaining-work estimate for this revised architecture. No savings or new
calendar duration is claimed until the adapter and deployment choices are measured.
