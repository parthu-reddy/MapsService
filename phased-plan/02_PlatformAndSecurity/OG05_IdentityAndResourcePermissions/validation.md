# OG05 — Detailed validation

**Current applicability — 27 October 2026:** The [Java reuse amendment](../../../docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md) controls current fixtures and acceptance. Execute P05-T001–T031 at the combined Java/Go boundary. P05-T032 is conditional on choosing OIDC; it is not a prerequisite for the default Java OTP/JWT flow. Its original procedure below is retained unchanged. P05-W01 still requires OTP replay, browser/session/account binding, safe return locations and unchanged grants/outbox on failure. Historical Keycloak evidence is reusable only for its original boundary.

**Scheduling decision — 20 October 2026:** remaining login/session/account work
and product identity/permission integration are **deferred until core maps
implementation finishes**. Follow [the maps-first schedule](../../../docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md).
Preserve W01–W05 locally verified results and evidence; full feature/scenario and
whole-unit acceptance remain open. Do not resume this work merely because a maps
task is blocked.


**Execution status:** revised Java/Go integration is not run. W01–W05 and T009/T010 historical passes retain only their recorded Go/Keycloak/shared-primitive scope. They do not accept the new Java path.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P05-W01 | Combined Java/Go login, logout, expiry, key rotation and privileged authentication work; no tokens in URLs or browser persistent storage | Revised Java/Go integration pending; previous [scoped proof](../../../evidence/P05/P05-W01/manifest.json) retained as history |
| P05-W02 | Java identity cannot self-grant Maps authority; viewer, editor A, editor B and publisher matrix passes with current resource grants | Revised Java/Go integration pending; previous [scoped proof](../../../evidence/P05/P05-W02/manifest.json) retained as history |
| P05-W03 | Verified gateway identity and current Maps grants protect every representation; spoofed headers, direct access and expired or revoked machine credentials fail closed | Revised Java/Go integration pending; previous [scoped proof](../../../evidence/P05/P05-W03/manifest.json) retained as history |
| P05-W04 | Java/Go trust and control owners are explicit; mutations audit once; CSRF, replay, origin and payload limits retain safe correlated failures | Revised Java/Go integration pending; previous [scoped proof](../../../evidence/P05/P05-W04/manifest.json) retained as history |
| P05-W05 | Java session or account revocation and current Maps grant revocation deny protected access; private UI clears within the defined bound while public maps remain available | Revised Java/Go integration pending; previous [scoped proof](../../../evidence/P05/P05-W05/manifest.json) retained as history |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P05-T001](#p05-t001) — Anonymous browsing remains public and writes are denied | security | P05-W02 |
| [P05-T002](#p05-t002) — Unapproved viewer cannot self-elevate to editor | security | P05-W02 |
| [P05-T003](#p05-t003) — Owner edit does not imply editing another owner | security | P05-W02 |
| [P05-T004](#p05-t004) — Publish permission is distinct from create/edit | security | P05-W02 |
| [P05-T005](#p05-t005) — Incorrect JWT issuer is rejected | security | P05-W01 |
| [P05-T006](#p05-t006) — Incorrect JWT audience is rejected | security | P05-W01 |
| [P05-T007](#p05-t007) — Expired or not-yet-valid session cannot mutate | security | P05-W01 |
| [P05-T008](#p05-t008) — Unknown signing key and algorithm substitution fail closed | security | P05-W01 |
| [P05-T009](#p05-t009) — Signing-key rotation preserves valid session policy | recovery | P05-W01 |
| [P05-T010](#p05-t010) — Login regenerates session and logout prevents replay | security | P05-W01 |
| [P05-T011](#p05-t011) — Privileged login requires the configured MFA | security | P05-W01 |
| [P05-T012](#p05-t012) — Cookie mutation rejects missing or foreign CSRF proof | security | P05-W04 |
| [P05-T013](#p05-t013) — Credentialed CORS allows only configured origins | security | P05-W04 |
| [P05-T014](#p05-t014) — API direct-ID lookup does not disclose private existence | security | P05-W03 |
| [P05-T015](#p05-t015) — Private tile path cannot bypass API resource grants | security | P05-W03 |
| [P05-T016](#p05-t016) — Search and list pagination filter private resources before return | security | P05-W03 |
| [P05-T017](#p05-t017) — Export and revision history reauthorise each request | security | P05-W03 |
| [P05-T018](#p05-t018) — Queued job permissions are checked when work executes | security | P05-W03 |
| [P05-T019](#p05-t019) — Machine credential cannot substitute for private user grants | security | P05-W03 |
| [P05-T020](#p05-t020) — Machine expiry rotation and revocation are effective | recovery | P05-W03 |
| [P05-T021](#p05-t021) — Grant revocation takes effect on next server read | security | P05-W05 |
| [P05-T022](#p05-t022) — Permission cache never crosses actors or tenant context | security | P05-W05 |
| [P05-T023](#p05-t023) — Concurrent revoke and edit serialise without unauthorised write | concurrency | P05-W02, P05-W05 |
| [P05-T024](#p05-t024) — Inactive account loses protected access without public outage | recovery | P05-W05 |
| [P05-T025](#p05-t025) — Identity outage never downgrades protected reads to anonymous permission | recovery | P05-W05 |
| [P05-T026](#p05-t026) — Idempotent retry produces one redacted audit mutation | concurrency | P05-W04 |
| [P05-T027](#p05-t027) — Rate limits cover identity network and expensive operations | performance | P05-W04 |
| [P05-T028](#p05-t028) — Oversized requests fail before authentication-adjacent expensive processing | boundary | P05-W04 |
| [P05-T029](#p05-t029) — Client clears private UI state after session expiry | recovery | P05-W05 |
| [P05-T030](#p05-t030) — External-service direct access cannot bypass trusted edge | security | P05-W03 |
| [P05-T031](#p05-t031) — Response authorisation has a defined revoke ordering | concurrency | P05-W03, P05-W05 |
| [P05-T032](#p05-t032) — OIDC callback binds code PKCE state and application session | security | P05-W01, P05-W02, P05-W04 |

## Reproducible procedures

<a id="p05-t001"></a>
### P05-T001 — Anonymous browsing remains public and writes are denied

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T001/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W02. **Coverage:** R14, R29, U29, U49.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use anonymous requests to a public map/PIN route and a create-area mutation.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Read public fixtures; submit a valid mutation without identity.

**Observable pass assertions**

- Public reads succeed under quota; mutation returns 401 and creates no row/outbox/audit mutation.

**Planned evidence**

- `evidence/P05/scenarios/P05-T001/manifest.json`
- `evidence/P05/scenarios/P05-T001/anonymous-access-report.json`

<a id="p05-t002"></a>
### P05-T002 — Unapproved viewer cannot self-elevate to editor

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T002/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W02. **Coverage:** R14, R29, U29, U49.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a valid viewer session with a browser role=admin/editor parameter/body claim.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt editor approval and content creation.

**Observable pass assertions**

- Trusted server grants govern access; forged attributes are ignored/rejected and writes remain denied.

**Planned evidence**

- `evidence/P05/scenarios/P05-T002/manifest.json`
- `evidence/P05/scenarios/P05-T002/role-forgery-report.json`

<a id="p05-t003"></a>
### P05-T003 — Owner edit does not imply editing another owner

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T003/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W02. **Coverage:** R14, U29, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use editor A’s area and no grant to B.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt ordinary A-owned edit and B’s direct-ID edit.

**Observable pass assertions**

- A may edit with current revision; B receives the non-disclosing denial and neither resource content nor revision changes.

**Planned evidence**

- `evidence/P05/scenarios/P05-T003/manifest.json`
- `evidence/P05/scenarios/P05-T003/owner-grant-report.json`

<a id="p05-t004"></a>
### P05-T004 — Publish permission is distinct from create/edit

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T004/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W02. **Coverage:** R14, R29, U29, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use an approved editor lacking publisher permission and a permitted publisher.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt publish through each identity.

**Observable pass assertions**

- Editor’s create scope cannot publish; authorised publication is audited and public fields follow the declared policy.

**Planned evidence**

- `evidence/P05/scenarios/P05-T004/manifest.json`
- `evidence/P05/scenarios/P05-T004/publisher-scope-report.json`

<a id="p05-t005"></a>
### P05-T005 — Incorrect JWT issuer is rejected

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T005/p05-p03-nine/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W01. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Create a correctly signed fixture token with an untrusted issuer.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Present it to a protected endpoint.

**Observable pass assertions**

- 401 is returned without a protected data read/write; issuer failure is safe and redacted.

**Planned evidence**

- `evidence/P05/scenarios/P05-T005/manifest.json`
- `evidence/P05/scenarios/P05-T005/jwt-issuer-report.json`

<a id="p05-t006"></a>
### P05-T006 — Incorrect JWT audience is rejected

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T006/p05-p03-nine/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W01. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Create a valid-issuer token addressed to another service/client.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Present it to the first-party protected endpoint.

**Observable pass assertions**

- 401 is returned; a token valid elsewhere does not confer this application’s access.

**Planned evidence**

- `evidence/P05/scenarios/P05-T006/manifest.json`
- `evidence/P05/scenarios/P05-T006/jwt-audience-report.json`

<a id="p05-t007"></a>
### P05-T007 — Expired or not-yet-valid session cannot mutate

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T007/p05-p03-nine/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W01. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use fixture times on either side of the frozen clock-skew policy.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Send requests with expired and premature credentials.

**Observable pass assertions**

- Each outside-policy token returns 401; no implicit extension or unauthorised state mutation occurs.

**Planned evidence**

- `evidence/P05/scenarios/P05-T007/manifest.json`
- `evidence/P05/scenarios/P05-T007/jwt-time-report.json`

<a id="p05-t008"></a>
### P05-T008 — Unknown signing key and algorithm substitution fail closed

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T008/p05-p03-nine/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W01. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use an unknown key ID and a token with a disallowed algorithm in isolated fixtures.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Call protected endpoints without fetching arbitrary token-provided key URLs.

**Observable pass assertions**

- Requests are rejected; only configured issuer keys/algorithms are trusted and no arbitrary URL fetch occurs.

**Planned evidence**

- `evidence/P05/scenarios/P05-T008/manifest.json`
- `evidence/P05/scenarios/P05-T008/jwt-signature-report.json`

<a id="p05-t009"></a>
### P05-T009 — Signing-key rotation preserves valid session policy

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T009/p05-p03-nine/manifest.json). **Category:** recovery. **Stable milestone:** P05. **Work:** P05-W01. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use configured old/new issuer keys and documented overlap/revocation windows.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Rotate keys; test old-valid, new-valid and revoked key sessions.

**Observable pass assertions**

- Allowed overlap behaves as documented; revoked keys fail; no indiscriminate permission bypass or token exposure occurs.

**Planned evidence**

- `evidence/P05/scenarios/P05-T009/manifest.json`
- `evidence/P05/scenarios/P05-T009/key-rotation-report.json`

<a id="p05-t010"></a>
### P05-T010 — Login regenerates session and logout prevents replay

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T010/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W01. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a pre-login session identifier and a captured post-login test cookie.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Authenticate; inspect cookie/session identity; logout; replay the old cookie.

**Observable pass assertions**

- Session fixation is prevented; logout invalidates server access; cookies follow secure/HttpOnly/SameSite contract.

**Planned evidence**

- `evidence/P05/scenarios/P05-T010/manifest.json`
- `evidence/P05/scenarios/P05-T010/session-lifecycle-report.json`

<a id="p05-t011"></a>
### P05-T011 — Privileged login requires the configured MFA

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T011/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W01. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a privileged publisher/admin identity whose MFA challenge is incomplete.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt privileged mutation before and after completing the supported flow.

**Observable pass assertions**

- Privilege is unavailable until the required authentication strength is satisfied; recovery paths do not silently bypass it.

**Planned evidence**

- `evidence/P05/scenarios/P05-T011/manifest.json`
- `evidence/P05/scenarios/P05-T011/mfa-policy-report.json`

<a id="p05-t012"></a>
### P05-T012 — Cookie mutation rejects missing or foreign CSRF proof

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T012/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W04. **Coverage:** R14, R23, U29.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a valid editor cookie with absent/foreign CSRF token and a hostile origin.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Send otherwise valid mutation; compare a valid same-site proof.

**Observable pass assertions**

- CSRF attempts are denied with no mutation; legitimate flow succeeds under the documented policy.

**Planned evidence**

- `evidence/P05/scenarios/P05-T012/manifest.json`
- `evidence/P05/scenarios/P05-T012/csrf-report.json`

<a id="p05-t013"></a>
### P05-T013 — Credentialed CORS allows only configured origins

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T013/p05-p03-nine/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W04. **Coverage:** R14, R33, U01, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use approved and unapproved origins with preflight and credentialed requests.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect Access-Control headers and protected responses.

**Observable pass assertions**

- No wildcard credential exposure occurs; unapproved origin is denied and legitimate origin gets only required methods/headers.

**Planned evidence**

- `evidence/P05/scenarios/P05-T013/manifest.json`
- `evidence/P05/scenarios/P05-T013/cors-policy-report.json`

<a id="p05-t014"></a>
### P05-T014 — API direct-ID lookup does not disclose private existence

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T014/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use B querying A-private ID and an unknown ID.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare status, safe error shape and private response data.

**Observable pass assertions**

- Both follow the non-disclosure contract; neither reveals A’s geometry, metadata, ownership or history.

**Planned evidence**

- `evidence/P05/scenarios/P05-T014/manifest.json`
- `evidence/P05/scenarios/P05-T014/api-nondisclosure-report.json`

<a id="p05-t015"></a>
### P05-T015 — Private tile path cannot bypass API resource grants

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T015/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, R15, U30, U31.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a private area intersecting a known tile; B has no grant.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request tile through API, direct Martin catalogue guesses and forged role query.

**Observable pass assertions**

- Decoded B/public output contains no private ID/properties; Martin cannot expose private source inventory.

**Planned evidence**

- `evidence/P05/scenarios/P05-T015/manifest.json`
- `evidence/P05/scenarios/P05-T015/tile-authz-report.json`

<a id="p05-t016"></a>
### P05-T016 — Search and list pagination filter private resources before return

**Status:** passed in the owned original shared authorization fixture. [Original procedure evidence](../../../evidence/P05/scenarios/P05-T016/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, R28, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Place A-private and public fixtures in the same search/bbox/page ordering.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Search/list as B and follow cursors to the end.

**Observable pass assertions**

- Private records, counts/snippets and cursor content do not leak; pagination cannot resurrect a filtered record.

**Planned evidence**

- `evidence/P05/scenarios/P05-T016/manifest.json`
- `evidence/P05/scenarios/P05-T016/search-list-authz-report.json`

<a id="p05-t017"></a>
### P05-T017 — Export and revision history reauthorise each request

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T017/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, U26, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use A-private resource with historical revisions and export artefacts.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request export/history as B and replay a previously authorised link after revoke.

**Observable pass assertions**

- Access is denied or non-disclosing; no public-cache or stale-link route exposes private geometry/attributes.

**Planned evidence**

- `evidence/P05/scenarios/P05-T017/manifest.json`
- `evidence/P05/scenarios/P05-T017/export-history-authz-report.json`

<a id="p05-t018"></a>
### P05-T018 — Queued job permissions are checked when work executes

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T018/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, R23, U30, U46.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Queue an allowed private export/rebinding job, then revoke its resource grant.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Execute/poll/download under the revoked identity.

**Observable pass assertions**

- Revocation prevents now-forbidden disclosure; status and downloadable artefacts do not grant stale authority.

**Planned evidence**

- `evidence/P05/scenarios/P05-T018/manifest.json`
- `evidence/P05/scenarios/P05-T018/job-authz-report.json`

<a id="p05-t019"></a>
### P05-T019 — Machine credential cannot substitute for private user grants

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T019/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, R33, U01, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a scoped public/client credential and a separate permitted machine scope fixture.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt private user-data access and out-of-scope machine operation.

**Observable pass assertions**

- Public identifier/origin/API key alone grants no private access; only explicit supported machine scope authorises its operation.

**Planned evidence**

- `evidence/P05/scenarios/P05-T019/manifest.json`
- `evidence/P05/scenarios/P05-T019/machine-scope-report.json`

<a id="p05-t020"></a>
### P05-T020 — Machine expiry rotation and revocation are effective

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T020/pr-22-review/manifest.json). **Category:** recovery. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, R33, U01, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- If machine endpoints are enabled, use old/new credentials and per-client quotas.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Rotate then expire/revoke old credential and issue requests.

**Observable pass assertions**

- New credential works within scope; revoked/expired credential fails on next server verification; quotas cannot be bypassed by rotation.

**Planned evidence**

- `evidence/P05/scenarios/P05-T020/manifest.json`
- `evidence/P05/scenarios/P05-T020/machine-key-lifecycle-report.json`

<a id="p05-t021"></a>
### P05-T021 — Grant revocation takes effect on next server read

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T021/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W05. **Coverage:** R14, R15, U30, U31.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Allow B a private resource, prime API/tile/search/history caches and then revoke.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Repeat each read path with the existing B session.

**Observable pass assertions**

- New server reads deny the resource immediately under the contract; no cached authorised response survives server-side revocation.

**Planned evidence**

- `evidence/P05/scenarios/P05-T021/manifest.json`
- `evidence/P05/scenarios/P05-T021/grant-revocation-report.json`

<a id="p05-t022"></a>
### P05-T022 — Permission cache never crosses actors or tenant context

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T022/next-java-combined-runtime/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W05. **Coverage:** R14, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use alternating A/B requests through the same connection pool/cache and tenant context.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Read identical URLs in A→B→A and organisation-switch order.

**Observable pass assertions**

- Each response is actor/resource authorised; DB pool context resets and no private canary crosses to B/other tenant.

**Planned evidence**

- `evidence/P05/scenarios/P05-T022/manifest.json`
- `evidence/P05/scenarios/P05-T022/cache-tenant-isolation-report.json`

<a id="p05-t023"></a>
### P05-T023 — Concurrent revoke and edit serialise without unauthorised write

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T023/pr-24-review/manifest.json). **Category:** concurrency. **Stable milestone:** P05. **Work:** P05-W02, P05-W05. **Coverage:** R14, U29, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use an existing grant and authorisation epoch; pause B’s valid edit after initial request authorisation but before its transaction commit, and synchronise a concurrent grant revocation.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run both commit orderings with transaction barriers using the same resource/grant lock or proven equivalent serialization for revoke and write.
2. At the write serialization point immediately before commit, recheck the current grant and authorisation epoch inside that same protected transaction; record epochs, barrier order and row/revision/audit/outbox counts.

**Observable pass assertions**

- If revoke commits first, the stale grant/epoch cannot authorise the write: deny the update and commit no new revision or mutation/outbox effect.
- If the authorised write commits first, its historical revision/event remain valid; subsequent revoke prevents future writes. A pre-request permission check alone cannot pass this scenario.

**Planned evidence**

- `evidence/P05/scenarios/P05-T023/manifest.json`
- `evidence/P05/scenarios/P05-T023/revoke-edit-race-report.json`

<a id="p05-t024"></a>
### P05-T024 — Inactive account loses protected access without public outage

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T024/pr-24-review/manifest.json). **Category:** recovery. **Stable milestone:** P05. **Work:** P05-W05. **Coverage:** R14, R29, U29, U49.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Disable an editor account with existing sessions while public assets remain healthy.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt protected reads/writes and ordinary anonymous map reads.

**Observable pass assertions**

- Disabled identity is denied; client clears private sources within the adopted bound; public browsing still works.

**Planned evidence**

- `evidence/P05/scenarios/P05-T024/manifest.json`
- `evidence/P05/scenarios/P05-T024/account-disable-report.json`

<a id="p05-t025"></a>
### P05-T025 — Identity outage never downgrades protected reads to anonymous permission

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T025/pr-22-review/manifest.json). **Category:** recovery. **Stable milestone:** P05. **Work:** P05-W05. **Coverage:** R14, R23, U29, U49.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Make the issuer/session validation unavailable with a recorded safe cache policy.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request protected data and independent public map assets.

**Observable pass assertions**

- Protected access follows fail-closed documented validation policy; public paths remain usable where independent; outage is not interpreted as permission.

**Planned evidence**

- `evidence/P05/scenarios/P05-T025/manifest.json`
- `evidence/P05/scenarios/P05-T025/identity-outage-report.json`

<a id="p05-t026"></a>
### P05-T026 — Idempotent retry produces one redacted audit mutation

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T026/pr-22-review/manifest.json). **Category:** concurrency. **Stable milestone:** P05. **Work:** P05-W04. **Coverage:** R14, R24, U29, U47.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a valid actor/request/idempotency key and force a response loss after commit.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Retry the same request while access remains valid; inspect domain revision, audit and outbox rows.
2. Revoke resource access and replay the same actor/key/body again; inspect both disclosure and mutation counts.

**Observable pass assertions**

- The authorised replay returns the existing committed result with exactly one logical mutation/audit/event identity and redacted sensitive values.
- The post-revoke replay reauthorises current access at the response authorization linearization point and denies protected result disclosure; possession of an idempotency key confers no grant and creates no second mutation.

**Planned evidence**

- `evidence/P05/scenarios/P05-T026/manifest.json`
- `evidence/P05/scenarios/P05-T026/audit-idempotency-report.json`

<a id="p05-t027"></a>
### P05-T027 — Rate limits cover identity network and expensive operations

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T027/p05-p03-nine/manifest.json). **Category:** performance. **Stable milestone:** P05. **Work:** P05-W04. **Coverage:** R14, R22, U29, U44.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a declared per-actor/client/IP quota with a bounded expensive endpoint.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Exceed it across connections/header variants; then wait for the real policy reset.

**Observable pass assertions**

- 429 and retry hints occur at the adopted budget; spoofed headers do not bypass limits; other actors retain fair capacity.

**Planned evidence**

- `evidence/P05/scenarios/P05-T027/manifest.json`
- `evidence/P05/scenarios/P05-T027/rate-limit-report.json`

<a id="p05-t028"></a>
### P05-T028 — Oversized requests fail before authentication-adjacent expensive processing

**Status:** unfinished, user-scoped: compressed request bodies are unsupported (user decision, 25 November 2026), so the compressed variant has no product path. [Decision](../../../execution/maps-priority/next-java-combined-runtime/P05-T028-BLOCKER.md). **Category:** boundary. **Stable milestone:** P05. **Work:** P05-W04. **Coverage:** R14, R22, U28, U44.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use compressed and uncompressed bodies at L−1, L and L+1 byte limits.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Submit each with known parser/worker instrumentation.

**Observable pass assertions**

- Within-limit requests proceed only with valid permission; excess bytes return 413 PAYLOAD_TOO_LARGE before costly parsing; no truncation occurs.

**Planned evidence**

- `evidence/P05/scenarios/P05-T028/manifest.json`
- `evidence/P05/scenarios/P05-T028/request-size-report.json`

<a id="p05-t029"></a>
### P05-T029 — Client clears private UI state after session expiry

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T029/pr-24-review/manifest.json). **Category:** recovery. **Stable milestone:** P05. **Work:** P05-W05. **Coverage:** R14, R30, U29, U30.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Display private layers/forms then expire the session with an unsaved permitted draft.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Trigger a server refresh and reauthentication path.

**Observable pass assertions**

- Private map/search state clears within the adopted refresh bound; safe draft recovery is explained without sending content to public storage/URLs.

**Planned evidence**

- `evidence/P05/scenarios/P05-T029/manifest.json`
- `evidence/P05/scenarios/P05-T029/session-expiry-ui-report.json`

<a id="p05-t030"></a>
### P05-T030 — External-service direct access cannot bypass trusted edge

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T030/pr-24-review/manifest.json). **Category:** security. **Stable milestone:** P05. **Work:** P05-W03. **Coverage:** R14, R23, U30, U46.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use an untrusted network client outside the first-party ingress path.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Probe internal domain APIs, engine and public catalogue/function discovery.

**Observable pass assertions**

- Protected internals are unreachable or require equivalent authentication; no engine/SQL parameter route exposes privileged data.

**Planned evidence**

- `evidence/P05/scenarios/P05-T030/manifest.json`
- `evidence/P05/scenarios/P05-T030/direct-service-access-report.json`

<a id="p05-t031"></a>
### P05-T031 — Response authorisation has a defined revoke ordering

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P05/scenarios/P05-T031/pr-24-review/manifest.json). **Category:** concurrency. **Stable milestone:** P05. **Work:** P05-W03, P05-W05. **Coverage:** R14, R15, U30, U31.

**Preconditions**

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use a granted reader, a response containing a private canary and controlled barriers around the current-access check, response materialisation and first emitted byte.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Declare and instrument the response authorization linearization point: current grant/epoch validation when authorising/materialising the protected response snapshot, serialized with revocation and before protected bytes are emitted.
2. Run revoke-before-linearization and response-authorized-before-revoke orderings for a normal read and an idempotent-result replay; then issue a new read after revoke.

**Observable pass assertions**

- Revoke committed before response authorization causes a non-disclosing denial; neither cached payload nor replay bypasses the current grant/epoch check.
- A response authorised before revoke follows its captured grant/epoch; bytes already emitted cannot be retracted and already-delivered private content cannot be erased by the server. Every new response authorization after revoke denies access.
- Evidence records the response authorization point and epoch so the passing result depends on defined ordering rather than timing luck or an unsupported promise to retract in-flight bytes.

**Planned evidence**

- `evidence/P05/scenarios/P05-T031/manifest.json`
- `evidence/P05/scenarios/P05-T031/response-revoke-linearization-report.json`

<a id="p05-t032"></a>
### P05-T032 — OIDC callback binds code PKCE state and application session

**Status:** planned / not run. **Category:** security. **Stable milestone:** P05. **Work:** P05-W01, P05-W02, P05-W04. **Coverage:** R14, R23, R29, U29, U49.

**Preconditions**

- Use the actual pinned OIDC provider/client library and BFF callback integration in an isolated environment, with Authorization Code + S256 PKCE and controlled callback/token-exchange barriers; a mock-only exchange cannot satisfy integration acceptance.
- Use independent browser sessions A/B and distinct issuer+subject identities, a frozen allowlist of redirect/callback/return destinations, and one-use pending login transactions containing session-bound state and server-held PKCE verifier; record whether nonce is issued and the applicable ID-token validation contract.
- Snapshot authenticated sessions, application subject/account links, approved-editor/publisher grants, domain revisions/outbox counts and unrelated existing sessions before each variant; credentials and authorization codes remain secret canaries.
- The implementation, concrete recorded test command/manual procedure, provider test access and independent expected identities must exist; missing prerequisites are blocked, never passed.

**Procedure**

1. Positive control: complete A’s valid code flow with its own state/verifier and applicable nonce; confirm final redirect is an approved destination and the resulting application session is bound to the verified issuer+subject and existing approved-editor policy.
2. State binding variants: submit missing, unknown, mismatched, expired and already-consumed state; swap A’s callback/state into browser B while both transactions are pending. Do not accept a caller-supplied session identifier as authority.
3. Nonce variants where the client issues a nonce: exchange a valid code for an ID token with missing/mismatched/replayed transaction nonce under the isolated provider fixture. If nonce is not used in the chosen code-flow contract, record the exact library/provider rationale and still execute all state/code/session binding checks; absence cannot be silently counted as a nonce pass.
4. PKCE variants: remove or corrupt the server-held verifier for an otherwise valid pending transaction; try a verifier from B’s transaction against A’s code and an unsupported/plain challenge substitution. Observe the real provider exchange and BFF response.
5. Code replay variants: complete a valid code once, replay its callback/exchange in the same and other browser, and deliver duplicate callbacks concurrently under a barrier. Record provider redemption and application session creation counts.
6. Cross-session/account variants: swap A/B codes while retaining each original browser transaction; attempt a callback that conflicts with an already authenticated different subject. Assert that any deliberately supported account-switch flow requires a newly bound login transaction and cannot silently relink accounts or infer identity from a matching email.
7. Redirect variants: use exact approved callback/return destinations, then attacker absolute URLs, protocol-relative URLs, encoded host/path variations and mismatched redirect_uri. Check both the identity-provider registration and the BFF post-login allowlist; unapproved destinations are rejected or replaced only by the documented safe local destination.
8. For every failure/duplicate variant, compare application session/account-link/grant/domain/outbox state to the initial snapshot and inspect response URL/body, cookie changes, browser storage, logs and audit records for secret canaries. Re-run a fresh valid transaction afterward to prove safe recovery.

**Observable pass assertions**

- Only the positive fully verified transaction creates the intended authenticated BFF session; its issuer+subject, authenticated account and approved-editor scopes are exact, and no role/approval/publisher grant comes from callback parameters, email equality or an untrusted client value.
- Missing/invalid/expired/replayed state, applicable nonce failure and wrong/missing/cross-transaction PKCE verifier fail closed before an authenticated application session or active subject-link/grant is created. Failed pending transactions are consumed/rejected under the declared one-use policy; they cannot be repaired by replaying an attacker-controlled callback.
- A previously redeemed code cannot produce another authenticated session or privilege change. Concurrent duplicate callback handling has at most one successful logical login for its pending transaction; any normal framework session-ID rotation must be traceable to that single result, not a second account activation.
- Cross-session/code/account substitution cannot authenticate B as A, attach A’s external subject to B’s local account, replace an unrelated existing session or silently switch identity. A supported explicit account switch follows its own newly verified session-bound transaction.
- No failed variant commits a new authenticated session, active account/subject link, approval/grant, domain revision or domain outbox effect; unrelated valid sessions retain their prior identity/grants. Safe redacted security audit/error entries may record failure and one-use transaction cleanup.
- Callbacks and final redirects stay within registered/approved destinations. No attacker origin receives codes, tokens, verifier, cookies or sensitive return state; no code/token/verifier appears in ordinary logs, durable browser storage, generated share links or reflected error bodies. Transient protocol parameters required by the authorization-code flow are removed from the final clean application location under the documented callback policy.
- A fresh valid transaction still works after each rejected attempt; provider/login unavailability is explicit and never converted to an anonymous privileged session.

**Planned evidence**

- `evidence/P05/scenarios/P05-T032/manifest.json`
- `evidence/P05/scenarios/P05-T032/oidc-callback-variant-matrix.json`
- `evidence/P05/scenarios/P05-T032/session-grant-persistence-diff.json`
- `evidence/P05/scenarios/P05-T032/redacted-provider-bff-trace.json`

## Participating procedures owned elsewhere

- [XC-T001 — Revoked private overlay with warm shared URL](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t001); primary owner `OG29`. Coordinate inputs and evidence; execute once.
- [XC-T003 — Lost mutation response followed by revoked replay](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t003); primary owner `OG30`. Coordinate inputs and evidence; execute once.
- [XC-T010 — Identity key rotation with independent public reads](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t010); primary owner `OG30`. Coordinate inputs and evidence; execute once.
- [XC-T011 — Compressed request crosses uncompressed limit](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t011); primary owner `OG29`. Coordinate inputs and evidence; execute once.
- [XC-T021 — Queued job outlives the editor grant](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t021); primary owner `OG29`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Current W01 execution evidence (2026-10-20)

Seven native Keycloak/BFF cases pass, with independent signed-token boundary
checks. Actual provider MFA, PKCE/state/nonce rejections, concurrent duplicates,
session fixation/logout replay, real generated-key rotation and explicit signer
revocation are recorded separately from rendered work. Two fresh full identity
inventories pass 10/10 each at `/` and `/maps-service/` over five browser projects.
The foundation inventory passes 60/60 and current CI passes 47 Go race methods,
seven Python methods, 54 HTTP schema observations, integration compilation,
module verification, vet, generated types/client build and contracts. Five
native packaging/hygiene cases also pass; the deliberate forced-input guard
rejection is an expected negative control, not a failed acceptance command.

The final OpenAPI expansion changes erased TypeScript declarations only after
the foundation/packaging runs: current emitted assets and edge binary match the
foundation inventory exactly. Sixty affected prior manifests were versioned;
unchanged data/lifecycle/TLS/engine proof is reused within its original scope.
No fresh actual-source, physical-device, resource-permission or production
acceptance is claimed. All first failures/intermediate runs remain preserved.
See [implementation record](implementation.md) for exact paths and commands.

T005–T008/T011 still need their protected mutation/resource integration. T032's
real-provider support does not close the full variant/grant/outbox contract owned
jointly with W02/W04. Session-expiry private-UI behavior, general CSRF/CORS/rate
controls, machine access and revocation stay with W02–W05. OG04 T008/T010 remain
open for their complete data/identity and deployment integration procedures.

## Current W02 execution evidence (2026-10-20)

Ten actual BFF/PostGIS native cases locally verify scopes, current trusted
approvals, issuer+subject ownership, explicit grants, separate MFA publisher
entitlement, atomic domain effects and both SQL-barrier revoke/edit orderings.
The test-only HTTP adapter is never mounted by a product binary. This supports
T001–T004/T023 at the primitive boundary; full product routes, outbox and W05
variants remain open, and no new complete scenario is accepted.

[Canonical W02 proof](../../../evidence/P05/P05-W02/manifest.json) and the
[implementation record](implementation.md#w02-continuation-locally-verified)
retain commands, versions, hashes and first failures. The application
missing-grant defect and fixture errors are fixed. A subsequent inventory-only
failure was reconciled using exact Docker events proving the independently
owned sibling database cleanup; ten passing tests were reused without rerun.
The original failed report remains immutable. All later native regressions ran
serially.

Six database, nine ingestion, ten postal, eleven quality, eight OSM, ten job,
eight lifecycle and five hygiene cases pass. Current CI passes seven Python
methods, 48 ordinary top-level Go race tests, 54 HTTP schema observations,
integration compilation, vet/modules and locked typed client/build/contracts.
Fifty-seven previous manifests were versioned for the appended Makefile target
and migration-count/future-version test updates. Existing login/provider and
rendered UI code is unchanged; its prior scoped evidence is reused explicitly.
No fresh rendered, actual-source, physical-device or production result is claimed.

Final review corrected an anonymous private-versus-missing read status
disclosure. The current fresh ten-case native inventory compares both 404
statuses/bodies and passes without an inventory exception. Fresh lifecycle/CI/
packaging passes; unchanged database/data evidence is reused only after exact
input/artifact verification. The first local acceptance, collector reconciliation
and original failures remain historical. See the final corrective section of
the implementation record for the current exact report/receipt paths.

## Current W03 execution evidence (2026-10-20)

`make delivery-test` passes **13 native inventories** at
`evidence/P05/delivery-runs/20261020T012809.455349Z/report.json`. The current shared Go HTTP handler runs over actual
HTTPS/BFF sessions and least-privilege PostGIS. Tiny SQL domain/revision/polygon
fixtures verify API/MVT/list/search/export/history/jobs and machine access;
these are integration observations, not rendered journeys or completed feature
adapters. Default binaries keep the adapter unmounted.

The inventories compare denied/missing response status and bodies; decode native
PostGIS MVT public properties; test explicit private/history grants, forged roles
and browser keys, actor/query-bound cursor tampering/pagination/revocation,
inclusive page/query/zoom limits, conditional-request denial, queued-status NULL
handling, execute/poll/download reauthorization, stale artifact epochs, actual
short-deadline machine expiry, credential/client revocation, rotation with shared
client quotas, service-role isolation and missing CSRF/oversize projection.
Actual SQL wait barriers observe both revoke-before-response denial and an
already-authorized buffered response before revoke. No first-byte guarantee
beyond the declared response authorization point is claimed.

Affected suites pass from `evidence/P05/delivery-regressions/20261020T013539.446765Z/report.json`: six database, ten W02
permissions, nine ingestion, ten postal, eleven quality, eight OSM, ten ingestion
jobs, eight lifecycle and five packaging cases. Current CI at `evidence/P03/ci-runs/20261020T013711.588328Z/report.json` passes
seven Python methods, 49 ordinary top-level Go race tests, integration
compilation, 54 HTTP schema observations, vet/locked modules and typed client/
build/contracts. Prior rendered/provider/engine evidence is reused explicitly;
no fresh browser inventory or source/production acceptance is asserted.

Canonical proof: `evidence/P05/P05-W03/manifest.json`; recording receipt:
`evidence/P05/delivery-acceptance/20261020T013817.492798Z/receipt.json`. The first lifecycle/CI attempt failed because Go ./... discovered retained
.go baseline snapshots as incomplete packages. Exact bytes now use .go.snapshot
filenames; the failed collector/lifecycle/CI reports remain immutable. Current
lifecycle/CI/packaging rerun, while independently passing native children are
reused only after exact input/artifact verification.

Current input and artifact hashes are pinned;
prior proof versions and initial/intermediate native runs remain retained. The
initial 12-case run passed. Review then found queued-status nullable result-type
handling and a page candidate/revoke omission; both were corrected and covered
by the current run. There was no claimed pre-fix failing command for those
review findings. Minute quota reset uses an operator-controlled fixture timestamp;
real minute-long capacity is not inferred.

T014–T020/T031 gain supporting shared-boundary evidence. Owning feature adapters,
complete product/network/UI and W04 audit/outbox variants remain open, so no new
full scenario is marked passed. W04 is next; W05 and whole-unit acceptance remain
open. Source follow-up remains parked and no new human action is required.


## Current W04 execution evidence (2026-10-20)

Ten actual HTTPS/BFF/PostGIS inventories verify atomic redacted mutation audit/
outbox/receipt, actual lost response, concurrent duplicates, current-grant replay
and both SQL-observed revoke/replay orderings, full rollback after an injected
receipt failure, CSRF/origin/body denials, sink retry/deduplication and service
isolation. Ordinary race tests cover compressed/plain wire and expanded
L−1/L/L+1, CORS preflight, real short-window quotas/reset, spoofing and bounded
limiter state. Fresh rendered login inventories pass ten cells at each URL base.
All affected provider/permission/delivery/database/data/jobs/lifecycle/build
suites pass. Commands, input/artifact hashes, retained failures and explicit
limits are in [the W04 implementation record](implementation.md#w04-continuation-locally-verified)
and [canonical proof](../../../evidence/P05/P05-W04/manifest.json).

This is shared-boundary engineering: full domain adapters and all procedure
variants remain open. No scenario is newly marked passed. Outbox delivery is
at least once with consumer UUID deduplication; no real external sink is used.
Default quotas are single-process; a proxy shares its peer-IP network budget.
A named larger budget is explicit in the intentional native protocol fault
fixture; default-rate denial/reset is separately tested. Browser launch failure
and the permitted outside-sandbox rerun are separate immutable reports. W05
private-state recovery and whole-unit/production acceptance remain open.


## W05 shared recovery evidence — locally verified, full scenarios open

The canonical [W05 proof](../../../evidence/P05/P05-W05/manifest.json) records five
actual HTTPS/Keycloak/BFF/PostGIS recovery inventories and ten fresh full
root/subpath rendered synthetic recovery cells. The rendered exercise uses the
production Account/SessionProvider and a test-only private preview/draft plus
operator fault controls, not a product MapLibre/editor/permission-management UI.
It checks offline, expiry and provider reauthentication, local policy outage and
same-page draft recovery, revocation, delayed authorized response fencing and
account disabling with independent public access. Clearing is bounded at eight
seconds in a visible responsive document (5s poll + 3s deadline); hidden/offline
hooks clear immediately. Suspended browsers/already delivered data have explicit
limits. Drafts are memory-only and full-page sign-in/reload discards them.

Current provider/permission/delivery/control inventories pass 7/10/13/10; fresh
identity and foundation runs pass 20/70 cells. Native expiry tests specifically
cover a fresh login with an expired cookie, after the rendered test exposed its
prior callback rejection. Existing live-session/logout/account-swap guards pass.
Current lifecycle, CI and packaging regressions pass; unchanged database/data/job
reports are explicitly reused after input/artifact hash verification. Commands,
paths, observed failures/corrections, version/hash receipts and remaining limits
are in [the implementation record](implementation.md#w05-continuation-locally-verified).

These are supporting shared-boundary assertions for T021–T025/T029 and existing
T023/T031, not closure of their complete product/organisation/cache/network/UI
variants. No scenario status above changes. Actual feature adapters, physical
devices, provider-only disable synchronization, distributed/recovery fencing,
source rights and production acceptance remain open. No unit lessons file is due.
