# OG29 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Scoped local input-security/body-admission procedures P15-T006/XC-T011 pass; final threat/dependency/Java/deployment acceptance still follows P12-W06 and remains open.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress; two original local procedures pass, with final system security acceptance open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Scoped local input-security/body-admission procedures P15-T006/XC-T011 pass; final threat/dependency/Java/deployment acceptance still follows P12-W06 and remains open.

## Work packages

- [ ] **P15-W01 — Complete threat model, dependency review and API/upload/cache penetration scenarios**
  - [ ] Acceptance: No unresolved mandatory critical/high security issue; exceptions explicitly owned.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P15-T002` — Threat model and dependency supply chain gate; execute all variants.
- [ ] `P15-T003` — Invalid issuer audience key and expired session rejection; execute all variants.
- [ ] `P15-T004` — Cookie CSRF CORS logout and session fixation; execute all variants.
- [ ] `P15-T005` — Private resource path matrix includes every derivative; execute all variants.
- [x] `P15-T006` — Injection stored content archive and URL import attacks; execute all variants.
- [ ] `P15-T007` — Public tile and private source direct-access boundary; execute all variants.
- [ ] `P15-T008` — Telemetry secrets and location retention audit; execute all variants.
- [ ] `P15-T024` — Independent client hosting and machine credential lifecycle; execute all variants.
- [ ] `XC-T001` — Revoked private overlay with warm shared URL; execute all variants.
- [x] `XC-T011` — Compressed request crosses uncompressed limit; execute all variants.
- [ ] `XC-T013` — Reverse proxy host and forwarded header poisoning; execute all variants.
- [ ] `XC-T021` — Queued job outlives the editor grant; execute all variants.
- [ ] `XC-T022` — Malicious custom data across every representation; execute all variants.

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
