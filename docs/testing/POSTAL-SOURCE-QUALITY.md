# Selected postal source quality review

The existing byte-range index supplies unchanged original features; do not parse
held/duplicate polygon files or rebuild the index for this check. Source selection
remains in config/data-source-selection.json. Use the pinned postal-math runtime:

```sh
.tools/postal-math/bin/python -m unittest discover -s tests/national -p test_postal_pair_oracles.py -v
.tools/postal-math/bin/python scripts/sources/review_postal_validity.py --cross-features --output evidence/P01/postal-quality/UNIQUE-RUN
.tools/postal-math/bin/python scripts/sources/review_postal_overlaps.py --review evidence/P01/postal-quality/UNIQUE-RUN/report.json --output evidence/P01/postal-quality/UNIQUE-WITNESS
```

Exit2fromvaliditymeansreviewcompletedwithsourcequalityfindings,notatoolfailure;
exit1meansinputs/runtime/verificationfailed. Never alter a source to make the
review pass. Prefix/range/hash/code/tail checks prevent omitted/duplicated source
features. Each original polygon is checked without repair; optional STRtree
candidate pairs distinguish interior overlap from legitimate edge/corner contact.
Bounds are128MiBsource/25,000features,2MiBperfeature,90seconds and512MiBobserved
RSSwithcooperativeabort; this is not a hard OS memory quota or a capacity rating.

All19312featuresarevalidbut5crossPINoverlappairswerefoundin56901intersecting
pairs. Exact rational ray crossing confirms a strictly interior witness in both
original decimal polygons. GeographicLib reference areas are4.26–5.24m², not
survey accuracy; pair counts must not be summed as disjoint physical areas.
Affected codes:509129,584133,584140,786182,792120,792130.

The unchanged product SQL reportsOVERLAP_DEFECT/zero default shared border in
all10directions. The comparison tool now transposes the fullDE9IMmatrix when
geometry order reverses; all original assertions remain. The initial false
comparison failure and corrected result are both retained.

Current evidence:`evidence/acceptance/independent-nine/20261103T034933.394320Z/source-quality-review.json`. No original source, active
release, topology threshold or source admission was changed. These findings do
not block independent unaffected regions automatically. Whole-source canonical
admission needs explicit quality/quarantine treatment; actual official lineage,
terms/date and admitted postal/adjacency release remain separate. Gap/coverage
claims need an admitted appropriate official footprint; no bounding rectangle is
a national coverage oracle.


## 3 November 2026 — inactive quality treatment completed

Added a pinned quality policy and reusable validator, using the existing full
19,312-feature/56,901-pair review. The inactive candidate preserves 19,306 exact
original byte ranges and quarantines the six whole affected PINs: 509129,
584133, 584140, 786182, 792120 and 792130. Source bytes, original index, directory
identities and the active release are unchanged. No geometry repair, admission,
complete coverage or neighbour inference follows from an exclusion.

Six distinct policy-integrity tests pass: exact partition and unchanged originals;
omitted/extra/duplicate exclusions; changed source/feature and duplicate defects;
duplicate PINs and malformed/overlapping ranges; re-inclusion/admission/coverage
claims; and changed/traversing/symlinked references. Existing 14 geometry methods,
full review and six independent pairs/12 SQL comparisons are reused.

Evidence and exact input/artifact hashes: `evidence/acceptance/source-agent-work/20261103T090439.174268Z/postal-quality-candidate/report.json`
and `evidence/acceptance/source-agent-work/20261103T090439.174268Z/CURRENT-RUN.json`. Applicable CP-001/002/006/007/018/023/033/037.
P07-T030 remains unfinished for official exact-byte/version/terms/date applicability,
source admission and original admitted postal/adjacency release acceptance.
Official research remains paused. No duplicate upload, confirmation or user-authored
reference is requested. Whole-unit acceptance and completion-only lessons remain pending.

Reusable candidate command (choose a new output directory):

```sh
python3 scripts/sources/postal_quality_policy.py --policy config/operator/postal-quality.local.v1.json --policy-sha256 169693062462ef1a5d8a9945b3fff2aec57c7ba65e47c58d794ea657212b86ff --output evidence/P01/postal-quality/UNIQUE-CANDIDATE
```


## Mirror identity clarification — 3 November2026

Bharatlas's current metadata declares19,312features/GODL-India andGeoJSON
90,323,643bytes. Existing Kaggleversion1is90,323,809bytes; the two copies have
not been proved identical. Reuse the selected Kaggle original and exact quality
receipts; no alternate source replaces it. Mirror licensing/source-period claims
are separate from authoritative exact-byte terms/effective-date validation.
New metadata evidence:`evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json`. No source reparse/download or admission.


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


## 3 November 2026 — P07-T030 sample acceptance passed

Completed the original five-stratum postal sample procedure using the accepted
existing data baseline. Canonical receipt:`evidence/P07/scenarios/P07-T030/manifest.json`; assertion mapping and
exact preflight:`evidence/P07/india-postal-acceptance/20261103T105226.014165Z/original-assertions.json` and `preflight.json`.
This supersedes older P07-T030 pending wording. One original closes:406/507scoped,
67/168delivery,37Maps remaining; production_ready=false.

The default graph builder/CLI still requires synthetic input. An explicit
accepted-source path now requires one release UUID, the recorded decision digest
and exact boundary/directory/coverage source-role hashes. It retains the same
maps_migrator capability, immutable canonical/result identity, transaction locks,
20second build/15second statement limits and128codes/20,000vertices/2,048pairs.
It refuses synthetic/accepted mode ambiguity, wrong release, missing/malformed/
duplicate/unknown JSON, symlinked/oversized receipt files and mismatched source
metadata. Changed decisions cannot reuse an existing immutable graph. Decision
metadata is provenance,not a bearer permission token. Runtime roles gain no grants.
No source validity discussion is reopened.

Selected ALL bounding-box contact candidates from the existing verified full
range index for ten targets:110001/110003metro,303008/303009rural,
175131/175143mountain,682001/682002coast and744101/744102island. The59unchanged
original features contain11,624vertices.74candidate pair references use exact
decimal-grid boundary checks and independent WGS84 lengths, reusing unchanged
prior six pairs.52directed neighbour references include edge/corner classes.
Only these ten targets claim complete adjacency in this snapshot; context and
unknown codes remain incomplete. No complete-country coverage is claimed.

The actual operatorCLI built release/boundary70303000-0000-4000-8000-000000000001
and content-derived adjacency947ea3ce-d3e2-8573-8c6d-c83bcb5a3e5b. Twenty actual
GoHTTP-handler neighbour results (default/corners) match source expectations;
ten source geometry reads preserve every coordinate/order after the required
Polygon-to-MultiPolygon wrapper. Directory-only lookup/geometry/neighbours,
unknown/context incompleteness and boundary/adjacency mismatch refusals pass.
An unchanged-data retry returns the exact graph identity; wrong source writes no
graph and changed decision returnsGRAPH_IMMUTABLE. The real PostGIS fixture is
capped at1CPU/768MiB; Go client1CPU/256MiB. Owned resources were removed.
No active serving release, Java component, national import or frontend changed.

Coverage review extended existing graph/native/CLI suites; no duplicate browser
or routing run. Unit/race/vet for postalgraph,CLI,postal,spatial pass. Original
eight native synthetic groups pass in `evidence/P07/graph-runs/20261103T105933.475460Z`. The new source subtest then
failed an expectedPolygon/canonicalMultiPolygon wrapper assertion. Original
source snapshots and failure remain; comparing ST_Multi(expected) under the same
strict ST_OrderingEquals corrects the harness. Only the new subtest was rerun;
it passes in `evidence/P07/graph-runs/20261103T110149.137013Z`. Exact executed-source reuse binding is retained; no
fresh full-native pass is claimed. A prior reference recorder duplicated left/
right keywords after calculation; fixed separate retry passes. CP-001/002/006/
008/013/018/023/033/037 apply. Whole unit/P07-W05 production rollout dependencies
remain separate,so no completion-only unit lessons file is created.

The separately requested archive comparison checked every19312PIN. All attributes
match and19311geometrycoordinate sequences match directly. PIN509129has different
component/ring/vertex ordering; normalized exact coordinates match at zero
 tolerance and its geographic set is equal. The raw FeatureCollection and JSONL
serializations differ. Original selected data,quarantine and validity decision
remain unchanged. Proof:`evidence/P07/india-postal-acceptance/20261103T105226.014165Z/archive-comparison-summary.json`.

Reusable current acceptance:

```sh
.tools/postal-math/bin/python scripts/postalgraph/india_references.py --output evidence/P07/india-postal-acceptance/UNIQUE-REFERENCES
python3 scripts/postalgraph/probe.py --india-reference evidence/P07/india-postal-acceptance/UNIQUE-REFERENCES
```

Reuse current references/native proof when inputs match. `--accepted-only` selects
only the distinct source subtest for a justified selective retry. The operatorCLI
accepts exactly one of `--synthetic` or `--source-acceptance-file ABSOLUTE-PATH`;
the latter JSON bindsrelease_id/decision_sha256/boundary_sha256/directory_sha256/
coverage_sha256. Keep the privateoperatorDSN and verifiedTLS boundary. Local
insecure connectivity is confined to the owned fixture command.
