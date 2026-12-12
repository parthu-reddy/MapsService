# OG29 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Scoped local input-security procedure P15-T006 passes (XC-T011 became user-scoped on 25 November 2026); final threat/dependency/Java/deployment acceptance still follows P12-W06 and remains open.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress; two original local procedures pass, with final system security acceptance open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Scoped local input-security procedure P15-T006 passes (XC-T011 became user-scoped on 25 November 2026); final threat/dependency/Java/deployment acceptance still follows P12-W06 and remains open.

## Work packages

- [ ] **P15-W01 — Complete threat model, dependency review and API/upload/cache penetration scenarios**
  - [ ] Acceptance: No unresolved mandatory critical/high security issue; exceptions explicitly owned.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P15-T002` — Threat model and dependency supply chain gate; execute all variants. **Passed on staging** — [receipt](../../../evidence/P15/P15-T002/manifest.json).
- [x] `P15-T003` — Invalid issuer audience key and expired session rejection; execute all variants. **Passed 25 November 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P15/scenarios/P15-T003/next-java-combined-runtime/manifest.json), [decisions](../../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md). `production_ready=false`.
- [x] `P15-T004` — Cookie CSRF CORS logout and session fixation; execute all variants.
- [x] `P15-T005` — Private resource path matrix includes every derivative; execute all variants. **Passed 26 November 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P15/scenarios/P15-T005/p15-t005-derivatives/manifest.json), [decisions](../../../execution/maps-priority/p15-t005-derivatives/DECISIONS.md). `production_ready=false`.
- [x] `P15-T006` — Injection stored content archive and URL import attacks; execute all variants.
- [x] `P15-T007` — Public tile and private source direct-access boundary; execute all variants. **Passed on staging** — [receipt](../../../evidence/P15/P15-T007/manifest.json).
- [ ] `P15-T008` — Telemetry secrets and location retention audit; execute all variants.
- [x] `P15-T024` — Independent client hosting and machine credential lifecycle; execute all variants. **Passed 27 November 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P15/scenarios/P15-T024/release-admin/manifest.json). `production_ready=false`.
- [x] `XC-T001` — Revoked private overlay with warm shared URL; execute all variants.
- [x] `XC-T011` — Compressed request crosses uncompressed limit; execute all variants. **Passed 3 December 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition after the user's 3 December decision reinstated compressed request bodies; [receipt](../../../evidence/P15/scenarios/XC-T011/compressed-bodies/manifest.json). `production_ready=false`.
- [x] `XC-T013` — Reverse proxy host and forwarded header poisoning; execute all variants. **Passed 25 November 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P15/scenarios/XC-T013/next-java-combined-runtime/manifest.json), [decisions](../../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md). `production_ready=false`.
- [x] `XC-T021` — Queued job outlives the editor grant; execute all variants.
- [x] `XC-T022` — Malicious custom data across every representation; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Dependency security continuation — 1 November 2026

- [x] Review current coverage and original criteria; retain exact pre-edit sources and SDK/dependency hashes, first failures and selective continuations.
- [x] Apply verified non-Java Go/URI dependency fixes and official Go 1.27.3 SDK pins; actual current Go application import closure has no reported known advisory matches.
- [x] Collect four npm SBOMs, current Go/Python/compiler inventory and six pinned-image SBOM/CVE reviews; keep missing seventh coverage and all mandatory image findings launch-blocking.
- [x] Four distinct supply-chain contract methods and current 14 shared gates as an explicitly recorded composite pass; no fresh full CI/browser/native image pass is claimed.
- [ ] Full original P15-T002 remains unchecked: complete tile-builder inventory, native-image remediation/applicability and final licence/support/architecture plus actual Java trust/predecessor acceptance.

- [x] Complete seventh native-image SBOM with pinned alternative full static catalogue and fresh vulnerability scan; all12subjects complete. Preserve both Scout failures and mandatory launch veto. `evidence/acceptance/supply-chain/20261101T115457.815110Z/completed-inventory/report.json`. Original final review remains open.


## Independent saved-area recovery — 3 November 2026

- [x] Direct read/identity failure cleanup, hidden exact-command same-account recovery and offline actor replacement verified in the scoped component/native tests: `evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/HANDOFF.md`.
- [ ] Full original Java-derived product/representation variants and whole-unit acceptance remain pending; scoped results above do not close original checkboxes.


## Independent metadata direct-failure recovery — 3 November 2026

- [x] Immediate private-field hiding, exact same-account draft/command recovery and offline actor fencing verified in declared component/native scopes: `evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/HANDOFF.md`.
- [ ] Original actual Java-derived product/representation variants and whole-unit acceptance remain pending; component/native fixture passes do not close original checkboxes.


## Independent saved-route denial recovery — 3 November 2026

- [x] Immediate route edit/creation denial hiding, hidden exact-command same-account recovery, receipt opening and actor fencing verified in scoped component/native checks: `evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/HANDOFF.md`.
- [ ] Full original actual Java-derived product/representation variants and whole-unit acceptance remain pending; scoped passes do not close original checkboxes.

- [x] Scoped P15-T002 licence/support and publisher architecture metadata
  review across all seven Maps image subjects. Exact new Caddy AMD64 and
  ARM64 candidate scans were reviewed and promotion rejected.
  [Evidence](../../../evidence/acceptance/supply-chain/20261104T021906.680631Z-p15-t002/review.json).
- [ ] Original P15-T002 acceptance still requires the complete exact-digest
  production architecture and current integrated trust evidence.


## Engineering-only code and tests checkpoint — 24 November 2026

- [x] `P15-T005` supporting assertions — **in-process verified; original procedure still open**. Expanded derivative-route body admission uses each owning limit, and the metadata actor/representation matrix checks private-projection boundaries. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
- [x] `P15-T007` supporting assertion — **in-process verified; original procedure still open**. The live public upstream receives only its configured URL, without client cookies, credentials, roles, host or forwarding headers. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
- [x] `P15-T024` supporting assertion — **in-process verified; original procedure still open**. A second-origin credentialless client receives exact MIME/CORS/cache/encoding behavior, HEAD, strong/weak 304 and a valid single-range 206. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
- [x] `XC-T013` supporting assertion — **in-process verified; original procedure still open**. Forwarded host fields cannot choose Java authority or replace the configured Origin policy. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
