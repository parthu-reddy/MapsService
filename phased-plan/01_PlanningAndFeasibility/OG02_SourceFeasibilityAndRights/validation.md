# OG02 — Detailed validation

**Execution status:** 18 source-intake tool tests passed; W01 locally verified. Full P01 scenario acceptance and real-source gates remain open. See [actual evidence and scope](implementation.md).

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P01-W01 | Original and transformed objects cannot be confused; required fields validated | Locally verified; 18 source-tool tests and canonical W01 manifest |
| P01-W02 | Original bytes/hash obtained, or acquisition remains explicitly blocked; no fabricated pass | Candidate bytes received and sampled; official provenance/terms/directory still blocked |
| P01-W03 | Product/version/terms and country coverage documented | Deferred by user; production gate open |
| P01-W04 | Each source has a clear development/production role; free-form editor records need no construction-specific source | Tiny actual OSM probe complete; source admission, DEM and auxiliary gates open |
| P01-W05 | Each production dataset passes all four admission gates or is a named launch blocker | Partial dossier updated with named blockers; prerequisites remain incomplete |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P01-T001](#p01-t001) — Complete source manifest preserves original identity | happy_path | P01-W01 |
| [P01-T002](#p01-t002) — Missing required provenance blocks admission | negative | P01-W01 |
| [P01-T003](#p01-t003) — Official access obstacle is recorded honestly | recovery | P01-W02 |
| [P01-T004](#p01-t004) — Mirror does not inherit official authority | data_quality | P01-W02 |
| [P01-T005](#p01-t005) — Publicly downloadable source without derivative rights fails permission gate | negative | P01-W02, P01-W03 |
| [P01-T006](#p01-t006) — Terms change requires a new reviewed source version | data_quality | P01-W01, P01-W05 |
| [P01-T007](#p01-t007) — Same latest URL with new bytes creates a new object | concurrency | P01-W01 |
| [P01-T008](#p01-t008) — Interrupted download cannot become a complete source | recovery | P01-W02 |
| [P01-T009](#p01-t009) — Concurrent duplicate acquisitions preserve one verified identity | concurrency | P01-W01, P01-W02 |
| [P01-T010](#p01-t010) — Tokens and access URLs stay out of committed manifests | security | P01-W01 |
| [P01-T011](#p01-t011) — Directory offices are not equated with PIN polygons | data_quality | P01-W02, P01-W05 |
| [P01-T012](#p01-t012) — Mixed CRS and reversed coordinates remain feasibility findings | data_quality | P01-W02, P01-W03 |
| [P01-T013](#p01-t013) — Coverage product and political display roles are independent | data_quality | P01-W03 |
| [P01-T014](#p01-t014) — OSM extract requires complete dependencies | data_quality | P01-W04 |
| [P01-T015](#p01-t015) — DEM feasibility distinguishes colour theme from terrain | negative | P01-W04 |
| [P01-T016](#p01-t016) — Optional metadata source never restricts editor fields to construction | happy_path | P01-W04 |
| [P01-T017](#p01-t017) — Feasibility dossier reconciles source age and representative geography | data_quality | P01-W05 |
| [P01-T018](#p01-t018) — Source admission requires four independent gates | negative | P01-W05 |

## Reproducible procedures

<a id="p01-t001"></a>
### P01-T001 — Complete source manifest preserves original identity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T001/manifest.json). **Category:** happy_path. **Stable milestone:** P01. **Work:** P01-W01. **Coverage:** R03, U02, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use a permitted small source file and matching publisher/terms snapshot.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Acquire bytes; compute hash/size; record source date, acquisition time and original-object URI.

**Observable pass assertions**

- Manifest fields refer to the exact immutable bytes; transformed copies have separate identity and provenance.

**Planned evidence**

- `evidence/P01/scenarios/P01-T001/manifest.json`
- `evidence/P01/scenarios/P01-T001/source-manifest.json`

<a id="p01-t002"></a>
### P01-T002 — Missing required provenance blocks admission

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T002/manifest.json). **Category:** negative. **Stable milestone:** P01. **Work:** P01-W01. **Coverage:** R03, U02, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Remove publisher, checksum or source-effective-date fields one at a time from a candidate.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run the planned manifest-admission review.

**Observable pass assertions**

- Missing values are named; the affected gate is pending/rejected rather than inferred from a URL.

**Planned evidence**

- `evidence/P01/scenarios/P01-T002/manifest.json`
- `evidence/P01/scenarios/P01-T002/manifest-validation-report.json`

<a id="p01-t003"></a>
### P01-T003 — Official access obstacle is recorded honestly

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T003/manifest.json). **Category:** recovery. **Stable milestone:** P01. **Work:** P01-W02. **Coverage:** R03, R07, U02, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use an official resource whose normal access requires login/CAPTCHA or is unavailable.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt ordinary authorised acquisition; preserve response and required external action.

**Observable pass assertions**

- Original acquisition remains blocked; no fabricated original or bypass claim is substituted.

**Planned evidence**

- `evidence/P01/scenarios/P01-T003/manifest.json`
- `evidence/P01/scenarios/P01-T003/acquisition-blocker.json`

<a id="p01-t004"></a>
### P01-T004 — Mirror does not inherit official authority

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T004/manifest.json). **Category:** data_quality. **Stable milestone:** P01. **Work:** P01-W02. **Coverage:** R03, R07, U14, U19.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use a community mirror and an official directory reference.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare authority/licence/original evidence and assign intended role.

**Observable pass assertions**

- Mirror remains labelled comparison/development source unless its own admission evidence supports another role.

**Planned evidence**

- `evidence/P01/scenarios/P01-T004/manifest.json`
- `evidence/P01/scenarios/P01-T004/authority-comparison.json`

<a id="p01-t005"></a>
### P01-T005 — Publicly downloadable source without derivative rights fails permission gate

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T005/manifest.json). **Category:** negative. **Stable milestone:** P01. **Work:** P01-W02, P01-W03. **Coverage:** R03, U02, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use a downloadable candidate with missing or restrictive redistribution terms.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review runtime redistribution, derivatives, attribution and retention separately from availability.

**Observable pass assertions**

- Permission remains unresolved/denied for the affected use; download success cannot satisfy publication.

**Planned evidence**

- `evidence/P01/scenarios/P01-T005/manifest.json`
- `evidence/P01/scenarios/P01-T005/rights-review.json`

<a id="p01-t006"></a>
### P01-T006 — Terms change requires a new reviewed source version

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T006/manifest.json). **Category:** data_quality. **Stable milestone:** P01. **Work:** P01-W01, P01-W05. **Coverage:** R03, R32, U14, U48.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Keep a known source object and acquire a changed terms snapshot.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare licence evidence hashes and reassess candidate permissions.

**Observable pass assertions**

- Prior evidence is preserved; changed rights are reviewed before a new production admission.

**Planned evidence**

- `evidence/P01/scenarios/P01-T006/manifest.json`
- `evidence/P01/scenarios/P01-T006/licence-change-review.json`

<a id="p01-t007"></a>
### P01-T007 — Same latest URL with new bytes creates a new object

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T007/manifest.json). **Category:** concurrency. **Stable milestone:** P01. **Work:** P01-W01. **Coverage:** R03, U14, U48.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Acquire two different lawful byte payloads through the same test URL.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Calculate identity and create candidate manifests.

**Observable pass assertions**

- Distinct hashes create distinct immutable source objects; the first bytes are not overwritten.

**Planned evidence**

- `evidence/P01/scenarios/P01-T007/manifest.json`
- `evidence/P01/scenarios/P01-T007/object-identity-report.json`

<a id="p01-t008"></a>
### P01-T008 — Interrupted download cannot become a complete source

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T008/manifest.json). **Category:** recovery. **Stable milestone:** P01. **Work:** P01-W02. **Coverage:** R03, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use a fixture server that truncates a declared-length download.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Interrupt acquisition; resume or reacquire using the recorded policy; verify final checksum.

**Observable pass assertions**

- Partial bytes stay unadmitted; only a verified complete object can advance; prior complete object remains intact.

**Planned evidence**

- `evidence/P01/scenarios/P01-T008/manifest.json`
- `evidence/P01/scenarios/P01-T008/download-resume-report.json`

<a id="p01-t009"></a>
### P01-T009 — Concurrent duplicate acquisitions preserve one verified identity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T009/manifest.json). **Category:** concurrency. **Stable milestone:** P01. **Work:** P01-W01, P01-W02. **Coverage:** R03, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Start two workers acquiring identical fixture bytes.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Complete acquisition concurrently and inspect object/manifest state.

**Observable pass assertions**

- No partial overwrite or duplicate admission occurs; both attempts reference the verified checksum with separate job history.

**Planned evidence**

- `evidence/P01/scenarios/P01-T009/manifest.json`
- `evidence/P01/scenarios/P01-T009/acquisition-race-report.json`

<a id="p01-t010"></a>
### P01-T010 — Tokens and access URLs stay out of committed manifests

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T010/manifest.json). **Category:** security. **Stable milestone:** P01. **Work:** P01-W01. **Coverage:** R03, R23, U46.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use a synthetic credential-bearing redirect/query/header.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build a manifest and inspect logs/exported source evidence.

**Observable pass assertions**

- Credentials are redacted or stored in approved secret references; provenance retains a safe resource locator.

**Planned evidence**

- `evidence/P01/scenarios/P01-T010/manifest.json`
- `evidence/P01/scenarios/P01-T010/manifest-redaction-report.json`

<a id="p01-t011"></a>
### P01-T011 — Directory offices are not equated with PIN polygons

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T011/manifest.json). **Category:** data_quality. **Stable milestone:** P01. **Work:** P01-W02, P01-W05. **Coverage:** R07, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use one code with two offices, one multipart boundary and one code without geometry.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Count source features, unique codes, offices and geometry parts independently.

**Observable pass assertions**

- Counts match the hand-authored fixture ledger; no one-office-per-code or 19,312 global invariant is imposed.

**Planned evidence**

- `evidence/P01/scenarios/P01-T011/manifest.json`
- `evidence/P01/scenarios/P01-T011/source-counts.json`

<a id="p01-t012"></a>
### P01-T012 — Mixed CRS and reversed coordinates remain feasibility findings

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T012/manifest.json). **Category:** data_quality. **Stable milestone:** P01. **Work:** P01-W02, P01-W03. **Coverage:** R02, R13, U04, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use samples declaring different CRS plus an obviously swapped coordinate pair.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect schema, coordinate ranges and source CRS evidence.

**Observable pass assertions**

- Ambiguity/mixed sources are reported before admission; no silent CRS assignment or coordinate swap is accepted.

**Planned evidence**

- `evidence/P01/scenarios/P01-T012/manifest.json`
- `evidence/P01/scenarios/P01-T012/crs-review.json`

<a id="p01-t013"></a>
### P01-T013 — Coverage product and political display roles are independent

**Status:** passed within the declared source/operator review; [reviewed evidence](../../../evidence/P01/scenarios/P01-T013/manifest.json). **Category:** data_quality. **Stable milestone:** P01. **Work:** P01-W03. **Coverage:** R02, R03, U02, U09.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use approved political data and a smaller supported service footprint.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review source/version/terms and geography for each intended role.

**Observable pass assertions**

- Display, admission, completeness and reachability remain separate declarations; one role does not establish another.

**Planned evidence**

- `evidence/P01/scenarios/P01-T013/manifest.json`
- `evidence/P01/scenarios/P01-T013/coverage-role-review.json`

<a id="p01-t014"></a>
### P01-T014 — OSM extract requires complete dependencies

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T014/manifest.json). **Category:** data_quality. **Stable milestone:** P01. **Work:** P01-W04. **Coverage:** R03, R18, U06, U32, U35.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use a tiny extract missing a referenced way/relation plus a profile requiring coastline data.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inventory missing graph/cartographic dependencies and attribution.

**Observable pass assertions**

- Candidate is not reference-complete; required auxiliary inputs are listed before build acceptance.

**Planned evidence**

- `evidence/P01/scenarios/P01-T014/manifest.json`
- `evidence/P01/scenarios/P01-T014/dependency-completeness-report.json`

<a id="p01-t015"></a>
### P01-T015 — DEM feasibility distinguishes colour theme from terrain

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T015/manifest.json). **Category:** negative. **Stable milestone:** P01. **Work:** P01-W04. **Coverage:** R03, R05, U10, U13.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use DEM fixtures with documented vertical datum, no-data and uncovered cells.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review encoding, coverage, resolution, derivative rights and source costs.

**Observable pass assertions**

- Terrain remains unavailable where required evidence/data is missing; a palette-only style cannot satisfy terrain acceptance.

**Planned evidence**

- `evidence/P01/scenarios/P01-T015/manifest.json`
- `evidence/P01/scenarios/P01-T015/dem-feasibility-report.json`

<a id="p01-t016"></a>
### P01-T016 — Optional metadata source never restricts editor fields to construction

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T016/manifest.json). **Category:** happy_path. **Stable milestone:** P01. **Work:** P01-W04. **Coverage:** R20, U28, U50.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use source-backed road notes and unrelated unsourced editor attributes.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review source/provenance intake contract for both records.

**Observable pass assertions**

- Unsourced entries are labelled honestly and may use any supported bounded fields; no contractor-specific admission rule is required.

**Planned evidence**

- `evidence/P01/scenarios/P01-T016/manifest.json`
- `evidence/P01/scenarios/P01-T016/metadata-source-contract.json`

<a id="p01-t017"></a>
### P01-T017 — Feasibility dossier reconciles source age and representative geography

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T017/manifest.json). **Category:** data_quality. **Stable milestone:** P01. **Work:** P01-W05. **Coverage:** R02, R03, U02, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Use dated samples across metro/rural/mountain/coast/island strata with an omitted stratum.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare claimed coverage/currentness against sampled actual originals and cost/storage estimates.

**Observable pass assertions**

- Uncovered or stale strata and production costs are explicit; a small sample cannot establish national completeness.

**Planned evidence**

- `evidence/P01/scenarios/P01-T017/manifest.json`
- `evidence/P01/scenarios/P01-T017/feasibility-dossier.json`

<a id="p01-t018"></a>
### P01-T018 — Source admission requires four independent gates

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P01/scenarios/P01-T018/manifest.json). **Category:** negative. **Stable milestone:** P01. **Work:** P01-W05. **Coverage:** R03, U02, U14.

**Preconditions**

- Use authorised acquisition/storage and the P00 source-admission contract; label synthetic sample objects so they cannot satisfy actual-source admission.
- Prepare candidates passing three of availability/authority/permission/quality but failing the fourth.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Evaluate each candidate for development versus production use.

**Observable pass assertions**

- Every missing gate prevents its production promotion; blocker IDs and affected datasets remain explicit.

**Planned evidence**

- `evidence/P01/scenarios/P01-T018/manifest.json`
- `evidence/P01/scenarios/P01-T018/admission-gate-table.json`

## Participating procedures owned elsewhere


## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Current evidence boundary

The implementation record distinguishes tested local tooling from real-source acquisition, authority, permission, quality, source-age and representative-geography acceptance. Cases requiring missing actual originals remain pending/blocked; they are not marked passed by synthetic reviews.

## 2026-10-19 source receipt validation

[Detailed evidence and limitations](HumanResponsibility/source-review-2026-10-19.md)
record five passing Go inspector tests, two actual PostGIS sample runs, reference-
complete actual OSM conversion/graph/archive/endpoint checks, independent tile
parsing, uploaded-archive serving, additional format headers and expected blocked
admission checks for three candidates. None of these partial runs closes all
variants of a P01-T case. Checkboxes and full-scenario statuses remain open where
required sources, permissions, strata or additional variants are missing.

## Additional OSM upload checks

Seven positive publisher-checksum comparisons, seven PBF header reads and seven
immutable-copy SHA-256 checks passed. The smallest-region relation-tag inventory
confirms boundary candidates; geometry validity/member completeness/national
coverage remain untested. A format-autodetection failure and explicit-format retry
are preserved in the [OSM review](HumanResponsibility/osm-extract-review-2026-10-19.md).
These checks do not accept all variants of a source scenario or admit a source.

## New directory and metadata resource review

Six tiny tests passed for the reusable CSV inspector, followed by complete-file
inventory of 165,627 records and independent pandas reconciliation. All PINs are
valid six-digit identifiers; office rows, unique PINs, duplicates, missing/suspect
coordinates and boundary mismatches were counted separately. Both supplied files
and their immutable copies match their recorded SHA-256. Both PDF pages were
rendered and visually inspected. Exact logs, input/artifact hashes and findings
are linked in [the new review](HumanResponsibility/directory-metadata-review-2026-10-19.md).

These checks provide partial actual-source evidence for P01-W02/P01-W05 and
P01-T011/T012/T017/T018. They do not execute every planned variant, establish
positional correctness/office identity/currentness, bind full licence terms or
close source admission. Existing scenario/work statuses remain unchanged.

26 October receipt correction reuses the supplied metadata/directory receipt,
Kaggle version-1 byte confirmation, regional administrative inventory and bounded
polygon assembly. Publisher information is provided; source admission is pending
agent/reviewer validation. No new dataset parse/download or product acceptance.
The current source/device board and phone-preview checks, original bytes and
historical-proof preservation are recorded under evidence/P03/source-phone-board/.
