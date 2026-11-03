## Bounded DEM-use proposal — 2 November 2026

Prepared `HumanResponsibility/dem-use-proposal-2026-11-02.md` from the retained exact TIFF,1November complete negative feasibility review and full-terms receipts. The original rehash matches a58736cc901e3baca38721d0dd4b1048bf2a67328592e93420c7413d5012ae02; no duplicate parse, copy or download. Measured conversion/pixel proof is reused, with DSM/no-data/fill/localepoch/datum/independentaccuracy limitations unchanged. Intended next scope is one-tile inactive local visual hillshade/surface inspection; no source admission, public production use, routing/deck/clearance precision or national claim. Exact reviewer/agent outputs and blockers are in the packet. Pitfalls CP-002/006/009/018/023/037 apply: received data, technical review, independent decision and original acceptance remain distinct. Documentation/receipt-only work; no added tests or completion-only lessons. No acceptance-count change.

# OG02 — Actual implementation progress

**State:** in progress; W01 locally verified. The complete source-feasibility
phase remains open. No production source is admitted and no lessons file is
created for this unfinished phase.

## Implemented and tested

The source manifest schema and `tools/source_intake.py` implement bounded
binary intake, SHA-256 identity, atomic immutable content publication, separate
original/derived identities, exact terms snapshots, separate job histories and
independent source-admission gates. Source URLs discard userinfo, query and
fragment before persistence; supplied credential headers are not copied.

`make source-tests` passed **18 tooling tests**, including real local files,
concurrent duplicate acquisition and a genuinely truncated loopback HTTP
response. These support source-engineering correctness; they do not count all
18 source-dependent P01 scenarios as accepted or admit national data.

Accepted tooling run: [20261019T053132.646517Z](../../../evidence/P01/tool-tests/20261019T053132.646517Z/observations.json);
[actual log](../../../evidence/P01/tool-tests/20261019T053132.646517Z/unittest.log);
[W01 evidence](../../../evidence/P01/P01-W01/manifest.json).

## Actual acquisition findings

- The public-source probe obtained catalogue/announcement/SoI notice/FAQ and
  OSM copyright responses. [Probe report](../../../evidence/P01/source-probes/20261019T051814.243053Z/report.json).
  Portal/notice bytes are metadata, not postal or coverage dataset originals.
- A **458,451-byte** OSM development sample was preserved
  with an immutable checksum and copyright snapshot. It contains
  **1,148 nodes, 125 ways and 50 relations**.
- Inspection found **1,684 missing referenced entities**.
  The sample is useful for bounded inspection and is not accepted as a
  reference-complete graph/cartographic build. Source-level effective date and
  declared-CRS evidence remain unverified; object edit dates do not substitute.
- At that historical run, actual postal and approved political/coverage originals were missing. See the newer receipt below; postal candidate bytes are now supplied.
  The specific 1:15M SoI notice requires intended-use/product review; other
  products retain their own separate terms. DEM/auxiliary admission remains open.

[Actual feasibility dossier](../../../evidence/P01/feasibility-dossier.json) records
counts, source-age uncertainty, unsampled strata and unknown national costs.
No national completeness/cost estimate is inferred from the tiny sample.

## Commands

```sh
make source-tests
python3 tools/source_intake.py ingest-local --spec PATH_TO_SPEC --file PATH_TO_ORIGINAL --terms PATH_TO_TERMS
python3 tools/source_intake.py check PATH_TO_ACQUIRED_MANIFEST
```

Intake defaults to a 100,000,000-byte ceiling; larger originals need an explicit
reviewed byte/storage budget. Source dates may be ISO dates at their actual
granularity; do not fabricate midnight. `check` reports eligibility/blockers
and performs no production activation.

Originals/partial attempts live under Git-ignored `data/originals/`; candidate
manifests live under `data/manifests/sources/`. Every successful intake starts
authority, permission and quality pending. Downloading bytes never auto-grants
rights or quality. CAS read-only files and hashes detect accidental corruption;
this convention is not a WORM guarantee against privileged filesystem changes.

## Required input and next safe action

Read [human-responsibility.md](HumanResponsibility/human-responsibility.md) and its receipt checklist. Postal candidate files and commercial/public intent are now received; exact provenance/terms/dates and the directory remain open. Political/coverage work is deferred by direct user request, with no current submission requested. Docker is now verified after the user started it;
the earlier missing-engine finding remains preserved as historical evidence.
Continue labelled fixture work; preserve current evidence and all unresolved
gates. Do not close the whole phase or create its lessons file yet.

## 2026-10-19 uploaded sources and actual-data progress

**No production admission or whole-unit acceptance is claimed.** The user supplied
11 files (360,959,541 bytes), confirmed commercial/business and daily public use,
and deferred political/coverage work. The selected source-review role is
`MapsDataApprover`; no account or RBAC grant was created. Every uploaded file was
preserved and its immutable copy hash verified.

Both GeoJSON files contain 19,312 features/unique PINs, 21,204 components, 514 holes
and 3,340,177 coordinate positions. Properties match for all PINs. Nine feature
representations differ, including coordinate content for 509129; all nine pairs
are topologically equal and valid in actual pinned PostGIS. Initial 22-instance
and targeted 18-instance samples had no invalid/empty geometry. This is bounded
sampling, not full-source validity, accuracy, gap/overlap or official authority.
Five new Go **engineering inspector** tests passed; they are not product/API tests.

Uploaded Shapefile/DBF headers/indexes are consistent at 19,312 records; KML and
Parquet received limited framing checks. The uploaded PMTiles archive served
through Martin and one tile independently decoded (111 polygon feature instances).
Its z0–10 simplified/coalesced display geometry is not a canonical adjacency source.

A new actual OSM sample contains 2,321 nodes, 280 ways, 2 relations and zero missing
references in the returned set. Its copyright snapshot and source base timestamp
are retained. Pinned pyosmium semantic conversion, Valhalla graph build, Planetiler
archive build, real route/matrix/map-matching and independently decoded Martin tile
checks support bounded actual-source interoperability. The earlier incomplete OSM
sample and failed selector attempt are retained. These observations establish no
national completeness, production costs, source permission or full P02 acceptance.

The [detailed review](HumanResponsibility/source-review-2026-10-19.md) links exact
commands, input/artifact hashes, failed and successful runs, source findings and
remaining review. [Receipt checklist](HumanResponsibility/checklist.md) distinguishes
provided data from missing exact-source metadata/terms and the separate directory.
The current [dossier](../../../evidence/P01/feasibility-dossier.json) preserves its
previous version. All three candidate gate checks remain blocked as expected;
political acquisition stays deferred and `G-COVERAGE-SOURCE` stays open.

## Additional OSM uploads received later on 2026-10-19

Seven dated PBF extracts (India and six zones), 3,423,731,116 bytes total, now have
publisher MD5 comparison, SHA-256-preserved copies and header metadata. All match
the dated Geofabrik sidecars and report source time 2026-10-18T20:25:06Z. A bounded
relation-tag scan of the smallest regional file found 1,150 administrative
boundary relations. No full geometry assembly, national import/build, production
source admission or work-package acceptance was performed. Postal metadata/terms/
directory and remaining rights/quality gates remain open. See [the latest OSM
review and preserved failed/successful evidence](HumanResponsibility/osm-extract-review-2026-10-19.md).


## Download properties and user deferral

The user requested available file properties be inspected and the remaining
postal source information parked. A reusable read-only collector now uses the
native macOS xattr CLI for exact supplied filenames/Downloads counterparts.
Six files match uploaded SHA-256 and retain saved WhereFroms (Bharatlas/R2 and
Kaggle storage). The copied upload files lack that attribute; no attribute is
invented. The initial unavailable `os.getxattr` attempt is recorded. The
screenshot was preserved with matching SHA-256 and a receipt entry.

[Current evidence](../../../evidence/P01/download-metadata/20261019T143615.330431Z/report.json) and
[metadata review/deferral](HumanResponsibility/download-properties-review-2026-10-19.md)
record the exact scope. No network request or new dataset acquisition occurred.
The source metadata/terms/date follow-up is parked; source admission remains
pending and no work/scenario is falsely accepted. Directory purpose was
explained, with no new acquisition request. Independent implementation continues.

## Directory CSV and boundary metadata PDF received

The user subsequently supplied the separate directory and an AIKosh boundary
metadata PDF. Both originals were retained, copied to immutable storage and
SHA-256 verified. A bounded reusable inspector ran after six tiny tests passed;
an independent pandas read reconciled the actual CSV counts and mismatch sets.
There are 165,627 directory records and 19,586 valid distinct PINs. The existing
boundary index has 19,312 PINs; 19,302 overlap, 284 are directory-only and ten are
boundary-only. These are identifier counts, not spatial/coverage approval.

Coordinate diagnostics found 12,009 records missing one/both coordinates, 224
world-range violations, six non-numeric pairs and further suspicious positions.
Two exact duplicate extra rows and six candidate-key collision groups require
identity review. No silent deduplication, coordinate swap or upload edit occurred.
The CSV source manifest remains acquired with authority/permission/quality pending.

The two-page PDF was extracted, rendered and visually inspected. It names the
boundary catalogue/author, 2025-06-30 catalogue labels and Open Government License,
India. It does not supply full terms, an uploaded-resource checksum/version,
dataset-effective date or CSV metadata. Saved download metadata identifies the
CSV's API resource locator. Broader follow-up remains parked; no new human action
is requested and no work package/full scenario/source admission was accepted.

[Findings and integration flow](HumanResponsibility/directory-metadata-review-2026-10-19.md),
[receipt and independent reconciliation](../../../evidence/P01/directory-metadata-review/20261019T144236.302132Z/receipt.json),
[full inventory](../../../evidence/P01/directory-metadata-review/20261019T144236.302132Z/directory-inventory.json).
The original source documents and research supplemental plan remain unchanged.


## Source-admission research reopened — 26 October 2026

The user explicitly requested source research alongside the public integration and actual regional pilot. Reused the existing supplied-version/metadata/quality review; captured current bounded primary-source licence/catalogue pages and the dated Geofabrik checksum. The directory's discovered official CSV download returns 403; no bypass or source substitution occurred. AIKosh confirms the catalogue/OGD locator/licence claim but supplies no binding checksum/effective-date for the exact uploaded versions. Public embedded demo API keys are redacted with original-response hashes retained. Research is complete with unresolved admission gates, not source approval. See HumanResponsibility/source-admission-research-2026-10-26.md and evidence/P01/public-metadata-review/20261025T184940.011481Z/report.json. CP-006/009/018/023 apply; all source manifests and uploads remain preserved.

Source preservation review found a literal PDF filename with brackets omitted by a glob-based supplemental selection. The original intake receipt's exact upload_path supplies the correct literal path; both provided directory/PDF uploads, immutable copies and the properties image now verify as five paths. The independent filename control and final supplemental receipt are retained in the session development evidence. This is CP-031; it changes no resource bytes or admission gate.

## Publisher/source receipt reconciliation — 26 October 2026

Direct user correction confirms already-provided publisher information must not
be repeatedly requested. Rechecked the Department of Posts metadata PDF and CSV
receipt, human Kaggle origin, later exact version-1 ZIP-member SHA-256 match,
data.gov.in directory resource identity and the existing regional OSM boundary
inventory/assembly. Source selection and original uploads are unchanged; no new
data download, duplicate parse or national import is performed. Earlier missing-
origin wording is superseded; current checklist distinguishes provided receipt
from unresolved agent applicability/date/datum/quality and reviewer admission.
Broader country/coverage/political review stays deferred; no new PBF is requested.

Applicable CP-006/007/018/023/031/037. Original canonical-linked document bytes are
retained before updates by the source-phone-board preservation receipt. Reuse the
existing complete inventories and source hash comparisons; these metadata/role
corrections do not require native source reprocessing or new acceptance tests.
The board uses the explicit source/device status record without changing original
package/scenario outcomes, source admission or production. The combined current
UI/preview verification and exact commands/hashes are recorded separately under
evidence/P03/source-phone-board/ and the owning OG04 record.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 37 to 35. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Exact-source terms applicability, effective date/datum, directory/postal quality and reviewer admission remain open. Country/political review stays deferred; auxiliary/DEM admission is missing. Supplied publisher/origin information and original uploads are already received.

Coverage/reuse preflight: reuse existing proof records, frozen before/after
checklists and the unchanged dashboard binary/JS; validate all 909 decisions,
original assertion/checked-history preservation, exact evidence statuses/hashes,
current model/cache/source counts and the three existing checklist/narrow browser
cells. No new test suite, native maps build/import or whole-product rerun is
needed. Selected commands, exact input/output hashes, outcomes and retained
failures are recorded by the reconciliation verification receipt. Original
package/scenario/unit status and maps-first/identity/source/production gates
remain unchanged; no completion-only lessons file is due.

Verification of this reconciliation passes at `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`:
all 909 ledger decisions, original assertion/status/checked-history preservation,
evidence hashes/outcomes, eight existing focused Go race methods and all three
selected checklist/narrow browser cells, contracts-check, repository guard and
whitespace check. Runtime 36.334 seconds (browser 10.847 seconds); no skip, flake
or automatic retry. The exact earlier seven-cell dashboard implementation proof
is reused without relabelling its historical data/bytes. Live source counts are
827 unchecked / 895 checked across 35 owners, with 69 original packages open.
The final documentation/live closure is recorded in `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/report.json`.
Initial apply and scope-note-reference failures remain separate. No original
application scenario, phase, source admission or production gate advances.

## 27 October 2026 — reviewed acceptance execution

12 generated-source procedures accepted; actual publisher/terms/coverage/DEM admission remains open. See the canonical per-scenario manifests linked from validation and `evidence/acceptance/session/20261027T033159.374242Z/`.

Coverage preflight reused existing methods/helpers and source/proof closures; source HTTP replacement/recovery, CRS non-mutation, safe redirects, postal zero-length corner labels, rejected-graph reads, exact invalid-input hashes, whitespace PINs and cold DB-outage recovery extended their owning cases. CP-001/002/006/007/009/018/023/033 apply. Source tests passed 18/18 after retained first failures; current postal native/API/cache and browser inventories passed. The local browser runner now works without a preview tunnel. No whole-unit completion or lessons file is claimed.

### 27 October 2026 — current negative source procedures

Read owning plan/checklist/validation, current source-selection policy and actual
OG01 lessons; CP-001/002/006/009/018/023/031 apply. Reuse existing hashes, source
intake refusal and retained OpenCity reference metadata; no polygon reparse or
new full download. The bounded unauthenticated official CSV request still returns
403; public CKAN metadata is200. Large directory/GODL HTML snapshots hit1MiB cap
and are explicitly truncated, so they do not supply complete version terms.
Current selected90,323,809-byte supplied original hash is unchanged. Actual
source-admission check remains ineligible with permission/version/review blockers.
P01-T003/004/005 negative-procedure receipts now record actual observations, not
source admission. OpenCity remains reference-only/held. Full source, India,
quality, exact terms and production gates remain open. Evidence:
`evidence/acceptance/session/20261027T093122.960964Z/source-negative-114034/report.json`.


## 30 October 2026 — bounded actual search-source consistency review

Read owner plan/checklist/validation, existing metadata/terms/receipt/quality and
OG01 lessons. CP-002/006/018/023/037 apply. No raw input, source manifest, active
release or admission status was changed. Read-only original PBF/dump/read-model
hashes and retained extraction/import proof are bound in
`evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/source-review/report.json`.

All362,317typed feature identities and declared available geometry/footprints
were checked;48,045covered point rows independently matched original PBF point,
name/name-language and address tags. There are6,209source records with house and
street tags;32deterministically selected structured-address candidates are
prepared for review. The source/last-good native dump remain unchanged. Runtime
10.738seconds, measured peak149,602,304bytes under256MiB.

This is consistency review, not surveyed accuracy, source admission or independent
search-quality judgment. Existing three native forward/lookup canaries do not
prove all structured-address selection. Cross-state ambiguity, complete source
quality/terms/authority review and reviewer admission remain exact. No additional
source download, import, account, upload or production activation occurred.


### Native address observations — 30 October 2026

The read-only existing local native index answered64source-derived requests in
6.630seconds.32exact house/street requests retained22expectedsourceIDs and10empty
responses;32street-only queries did not return the particular addressID. These
are unjudged observations, not a recall score or permission to replace an ID.
The native search source/dump were rehashed after queries and remain unchanged.
No source/index publication, actual admission, Java operation or original
procedure closure occurred. Exact responses and expectedIDs:
`evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/source-review/native-addresses/report.json`.

## Original DEM negative feasibility acceptance — 1 November 2026

Target P01-T015 follows P01-W04/P01-W01 without changing their dependencies.
Applicable pitfalls CP-001/002/006/007/009/018/023 apply. Before expansion, inspect
source-intake test15 (three missing-field assertions), existing test18 (four-gate
admission), Go terrain raster/HTTP fixtures and browser capability-parser tests.
Extend test15 in place to document a2x2north-firstFloat32 synthetic grid with an
owned arbitrary metre reference, -32768no-data, valid zero, uncovered location,
development rights and16bytecost; check all seven absent fields independently.
Extend the existing client untrusted-capability test with green/theme-only and
terrain-named background styles; do not add another browser journey or admit
synthetic data. No application behavior change is needed.

Review the retained41,962,096byteCopernicus Bengaluru source by exacthash without
another DEM download/parse. Reuse all12,960,000converted-pixel checks and262,144
independent original-TIFF output-pixel oracles. Current licence, mirror and AWS
registry bytes match the retained capture; the product HTML bytes changed and
are retained separately with current metadata. Review encoding, exact sample
centre footprint,1arcsecondnative spacing, product-declaredEGM2008/DSM, unknown
local epoch/fill/no-data, conditional derivative-use obligations and source costs.
The two local binary objects total93,802,096bytes; conversion measured4.622s and
122,798,080bytepeakRSS. No national/cloud cost is inferred. The actual source
stays unadmitted and unavailable; no source-use approval is requested or inferred.

Fresh source-intake suite passes18methods in106.764s (longer than the preflight
estimate; cause not established). Focused Go race passes32cases including
known zero/void/uncovered, current admission and no-partialPNG HTTP503 fences.
Five client model methods pass, including explicit palette refusal. Reusable
review command and complete original-criterion mapping:
`python3 scripts/terrain/review_feasibility.py --review REVIEW --source-tests MANIFEST --output NEW_EVIDENCE_DIRECTORY`.
Exact run: `evidence/acceptance/dem-feasibility/20261101T131144.668711Z/`.

P01-T015 is negative feasibility acceptance; it does not require granting DEM
admission to demonstrate that missing data/evidence prevents terrain. All
terrain-present actual-source, surveyed accuracy, P01-W04/unit/source/production
and Java acceptance remain separate. Canonical original recording and current
shared gates are referenced in the run handoff after reconciliation. Preserve
historical test/doc bytes before changing their canonical references.

## Original stratified source feasibility acceptance preparation — 1 November 2026

Target P01-T017 is a negative feasibility dossier, following exact P01-W05
prerequisites with admission gates visibly open. It does not require granting
source admission to disclose missing geography/currentness/production costs.
Applicable CP-002/006/007/009/018/037; before changes inspect existing source
test17, actual PBF upload/manifest/header, country original-source15canary oracle,
complete archive869854tile QA and measured build/storage receipts. No postal
reparse, national source parse/import/build or political acquisition is repeated.

Four frozen actual original typed-ID/name/coordinate samples cover selected
metro(Bengaluru), mountain-region(Srinagar), coast(Chennai) and island(PortBlair)
points. Deliberately omit rural; these are sparse sampling points, not whole
stratum geometry/quality acceptance. Source PBF effective date is the actual
2026-10-18T20:25:06Z replication header and exact1,711,013,503byteSHAac4a79b54...;
acquisition/build/QA dates are separate. All four snapshot/individual-feature
freshness limitations and1816display-geometry omissions remain explicit. Current
publisher latest status and per-feature edit age are unverified, not fabricated.

Review measured raw PBF1,711,013,503/archive3,347,718,144/sealedcache8,240,109,955
bytes, final native-stage259.461s/4GiB cgroup peak, and six unmeasured cost/HA/
fullscratch/retention/throughput operands. These historical observations are not
fullstack or currentfree-space estimates, monthlytariffs or fundedHA promises.
The existing source-test17 retains island omission/unknown-source-date checks
and adds rural omission plus exact five-stratum completion controls. Only that
changed method runs fresh(0.005s); full prior source suite18methods remains
historical and is not relabelled current after a test change.

Reusable full review: `python3 scripts/sources/review_feasibility_dossier.py --dossier DOSSIER --output NEW_EVIDENCE_DIRECTORY`.
Current exact source/document/canary/cost/hash observations and all original
criteria: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/dossier-review/report.json`.
Actual original raw PBF hash is rechecked; no raw parse/build/admission, external
publisher call or Java operation. Dossier says national_completefalse and all
actual source gates remain open. Canonical acceptance follows full current
shared-gate/recording/integrity reconciliation; no whole-unit lessons file.


## Resumed source review / actual bounded DEM — 2 November2026

Targets owned here: P01-T013. User explicitly resumed source reviews;
identity/gateway work and long validation remain deferred. Current source-role
selection, original data and first failures are retained.

Still unfinished: P01-T013 — Approved political-display product/version/terms and distinct smaller supported footprint are not provided; extract boxes/postal unions do not establish this original precondition..

Actual source/quality review, exact commands/tool/input/artifact hashes and
complete criterion reviews: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z`. CP-001/002/005/006/007/009/012/018/023/033/040/042/043 apply. Existing fixture/oracles were
extended, not weakened; no alternate postal parse, duplicate upload, national
build or source-manifest production promotion occurred. Shared14CIgates are an
exact-current composite:73passingracepackages before the retained120stimeout,
only unfinishedreleasepool rerun, then four remaininggates.74testpackages and
20no-default-testpackages accounted. All first failures remain distinct.

Full work-package/unit/dependency/source/operator/identity/production gates stay
open. Do not create completion-only lessons before full unit acceptance.


## 3 November2026 — actual political references acquired; exact decision pending

The resumed source review acquired the official Survey of India outlineZIP and
English politicalPDF13th2026 with full primary notices/copyright/DST2021guidelines.
Immutable acquisition, hash binding and independent role declarations are recorded
at `evidence/acceptance/source-rights/20261102T233645.795471Z`. Source/version presence is now **provided**, separately from approval.
The outline is LCC_WGS84 projected metres;1,151rings/629,724points pass structural
checks. No WGS84 relabelling, transformation, map integration or production use.
Page/notice scale1:16million/1:15million and source-epoch uncertainty stay explicit.
Later DST policy and older restrictive notice are both retained; exact commercial
applicability is unresolved rather than declared a blanket ban or permission.

The concrete `political-operator-review-2026-11-03.md` and JSON proposal request
internal reference use and an operator review preserving named launch blockers.
This is required by original P01-T013/P15-T022; approval is not inferred from the
instruction to finish. Existing approved local DEM/search decisions stay valid.
Five existing distinct source contract checks pass; exact actual source hashes and
production admission refusals pass a fresh2.94sreview. No native/browser/load run,
postal reparse, duplicate dataset or Java identity/gateway change occurred.
Applicable pitfalls: CP-002/006/018/023/033/037. The first review helper assumed
matching DEM/search approval schemas and failed with KeyError; exact existing
schema-specific fields now checked, first helper/report preserved. No application
or source decision was changed to make a check pass.

Original acceptance delta **0** pending exact political/operator decision and the
independent official-postal/200case-routing evidence. Whole units and production
remain unfinished. Human decisions/resources are listed in the owning records.


## 3 November2026 — approved original political/operator reviews completed

Direct user reply **Approve internal references and blocked-launch review** is
retained with exact proposal/review/product hashes in OG02/OG31 resources and
`evidence/acceptance/source-rights/20261102T233645.795471Z/approved/20261103T000645.569427Z/operator-decision.json`. Original **P01-T013 and P15-T022 passed**;
canonical receipts retain every original precondition/step/assertion. Delta+2:
404/507scoped,65/168delivery,39Maps remaining. The nine-target batch stays
unfinished at7passed/2missing-input originals.

P01-T013 uses approved actual official internal political references and the
separate smaller approved local search footprint. Display, service admission,
completeness and national network reachability remain independent. P15-T022 uses
its explicitly allowed blocked-launch branch: eight actual products/terms/dates/
geography/publication obligations are reviewed and every unresolved source/rights/
quality/operator requirement visibly blocks production. General gates, parent work
packages/dependencies and whole units remain unfinished; no political map runtime
integration, redistribution or commercial permission is inferred.

Fresh1.88sexact-current54input/10artifact review rehashes the prior complete
source/terms/container/visual checks and five existing unique source contract
checks; no unchanged native/browser suite was repeated. Exact decision and
original acceptance assertions were reviewed fresh. Prior initial failures remain
unchanged. Applicable pitfalls CP-002/006/007/018/023/037. No source/application
code, national build, identity/gateway service, long validation or source promotion.
P07-T030/P09-T030 retain their independent original source/reviewer/workload gaps.


## 3 November2026 — prior source confirmation reconciled after user correction

The user correctly noted prior source confirmation was supplied. Read the actual
26October Kaggle-origin and exact-version-byte confirmation records and the
19October directory/Department-of-Posts metadata review/receipt. These are
**provided**, not missing human input. Exact selected90,323,809byte SHA and remote
version1 match remain recorded; original uploads are unchanged. The agent's
question conflated supplied provenance with remaining upstream authority/terms/
effective-date/quality validation. That wording/ownership is corrected. No repeat
origin confirmation, duplicate upload or user-authored route/geometry example is
required now. Reconciliation: `evidence/acceptance/source-reference-math/20261103T005959.348378Z/prior-confirmation-reconciliation.json`.
General source/production admission remains a separate agent validation/reviewer
gate; no upstream right or official-byte authentication is invented.


## 3 November2026 — full selected-source validity and cross-feature review

The previous session stopped after sample/reference component checks although
full-source validity was still agent-owned and ready. Completed the distinct
read-only indexed review:19312/19312valid original polygons;56901intersecting
pairs;5smallinterioroverlappairs across6codes. All five witnesses are strictly
inside both original decimal polygons under an independent exact rational test.
ReferenceWGS84areas4.26–5.24m²; pairwise areas are not disjoint physical totals.
PeakRSS176750592bytes; fullquality4.505s. No geometry/index/source repair or
regeneration, held input parse, import, publication or admission occurred.

All10actualproductSQLdirections correctly returnOVERLAP_DEFECT/zerodefaultshared
border. Initial comparison failed because its reverse expectation incorrectly
reused the forwardDE9IMmatrix. Swapping geometries transposes the matrix; the
corrected strict full-matrix/class/length comparison passes. First failure and
source bytes retained.14existing/extended postal-math/quality methods pass.
Native fixture was1CPU/256MiB/networknone/readonlysource and removed.

Preflight, inputs, commands, exact checks and scope:`evidence/acceptance/independent-nine/20261103T034933.394320Z/preflight.json`,
`cross-feature-preflight.json`, `product-overlap-preflight.json` and
`source-quality-review.json`. CP-001/002/006/007/009/018/023/031/033/037apply.
Reuse the selected90MBoriginal/index; no duplicate source dataset was parsed.

Whole-source canonical quality needs explicit treatment of509129/584133/584140/
786182/792120/792130. The original five-stratum source sample pairs are not
affected, so these defects are not a blanket blocker for independent regional
variants. Exact official source/terms/effective-date applicability and an admitted
postal/adjacency release remain separate P07-T030requirements. Origin/version/
metadata/math are provided; no repeat confirmation/upload/example request.
No original closed:405/507scoped,66/168delivery,38Maps remain. Whole-unit and
completion-only lessons remain pending.

Current review-only source metadata now reuses the provided exactKaggleversion1receipt, assigns the verified distributor identity/resource and retains the original content-addressed object/acquisition time. FullCC0text was fetched from its official plain-text link after the HTML request was unavailable; this supplies text only, not upstream applicability. Current authority/permission assessments and quality artifact are bound to exact source/licence hashes; canonical admission remains refused for specific real unknowns. No oldmanifest/source/productionstatechanged. One helper mixed relative and absolute proof paths and failed before manifest update; corrected normalization and retained first failure are in `evidence/acceptance/independent-nine/20261103T034933.394320Z/assessment-first-failure.json`.


## 3 November 2026 — user-supplied mirror research reviewed

The user reported the official source unavailable during maintenance and supplied
Bharatlas/Kaggle as interim metadata references. Review of these two pages is
now authorised; this does not resume unrelated external searches or downloads.
Retained page snapshots and extracted publisher metadata: `evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json`.

Bharatlas labels 19,312 polygons as data.gov.in/GODL-India, with a May2025 source
period and mirror retrieval2026-05-21. It names `yashveeeeeeer/india-geodata` as
publisher, links the government homepage rather than an exact resource, and
lists GeoJSON90,323,643bytes. Retained Kaggleversion1is90,323,809bytes with
SHA256fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947.
The166byte declared-size difference rules out assuming identical current files
from count/name alone. No new dataset was downloaded, parsed or selected.
Prior Kaggle exact-version receipt is reused; its CC0label remains separate from
the new mirror GODLlabel. Mirror dates are recorded as claims, not invented
source-effective timestamps. The page also describes Voronoi approximations;
this attributed limitation is retained without claiming independent survey proof.

This advances corroborating provenance/format/licence metadata. It does not yet
establish exact government-byte/version/terms applicability or admit a source.
The six-PIN inactive quality candidate, original file/index/release and prior
mathematical/native results remain unchanged. No repeat source confirmation,
upload or user-authored examples are required. An optional scoped request to
inspect the named publisher provenance is pending; no third-site research was
performed without a reply. ApplicableCP-002/006/007/018/023/033/037. Existing
coverage is reused; no new code/test/native run is needed for metadata records.
Original accounting remains405/507scoped,66/168delivery,38Maps remaining,delta0.


## 3 November2026 — bounded publisher provenance follow-up finished

The user authorised the necessary follow-up with a strict ten-minute ceiling.
Started10:33:06UTC,deadline10:43:06UTC; research stopped early. Inspected pinned
repositorycommite4d776828a8fc08ef1204f5ba8f4c5ca53077eda,postalREADME/metadata,
releaseAPIassetchecksums,postal catalogue and repositoryOGLnote. No dataset
payload was downloaded, no source reparse/native rerun or release/admission.

The source chain still does not provide the exact governmentresource/version/
checksum or an independently verifiable transformation tying the retained raw
KaggleGeoJSONto that original. Bharatlas saysGODL-India; publisherREADMElabels
releasefilesCC0; postal-groupmetadata/catalogue saysCC0/CC-BY4. The repository
OGLnote explicitly applies toPMGSYroads,not postal boundaries. Generic2024group
metadata does not establish the mirror'sMay2025claim or exact source-effective
date. TransformedParquet/PMTiles/GeoJSONL7zchecksums are provided but are not
checksums of the retainedrawGeoJSON. Findings are recorded without assuming
that differing byte lengths mean differing geometry or that any label is illegal.

**Why originalP07-T030cannot complete:** admitted actual officialsource is an
explicit originalprecondition; these records corroborate the product but do not
establish exact upstream admission. Originaladmittedpostal/adjacencyrelease
acceptance also remains. Exact missing evidence is a dataset-specific preserved
or authoritativegovernmentpublication/metadata record binding product/version to
the retainedbytes or documenting a verifiabletransformation, and its applicable
licence/effective-date basis. ExistingmetadataPDF,Kagglebyteproof,quality and
mathematicalresults remain provided within their actual scopes.

Evidence:`evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json` and `evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/HANDOFF.md`. The earlier pending optional
publisher question is resolved by the authorised bounded review. No new question,
repeateddatarequest,backgroundsearch or another retry is due. Research is now
stopped pending user direction. Originaldelta0;405/507scoped,66/168delivery,
38Mapsremaining. P13timing remains deferred; identity/gateway untouched.


## 3 November 2026 — postal source follow-up closed by user decision

Reviewed the supplied research document and named ramSeraph release entry. The
entry directly linksDatagov_Pincode_Boundaries.geojsonl.7zto the government
catalogue andGODL, separately from legacyPincodeBoundaries. Exact asset metadata
and documentSHA256are retained at `evidence/acceptance/postal-user-decision/20261103T104010.663346Z/review.json`. No dataset download or
source reparse. The document's embedded repair/snap/buffer/KNN/reimplementation
suggestions were not executed; existing exact topology/quality behavior remains.

The user explicitly directs assuming the selected source valid and closing this
follow-up without repeating it. Decision:`phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/postal-source-validity-decision-2026-11-03.json`. This supersedes earlier
current source-validity/authority follow-up blockers for the accepted postal
baseline. Treat it as a user decision,not a fabricated independent authentication
result. No further input/research/download on this issue; do not mention it in
later user updates unless explicitly requested. Continue only remaining actual
postal product/release/acceptance assertions. Historical receipts/source bytes,
selected index and active releases remain unchanged. CP-001/002/006/007/018/037.
No new tests are needed for an input decision; existing source math/quality and
native evidence are reused. No original procedure relabelled as a passed run.
