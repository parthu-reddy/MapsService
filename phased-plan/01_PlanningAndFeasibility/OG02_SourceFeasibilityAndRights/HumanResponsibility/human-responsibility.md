# OG02 — Human responsibility: source metadata and remaining access

## Current provision and ownership — reconciled 3 November 2026

This block supersedes missing-input wording in the dated notes below. Those
notes retain their historical context; they must not trigger repeated questions.

- Postal origin, exact distributor version/bytes, official dataset metadata and
  separate office directory are **provided**. Upstream exact-source applicability,
  terms/effective-date/quality admission remains **agent verification**.
- The exact bounded DEM, local OSM/search, four search expectations and internal
  political/operator decisions are **provided** within their recorded scope.
- Six mathematical postal pairs and12product-calculation directions are
  **agent-prepared and verified**.216short routing source cases on54roads across
  six windows/four profiles are **agent-prepared and verified**. User-authored
  neighbour answers or routing examples are not requested.
- Remaining postal release/admission and routing legality/coverage/full workload
  acceptance are **agent work**. Actual identity/gateway integration and long
  validation retain their separately recorded dependencies/deferrals.
- **No immediate user input required.** Before any later question, follow
  AGENTS.md, CP-037 and docs/development/INPUT-DECISIONS.md; reuse exact prior
  decisions and identify only the unresolved user-only decision/access, if any.

Current evidence: `evidence/acceptance/pending-maps/20261103T014753.566120Z/CURRENT-RUN.json` and `reference-review.json`.


**Updated 26 October 2026:** postal data and publisher/distributor information are already provided. The Department of Posts metadata PDF, data.gov.in directory resource identity, supplied Kaggle origin and independent exact version-1 byte match are recorded. Do not request those uploads or origin explanations again. OSM PBFs and administrative boundary candidates are also received. Broader country/political coverage review remains deferred; no additional PBF is currently requested.

Remaining source applicability/effective-date/datum and quality questions belong to agent validation followed by an explicit reviewer decision. Public catalogue dates and distributor licence claims remain distinct from complete source approval. These open checks do not mean the user failed to provide publisher information. Source admission and production publication remain open.

## Resources and receipt

Keep resources inside this folder's **`resources/`** directory, retaining the
original filenames. Existing files can stay where you placed them; do not
upload them again. The agent maintains [checklist.md](checklist.md), including
received/missing items and hash-verified copy destinations. The agent can copy
resources to whichever implementation/evidence folder needs them while keeping
the uploaded originals intact. Never place credentials, cookies, OTPs or keys here.

## Decisions already supplied

- Intended use: **business/commercial and daily public users**, with approved editors.
- Exact-source terms reviewer: **MapsDataApprover**, displayed as **Maps Data Approver**.
  This role reviews source/version, attribution and permitted redistribution/
  derivatives. A review responsibility does not grant rights from a publisher,
  and this record does not assign an account or implement an RBAC permission.
- Political/coverage work: **deferred for now**, to discuss when you return.

## Why political/coverage data was in the plan

Here, political means geographic boundary depiction: country/state/administrative
outlines, not political parties, opinions or election information. The original
plan also separates a supported geographic footprint from what is merely drawn
on the map. An approved country/administrative outline can support that work.
A bounding box, union of postal polygons or a successful road route does not
prove the correct national boundary or complete supported coverage.

This does not block the current independent map/editor, source-intake and tiny
engine experiments. `G-COVERAGE-SOURCE` remains open; deciding whether a particular
display/coverage requirement is deferred beyond release needs the later scope
discussion. No alternative political dataset will be acquired while deferred.

## Postal source follow-up: parked by your request

On 2026-10-19 you requested that available file properties be checked and the
remaining source-information questions be parked. That request is recorded.
The agent recovered saved download URLs from six hash-matching Downloads files,
including the Bharatlas/R2 locations and the other GeoJSON's Kaggle storage URL.
See [the file-properties findings](download-properties-review-2026-10-19.md).
No source-info file, terms snapshot or release-date research is requested now.

The remaining official resource/version attribution, dataset-effective dates
and exact terms review will resume when you ask to revisit them or we discuss
the later publication gate. They remain pending; deferral is not source approval.
Political/coverage acquisition remains separately deferred as already agreed.
Continue independent authorised implementation without repeatedly asking for
these parked inputs. Existing files do not need to be uploaded again.

## Postal-office directory: now supplied; no new upload requested

This means a table of post offices, usually including office name, PIN code,
office type, delivery status, district and state. A PIN can have multiple office
records. The boundary files describe geographic polygons; a polygon's single
`Office_Name` value does not prove a complete office directory.

A directory supports post-office/PIN lookup and data enrichment. It is
not required to display the existing boundary tiles or the current street-map
preview. The new CSV provides **165,627 office records and 19,586 distinct PINs**;
its receipt is fulfilled. Missing/invalid/suspect coordinates and identity/version
differences are recorded without altering the upload. The new PDF provides useful
boundary catalogue metadata, including a licence label; it does not describe the
directory CSV or supply full applicable terms. See [the new findings](directory-metadata-review-2026-10-19.md).
No further acquisition or human action is requested now. Any later concrete
request will appear here with steps, outputs and the exact feature it blocks.

## Actual map data

Your files supply postal boundary candidates and a tiled postal overlay. Roads,
buildings, land use, POIs and a routing graph need a separate map source. The
agent has now acquired a tiny actual Bengaluru OSM sample, checked all references
inside the returned set, built a Valhalla graph and Planetiler archive, and
exercised real route/matrix/map-matching/tile endpoints. This unblocks bounded
source/engine experiments; it does not establish nationwide data or admission.

The national India extract and six regional extracts are now supplied and match
Geofabrik published checksums. No additional OSM raw-data upload is currently
needed. A bounded regional tag check confirms administrative boundaries are
present; their geometry/conformity review remains separate. Required auxiliary/
coastline inputs, terrain DEM, source-rights review and measured importer/build/
storage budgets remain separate gates. No
all-India download/import/build, paid provisioning or DEM purchase is requested
from you now. See [the detailed review](source-review-2026-10-19.md).

**Affected work:** P01-W02 source metadata/terms and directory; P01-W03 deferred
political/coverage acquisition; remaining P01-W04/P01-W05 admission and downstream
real-data publication. Receipt does not close these acceptance gates.

Latest OSM receipt and findings: [osm-extract-review-2026-10-19.md](osm-extract-review-2026-10-19.md).


## Current source publication blocker — 26 October 2026

Your current request reopens agent research. The agent has completed live catalogue/licence research; the official directory download returns 403 and the catalogues do not bind the supplied versions to an official checksum/effective date. See source-admission-research-2026-10-26.md. This is a source-evidence blocker, not a new browser/engineering permission request.

When available, provide publisher-issued source metadata or an official original/checksum for the boundary files (GeoJSON SHA-256 fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947 or 5405c3d79e0f0dee854ffaa05007b45caa3da10775873e5551701714480b8f5e) and office directory (CSV SHA-256 701ee84ba125a914e7ffc979c0308b3a041b8adffa85ec9d5f4e0579ecf062e5). Required output: publisher/resource/version URL or document, exact checksum or a new official original, dataset-effective date, CRS/datum, and applicable full terms. Save non-secret resources under resources/; retain filenames. Do not provide API keys, sessions or credentials. If only a newer version is obtainable, label it as new rather than asserting equality.

The MapsDataApprover must record the eventual source/version/attribution/redistribution-and-derivatives review artifact once those inputs are available. This blocks production source admission, national publication and actual India acceptance; independent engineering and inactive regional experiments continue. Full technical/source QA remains agent work, not a request to rubber-stamp quality. Approved geographic coverage/coastline and national measured-resource/operator gates also remain separate.

## Agent work and genuine reviewer inputs

Agents reuse the exact receipts, source selection and previous full inventories; no duplicate geometry parse/download is needed for this clarification. Agents reconcile unresolved metadata, positional/identity findings and geographic quality, then prepare the evidence and a specific source-use decision. The reviewer assesses that prepared result; an existing role label is not itself an approval. No immediate additional publisher-info upload is requested. Resume the broader coverage/political work only under the existing scope decision.


## Original-18 source/DEM clarification — 30 October 2026

The user asked whether the group described as “10 source/DEM” needs action. That description was too broad: the selected set also includes scheduled Java/private workflows and a parked independent English quality corpus. Existing OSM and postal files and publisher/distributor information are provided; no duplicate upload is requested. Agent validation and a prepared exact-source-use review remain distinct from receipt.

The existing 28 October Copernicus Bengaluru DEM candidate is present and hash-verified; it has not been admitted. Agent next steps are to complete its exact source/terms/quality review, using the retained conversion and pixel evidence and the current publisher/mirror/licence snapshots. The candidate is 41,962,096 bytes, SHA-256 a58736cc901e3baca38721d0dd4b1048bf2a67328592e93420c7413d5012ae02. Exact local epoch/fill provenance and the sample's absent NoData declaration remain explicit; publisher/product dates are not substituted for them. A later human decision, if required, will name that concrete candidate and its scope. No DEM purchase, large download or approval is requested now. Without a separately reviewed sample the terrain-present variant of P06-T017 and terrain variant of P12-T002 stay unfinished; independently ready work continues. This does not reopen the parked corpus or political/coverage work.

Current actionable source/DEM split and exact inspected evidence: [review packet](../../../../evidence/acceptance/next18/20261030T040914.109098Z/dem-source-review/ACTIONS.md). No additional upload is requested.

**1November negative DEM feasibility:** the agent completed the concrete exact-source engineering review and negative terrain-gate checks at `evidence/acceptance/dem-feasibility/20261101T131144.668711Z/`. Receipt, negative feasibility acceptance and actual-source admission are separate. The existing sample stays unadmitted; no new upload/purchase or blanket source approval is requested.


## Concrete DEM proposal now prepared — 2 November 2026

The [bounded one-tile proposal](dem-use-proposal-2026-11-02.md) names the retained source SHA, local inactive preview use, technical unknowns, full-terms references, resource bounds and exact review output. Follow its final steps for an eventual source-use decision; no blanket approval or duplicate upload is requested. Agent no-data/quality/reference work remains separate. No reviewer decision is present, so actual admission and dependent terrain variants stay unfinished. Independent Maps work continues.


## Source review and bounded DEM decision — 2 November 2026

Source/data-quality reviews are resumed by the user's explicit instruction.
The user also explicitly approved `dem-bounded-review-2026-11-02.md` for local
Bengaluru terrain/hillshade tests and read-only surface profiles, accepting the
listed unknown fill history and local accuracy. Exact decision:
`resources/dem-source-use-decision-2026-11-02.json`. This is a non-secret text
decision; no account/role grant, new raster upload or production permission.

- [x] Existing original/converted DEM exact hashes rechecked; conversion reused.
- [x] Bounded local-use decision received and recorded, separate from source receipt.
- [x] Current Copernicus licence/product/mirror and full GODL Gazette captured;
  data.gov successful generic pages do not bind exact resource/version rights.
- [ ] General actual-source/production admission, political-display product,
  reviewed India postal/route corpus and applicable independent reference gates.

Source review: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z/source-review-report.json`.
No alternate postal source was parsed and original uploads remain retained.


## 2 November2026 resumed source review — Political/display role and exact source-use decisions

P01-T013 and P15-T022 need an approved political-display product/version/terms bound to actual bytes and a separately declared smaller service footprint. Existing OSM extract boxes, postal unions and catalogue labels are not an approved depiction. For selected postal bytes, bind any official source/version/effective-date and applicable rights evidence to exact hashes; existing Kaggle origin/version and directory metadata remain provided. Do not request a duplicate GeoJSON/CSV or call missing approval a missing upload.

Required non-secret output: `resources/source-role-use-decisions-2026-11-02.json`. Include actual source hashes, decision/evidence references, reviewer identity/role/date and accepted scope/limitations. No credentials. A missing review remains unfinished; approval is never inferred from an empty template or silence. Current technical review: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z/source-review-report.json`.


## 2 November2026 — additional exact bounded OSM/search decision

Provided: direct user reply **Approve bounded local OSM/search use**, retained by
OG15 in resources/local-search-source-use-decision-2026-11-02.json with exact
source301c12cf…/index2c2862ed…/proposal hashes, ODbL attribution and limitations.
Only the existing Bengaluru local search/index checks are approved. Original
source manifests/production authority and political/postal/India source gates
are not promoted. Separate four-case functional expectations were also reviewed
by User under OG15; source-use and technical runtime acceptance remain distinct.


## 3 November2026 — exact political/operator decision prepared

The official reference products are now provided directly from Survey of India;
do not request another upload. Review `political-operator-review-2026-11-03.md`:
it identifies exact hashes, original projected CRS, edition/scale/date uncertainty,
terms conflicts and the smaller approved local search footprint. Required action:
approve or decline exact inactive internal-reference use and the operator dossier
keeping unresolved commercial/source/quality/publication gates blocked. A direct
reply is sufficient; the agent will record the exact non-secret decision with
proposal/review hashes and reviewer/date. Silence is not approval. This decision
blocks P01-T013/P15-T022 original review only; it cannot supply missing publisher
rights, official postal lineage, independent reference cases or production gates.


## 3 November2026 — exact political/operator decision provided

- [x] Direct reply **Approve internal references and blocked-launch review** received and bound to exact product/proposal/review hashes; no repeat confirmation required within this scope.
- [x] P01-T013/P15-T022 original source/operator reviews completed at `evidence/acceptance/source-rights/20261102T233645.795471Z/approved/20261103T000645.569427Z/source-role-acceptance.json`.
- [ ] General political commercial/publication rights, national source/quality and operator compliance gates resolved; this bounded decision does not supply those rights.

OG02 decision: `resources/political-reference-use-decision-2026-11-03.json`.
OG31 decision: `resources/operator-source-rights-geography-review.json`.
Existing bounded DEM/search approvals stay unchanged. Other missing source and
independent-review inputs remain in their owners' records; no duplicate upload.


## 3 November2026 — source confirmation already provided; current ownership

- [x] Kaggle origin supplied by user, exact distributor version1 remote byte match recorded26October2026.
- [x] Department of Posts/Ministry of Communications metadata PDF and separate office directory already supplied19October2026.
- [x] Agent revisited those records after the user's correction; no repeat confirmation/upload is requested.
- [ ] Upstream authority/terms/effective-date/full-quality admission complete; this is separate agent review work, not a missing-upload claim.

Current receipt: `evidence/acceptance/source-reference-math/20261103T005959.348378Z/prior-confirmation-reconciliation.json`. User requested
agent mathematical postal comparisons and a few agent-created routing examples;
those are now prepared/verified in the owning OG11/OG14 resources. Existing DEM,
OSM/search and political/operator bounded approvals remain valid and unchanged.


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
