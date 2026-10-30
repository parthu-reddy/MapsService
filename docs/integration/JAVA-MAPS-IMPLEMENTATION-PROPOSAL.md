# Java dependency implementation proposal — 30 October 2026

**Superseded ownership:** the user has assigned all Java changes to another
agent and expressly prohibited this Maps agent from making Java changes.
The implementation/approval request below is retained as historical design
material. It is not a request to authorise this agent. Use
[the detailed handoff](JAVA-CHANGE-REQUIREMENTS.md) for the other agent's work.

Status: prepared for the user's reserved Java review; no approval or Java change
is recorded by this proposal. It addresses JAVA-MAPS-01–06 in
[the change requirements](JAVA-CHANGE-REQUIREMENTS.md). The delivery target is the
same original eighteen procedures, seven passed and eleven unfinished.

## Decision requested

Permit the bounded local Java dependency work needed by the remaining eight
protected procedures, using dedicated isolated instances of the existing
IdentityService and ApiGateway. This would explicitly move that dependency work
ahead of the older maps-first deferral for this delivery. It would not declare
the maps stage complete or approve live Food Delivery access or deployment.

The recommended contract is an authenticated current-session validation
endpoint, rather than trusting the existing unscoped identity headers. The
existing Java identity service remains the sole account, OTP, JWT, refresh and
person-session authority. Go keeps only the existing opaque browser session
adapter and Maps resource permissions; it does not issue identity credentials.

## Exact proposed changes and controls

1. **JAVA-MAPS-01: isolated Maps token profile.** Configure a stable isolated
   authority namespace, exact audience `maps-service`, RSA signing key ID and
   RS256-only verification. Extend the existing Java token builder only in the
   opt-in Maps profile. Require issuer, audience, key ID, subject UUID, session
   identity, issued time and expiry on that path. An old/unscoped Food Delivery
   token is refused. Preserve the default Food Delivery token contract and test
   it separately. Keys are private runtime inputs; no key values belong here.
2. **JAVA-MAPS-02: authenticated validation boundary.** Add a narrow internal
   Java endpoint which verifies that scoped token and returns the current
   authority/subject/session/expiry and authentication strength. Mutual TLS
   authenticates the Go adapter and Java endpoint. A caller nonce is echoed in
   the response; Go checks it and the configured authority/audience each time.
   No reusable positive authority response is accepted from a browser or header.
   Direct Go listeners accept only the isolated gateway's authenticated
   transport. Strip incoming identity headers on every Maps route, reject
   query-string credentials, and do not admit the legacy HMAC internal-request
   shortcut on those routes. Do not change that legacy contract for other apps.
3. **JAVA-MAPS-03: reuse current sessions.** The Java endpoint must check the
   existing session registry, revocation/entitlement rules and current account
   status. A positive response is used only for its one protected operation;
   do not add a negative-revocation or positive-account cache in Maps. Bound the
   validation call at two seconds within the owning operation's existing
   deadline, with no automatic mutation retry. Dependency failure denies private
   access. Public map assets, PINs, search and ordinary public routing remain
   independent of identity availability. Reuse existing refresh/logout/revoke
   methods instead of implementing another session registry.
4. **JAVA-MAPS-04: preserve privileged refusal.** Exercise two ordinary editors
   with explicit Maps grants. Food Delivery roles, including ADMIN, never grant
   Maps editor or publisher access. No current OTP purpose is labelled MFA.
   Publisher/operator functions remain unavailable until a separately reviewed
   authentication-strength contract and real challenge are implemented. This
   bounded editor integration cannot complete all of P05 or privileged scenarios.
5. **JAVA-MAPS-05: browser routes and credentials.** Use the distinct Maps
   browser-adapter namespace `/api/v1/maps-session/` beneath the selected public
   base path; keep Java `/api/v1/auth/*` as the existing internal identity API.
   Test root and `/maps-service/` hosting. The gateway forwards the browser to
   the Go adapter over authenticated transport; the adapter calls Java internally.
   Only opaque Secure/HttpOnly/SameSite cookies reach the browser; JWTs stay
   server-side. Reuse existing CSRF/origin checks, fixed return locations,
   logout/session rotation and private-state cleanup. Retain the existing
   responsive-document eight-second clear bound and its hidden/offline limits.
   No tokens in URLs, localStorage, sessionStorage or ordinary logs. Preserve
   current public asset range, MIME, cache, conditional and CORS contracts.
6. **JAVA-MAPS-06: actual combined proof.** Extend existing Java identity,
   session, revocation, entitlement and gateway tests; extend the Go principal,
   permission/control and browser recovery suites. Use real isolated Java/Redis/
   database instances and real browser login. Keep credential/header spoofing,
   wrong audience/issuer/key/algorithm, key rotation, expiry, nonce mismatch,
   account/session/grant revocation, timeout/outage, no-direct-access and safe
   logs as distinct assertions. Then run the eight original protected procedures
   through the composed product, including decoded filters, ambiguity, quotas,
   all selection types, style/reload and anonymous/other-editor links. A fixed
   principal, component pass or CI total cannot stand in for those procedures.

## Scope and resource boundary

All new runtime instances and test accounts are disposable and separately owned;
existing shared Food Delivery services/accounts and the active Maps preview are
preserved. Use the existing Java projects and shared IdentitySigning/CommonLibrary
dependencies in place, with opt-in configuration. No separate account system,
generic gateway, new public identity issuer, production provisioning or national
import is proposed.

Before any heavy execution, inspect the owning projects' instructions and
existing test bodies, pin their complete build/configuration inputs, measure
available memory/disk and record a serial fixture budget and expected runtime.
Do not run an unmeasured multi-service suite while other heavy work is active.
The source review beside the delivery checkpoint records current file hashes;
changed source requires a fresh inspection rather than silent evidence reuse.

## Remaining independent requirements

This decision resolves Java review and sequencing only. It cannot grant source
rights, admit a terrain/search index, provide independent corpus judgments or
complete any original procedure before its assertions pass. The bounded DEM
proposal is retained at
`evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z/dem-local-source-use-proposal.json`.
An independent reviewer must freeze at least 1,000 English acceptance judgments
against admitted supported data before inspecting tuned output; the existing
38 self-authored fixture queries cannot be relabelled as independent review.

## Suggested decision wording

“Approve the authenticated-validation endpoint proposal JAVA-MAPS-01–06 for
dedicated isolated instances, including moving the Java dependency work now
for these remaining procedures. Keep live Food Delivery and publisher/operator
activation outside this approval.”

An approval, amendment or refusal must be retained as actual user input. This
document and elapsed time do not supply that decision.
