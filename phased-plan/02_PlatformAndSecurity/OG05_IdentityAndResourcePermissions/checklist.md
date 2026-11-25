# OG05 — Implementation checklist

**Current remaining work — revised 27 October 2026:** Integrate existing Java IdentityService/ApiGateway, map verified principals to Maps grants, connect protected feature adapters and verify combined controls/recovery. OIDC-only callbacks are conditional. Duplicate account/provider/token/gateway construction is removed; runtime integration remains deferred until the maps-stage review unlocks identity.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**Scheduling decision — 20 October 2026:** remaining login/session/account work
and product identity/permission integration are **deferred until core maps
implementation finishes**. Follow [the maps-first schedule](../../../docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md).
Preserve W01–W05 locally verified results and evidence; full feature/scenario and
whole-unit acceptance remain open. Do not resume this work merely because a maps
task is blocked.


**State:** P05-W01–W05 reopened for the revised Java integration; previous shared engineering remains historical. W05 has five native recovery inventories, ten fresh rendered synthetic recovery cells, twenty fresh identity cells, seventy fresh foundation cells and affected native/build regressions. Owning feature adapters and whole-unit acceptance remain open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [x] W01 prerequisites P03-W02/W03 are accepted. Isolated identity fixtures require no source admission; actual-source gates remain separate.

## Work packages

- [ ] **P05-W01 — Integrate existing Java IdentityService and ApiGateway with Maps browser sessions and trusted principals**
  - [ ] Revised acceptance: Combined Java/Go login, logout, expiry, key rotation and privileged authentication work; no tokens in URLs or browser persistent storage.
  - Historical scoped proof remains at `evidence/P05/P05-W01/manifest.json`; it is not combined Java-path acceptance.
- [ ] **P05-W02 — Map verified Java identities to existing Maps ownership, grants and separate publisher permissions**
  - [ ] Revised acceptance: Java identity cannot self-grant Maps authority; viewer, editor A, editor B and publisher matrix passes with current resource grants.
  - Historical scoped proof remains at `evidence/P05/P05-W02/manifest.json`; it is not combined Java-path acceptance.
- [ ] **P05-W03 — Integrate gateway identity with protected Maps API, tile, search, export, history, jobs and required machine access**
  - [ ] Revised acceptance: Verified gateway identity and current Maps grants protect every representation; spoofed headers, direct access and expired or revoked machine credentials fail closed.
  - Historical scoped proof remains at `evidence/P05/P05-W03/manifest.json`; it is not combined Java-path acceptance.
- [ ] **P05-W04 — Compose Java gateway controls with existing Maps audit, CSRF/CORS and operation limits**
  - [ ] Revised acceptance: Java/Go trust and control owners are explicit; mutations audit once; CSRF, replay, origin and payload limits retain safe correlated failures.
  - [x] Area-editor and saved-area Go guards reject a declared excess length before current-authority lookup without reading the body; streamed/expanded overflow is refused by the handlers before parsing — in-process verified; original procedure still open. [Engineering handoff](../../../execution/maps-priority/20261124-request-policy-engineering/HANDOFF.md) · [Review](../../../execution/maps-priority/pr-27-review/DECISIONS.md).
  - Historical scoped proof remains at `evidence/P05/P05-W04/manifest.json`; it is not combined Java-path acceptance.
- [ ] **P05-W05 — Verify combined Java identity/gateway and Maps revocation, account state, cache isolation and recovery**
  - [ ] Revised acceptance: Java session or account revocation and current Maps grant revocation deny protected access; private UI clears within the defined bound while public maps remain available.
  - Historical scoped proof remains at `evidence/P05/P05-W05/manifest.json`; it is not combined Java-path acceptance.

## Historical pre-amendment scoped acceptance

These checked rows record the old Go/Keycloak/shared-primitive scope. They are preserved as quoted history and do not count as completed Java integration.

> - [x] **P05-W01 — Configure OIDC/BFF sessions, privileged MFA and test identities**
>   - [x] Acceptance: Login/logout/expiry/key rotation work; no tokens in URLs or browser persistent storage. Clean app URLs exclude transient protocol callback codes.
>   - [x] Retain actual invocation, versions, observed results and evidence: `evidence/P05/P05-W01/manifest.json`.
> - [x] **P05-W02 — Implement scopes, ownership/grants and separate publisher permissions**
>   - [x] Acceptance: Viewer, editor A, editor B and publisher matrix passes at the native authority/domain transaction boundary. Product endpoint/representation integration remains with its owners.
>   - [x] Retain actual invocation, versions, observed results and evidence: `evidence/P05/P05-W02/manifest.json`.
> - [x] **P05-W03 — Add authorisation to API/tile/search/export/history/jobs and scoped machine-client access when needed**
>   - [x] Acceptance: No alternate-path denial bypass; role query/browser identifier grants no private access; machine expiry/revocation tested at the reusable shared representation boundary. Owning feature adapters and complete scenarios remain open.
>   - [x] Retain actual invocation, versions, observed results and evidence: `evidence/P05/P05-W03/manifest.json`.
> - [x] **P05-W04 — Add redacted audit/outbox events, CSRF/CORS and rate/payload controls**
>   - [x] Acceptance: Mutations audit once; CSRF/token replay/oversize attempts fail appropriately at the shared Go boundary. Full feature/scenario variants remain open.
>   - [x] Retain actual invocation, versions, observed results and evidence: `evidence/P05/P05-W04/manifest.json`.
> - [x] **P05-W05 — Verify revocation, inactive accounts, cache isolation and session failure UX**
>   - [x] Acceptance: Next server reads recheck current grants; the shared client clears registered private state within an eight-second visible/responsive-document bound. Product feature integration remains open.
>   - [x] Retain actual invocation, versions, observed results and evidence: `evidence/P05/P05-W05/manifest.json`.
>

## Primary scenario execution

- [x] `P05-T001` — Anonymous browsing remains public and writes are denied; execute all variants.
- [x] `P05-T002` — Unapproved viewer cannot self-elevate to editor; execute all variants.
- [x] `P05-T003` — Owner edit does not imply editing another owner; execute all variants.
- [x] `P05-T004` — Publish permission is distinct from create/edit; execute all variants.
- [x] `P05-T005` — Incorrect JWT issuer is rejected; execute all variants.
- [x] `P05-T006` — Incorrect JWT audience is rejected; execute all variants.
- [x] `P05-T007` — Expired or not-yet-valid session cannot mutate; execute all variants.
- [x] `P05-T008` — Unknown signing key and algorithm substitution fail closed; execute all variants.
- [x] `P05-T009` — Signing-key rotation preserves valid session policy; execute all variants.
- [x] `P05-T010` — Login regenerates session and logout prevents replay; execute all variants.
- [x] `P05-T011` — Privileged login requires the configured MFA; execute all variants.
- [x] `P05-T012` — Cookie mutation rejects missing or foreign CSRF proof; execute all variants.
- [x] `P05-T013` — Credentialed CORS allows only configured origins; execute all variants.
- [x] `P05-T014` — API direct-ID lookup does not disclose private existence; execute all variants.
- [x] `P05-T015` — Private tile path cannot bypass API resource grants; execute all variants.
- [x] `P05-T016` — Search and list pagination filter private resources before return; execute all variants.
- [x] `P05-T017` — Export and revision history reauthorise each request; execute all variants.
- [x] `P05-T018` — Queued job permissions are checked when work executes; execute all variants.
- [x] `P05-T019` — Machine credential cannot substitute for private user grants; execute all variants.
- [x] `P05-T020` — Machine expiry rotation and revocation are effective; execute all variants.
- [x] `P05-T021` — Grant revocation takes effect on next server read; execute all variants.
- [x] `P05-T022` — Permission cache never crosses actors or tenant context; execute all variants. **Passed 25 November 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P05/scenarios/P05-T022/next-java-combined-runtime/manifest.json), [decisions](../../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md). `production_ready=false`.
- [x] `P05-T023` — Concurrent revoke and edit serialise without unauthorised write; execute all variants.
- [x] `P05-T024` — Inactive account loses protected access without public outage; execute all variants.
- [x] `P05-T025` — Identity outage never downgrades protected reads to anonymous permission; execute all variants.
- [x] `P05-T026` — Idempotent retry produces one redacted audit mutation; execute all variants.
- [x] `P05-T027` — Rate limits cover identity network and expensive operations; execute all variants.
- [ ] `P05-T028` — Oversized requests fail before authentication-adjacent expensive processing; execute all variants. **Still open, 25 November 2026:** the uncompressed L−1/L/L+1 matrix (126 cases) meets the procedure; every compressed case is refused 415 at ApiGateway before reaching the expanded limit. The user decided on 25 November 2026 to keep that refusal: compressed bodies are unsupported. The scenario stays unfinished as user-scoped, not passed; [decision](../../../execution/maps-priority/next-java-combined-runtime/P05-T028-BLOCKER.md).
- [x] `P05-T029` — Client clears private UI state after session expiry; execute all variants.
- [x] `P05-T030` — External-service direct access cannot bypass trusted edge; execute all variants.
- [x] `P05-T031` — Response authorisation has a defined revoke ordering; execute all variants.
P05-T032 is conditional on selecting OIDC. Its original callback/PKCE/nonce procedure is retained in validation.md as history/reference; it is removed from the mandatory OTP/JWT checklist. P05-W01 still requires OTP replay and browser/session/account/return-location binding checks.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P05/P05-W01/manifest.json). [Recorded proof](../../../evidence/P05/P05-W02/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P05/P05-W01/manifest.json). [Recorded proof](../../../evidence/P05/P05-W02/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

W01 supporting signed-token/MFA/callback checks do not close T005–T008/T011
or the W02/W04 grant/outbox portions of T032. The exact local scope, retained
failures, current commands and 20 identity / 60 foundation rendered cells are in
[implementation.md](implementation.md). No whole-unit lessons file is due.

W02 prerequisites P05-W01/P00-W02, ADR 0001, the frozen permission contract and
OG01 actual lessons were inspected. The ten-case native matrix supports
T001–T004/T023; their full product/outbox/representation/session procedures
remain open. No new full scenario is checked. Six database, nine ingestion, ten
postal, eleven quality, eight OSM, ten job, eight lifecycle and five hygiene
cases pass. Current CI passes seven Python methods, 48 top-level Go race tests
and 54 HTTP schema observations. Prior rendered UI/protocol evidence is reused
within its original scope. No new human input or whole-unit lessons are due.

Final corrective verification is complete: anonymous private and missing reads
share the same non-disclosing denial, verified by the fresh native inventory.
Fresh lifecycle/CI/packaging passes; exact-current data evidence is reused with
all input/artifact hashes verified. The current W02 canonical proof supersedes
the retained initial W02 manifest.

W03 supplies a reusable current-authority representation boundary, encrypted
cursors, durable export execution/download checks and machine-worker lifecycle
with shared client quotas. Thirteen native inventories pass, including decoded
PostGIS MVT and observed SQL barriers for both response/revoke orderings. All
affected migration/data/permission/lifecycle/build regressions pass. T014–T020/
T031 gain shared-boundary support; complete feature/network/UI variants remain
open, and no new full scenario is checked. Default binaries keep domain adapters
unmounted. Next is W04. No new human input or whole-unit lessons are due.


W04 now supplies transactional redacted audit/outbox and durable actor/key/
command-bound mutation receipts with current-grant replay checks, plus exact
CORS/CSRF and bounded rate/compression admission. Ten native inventories,
twenty fresh rendered login cells and current affected migration/data/job/
provider/permission/delivery/lifecycle/CI/packaging regressions pass. First
failures, fixture budget choices, browser permission path and scoped prior-proof
reuse are retained in implementation.md. T012/T013/T026/T027/T028 gain supporting
shared-boundary evidence; no complete scenario is newly checked. W05 and
whole-unit acceptance remain open; no new human action or lessons file is due.


W05 passes five native recovery inventories and ten current full rendered recovery
cells using actual BFF/PostGIS delivery plus an explicitly synthetic preview and
operator fault panel. The observed stale-cookie reauthentication bug is fixed.
Current provider/permission/delivery/control, twenty identity, seventy foundation,
lifecycle/CI/packaging regressions pass; unchanged data reports are reused only
with verified hashes. Exact scope and first failures are in implementation.md.
No full scenario is newly checked. Product adapters, organisation switching,
physical/source/production acceptance remain open; no new human action or
whole-unit lessons file is due. Next safe package: P06-W01 / OG08.


## Engineering-only code and tests checkpoint — 24 November 2026

- [x] `P05-T028` supporting assertion — **in-process verified; original procedure still open**. Declared oversize metadata, relation, grant/job, saved-route, road-selection and road-metadata bodies now return 413 before Java/domain invocation with zero body reads; exact-limit and streamed controls retain their owning-handler behavior. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
- [x] `P05-T022` supporting assertion — **in-process verified; original procedure still open**. A→B→A requests through one adapter validate each relay and return only the current subject. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
