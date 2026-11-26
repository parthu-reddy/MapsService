## P09-T030 completed — 3 November 2026

Original **P09-T030 passes in its bounded actual dated-source corpus scope**.
240 distinct cases:216short+8long+8dense+8unreachable,60perprofile,all6strata.
Zero reviewed source-legality/path-coverage failures. Retained original geometry,
access/direction, dimensional/conditional/barrier/turn-restriction guards and
source-complete negative components support the judgments. No current-world-law,
optimal-route or whole-India coverage certificate is asserted.

The dated Geofabrik publisher checksum/header and retained OSM/Geofabrik terms
support a new **local corpus-only source admission**. The broad original source
manifest and all serving/production gates remain unchanged. All prior engineering
reports and their narrower flags/failures remain immutable; this later review
composes exact unchanged observations, rather than relabelling their old status.

A real Go application admission queue exercise against the existing native graph
passes24requests:oneactive,up to7pending,zero failures,complete drain. The existing
pool protocol test now checks waiting cancellation and recovery under race checking.
This measures application admission, not internal Valhalla stages. Historical route
engine queue depths remain unknown. Native memory peak456900608bytes is below the
unchanged512MiB cap; every case/run is within the existing local10s/180s QA limits.
All latency/error populations are retained, including dense initial804.754ms and
four initial engine154distance-guard failures excluded from the accepted240.
Staging SLOs and national/rated capacity are not certified by native observations.

Canonical evidence: `evidence/P09/P09-T030/manifest.json` and
`evidence/P09/P09-T030/india-corpus-and-histograms.json`.
Owning run: `evidence/P09/routing-acceptance/20261103T111836.249238Z/CURRENT-RUN.json`.
Original accounting:407/507scoped,68/168delivery,36Mapsremain;delta+1.
Whole OG14 and broader production dependencies remain unfinished; no completion-only
unit lessons are due. P13 timing stays deferred; Java identity/gateway is untouched.

# OG14 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Reviewed actual-source/profile/India legality and performance corpus, complete restriction/exact-edge/matching variants, private/product/device acceptance and regional alternate compatibility remain open. Primary four-mode regional routing and opt-in native path save/recalculation are verified.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress; P09-W01 locally verified; P09-W02 inactive maps candidate slice and P09-W03 synthetic coverage slice verified; P09-W04 four-profile and P09-W05 directions maps slices verified. Full OG14/scenario/source/production acceptance remains open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons (OG01; unfinished OG03/OG06 have no whole-unit lessons).
- [x] Resolve bounded engineering prerequisites/environment and independent fixtures. Actual source admission/rights and full geographic acceptance remain open under OG02; no new human action is due.

## Work packages

- [x] **P09-W01 — Build versioned graph artefacts and candidate serving pool** (local synthetic engineering acceptance)
  - [x] Acceptance: Source/config/engine/profile/artifact hashes recorded; readiness requires usable native graph and known route with actual canary endpoints.
  - [x] Retain actual invocation, versions, observed results and evidence: [canonical proof](../../../evidence/P09/P09-W01/manifest.json), eight native inventories, five ordinary graph race methods and current affected regressions; [first failures and limits](implementation.md).
- [ ] **P09-W02 — Implement bounded first-party routing adapter and capability discovery**
  Remaining for P09-W02: Production source/profile admission and complete original acceptance.
  - [x] Inactive maps candidate: only explicit car/auto smoke mapping; unsupported modes/options rejected; pinned context, exact SI/polyline conversion, ordered waypoints and strict limits verified in seven native/API inventories and 55 HTTPS observations.
  - [x] Mount and verify the bounded native routing adapter in the normal regional product. [Recorded proof](../../../evidence/P13/regional-final/20261026T091816.573472Z/report.json).
  - [ ] Remaining: Admitted source/profile coverage, full legality/exact-edge/matching and original participating scenarios.
  - [x] Current CI (84 ordinary Go race methods), eight lifecycle and five packaging cases pass. [Canonical W02 proof](../../../evidence/P09/P09-W02/manifest.json) retains commands, hashes, first failures and unchanged prior scopes; [implementation record](implementation.md).
- [ ] **P09-W03 — Implement input/snapped/path coverage and no-route states**
  Remaining for P09-W03: Admitted actual geography and original acceptance.
  - [x] Inactive synthetic maps slice: every requested point, both snapped endpoints of every leg and every original polyline6 segment must be covered by a graph/source-bound canonical product union. Holes/gaps, inclusive boundaries, disconnected NO_ROUTE and explicit failure states verified in nine native/API inventories and 30 HTTPS observations.
  - [x] Snapshot 63/64/65-region and 9,999/10,000/10,001-vertex limits, read-only denials, immutable snapshot/source context, real database stop/restart and cancellation/recovery pass. Current CI (86 ordinary Go race methods), eight lifecycle and five packaging cases pass; [canonical W03 proof](../../../evidence/P09/P09-W03/manifest.json) retains actual commands/hashes/first failures.
  - [x] Mount requested/snapped/whole-path coverage and no-route checks in the public regional product. [Recorded proof](../../../evidence/P13/regional-final/20261026T091816.573472Z/report.json).
  - [ ] Remaining: Admitted actual coverage/source/rights, original ferry/profile/all-source scenarios and private/full product acceptance.
- [ ] **P09-W04 — Validate auto, truck, bicycle and pedestrian profiles; optional motorcycle separately**
  Remaining for P09-W04: Reviewed actual-source legality/corpus and country/full acceptance.
  - [x] Inactive maps slice: 90 authored four-mode legality cases pass, covering directed paths, turn restrictions, flyovers, carriageways, access, mode-specific roads, dismount, all twelve SI truck boundary cases and hard ferry exclusion. Source-access refusal stays distinct from genuine native no-route.
  - [x] Candidate profile/coverage API passes 121 HTTPS observations; original-number precision, mode/control denial, immutable context, unavailable gates, cancellation/capacity and coverage dependency failure are verified. Current CI has 98 ordinary Go race methods; eight lifecycle and five packaging cases pass. [Canonical W04 proof](../../../evidence/P09/P09-W04/manifest.json) retains commands, hashes and first failures.
  - [x] Mount the four supported native profiles and verify bounded actual regional source canaries. [Recorded proof](../../../evidence/P13/regional-final/20261026T091816.573472Z/report.json).
  - [ ] Remaining: Reviewed actual-source/India restriction corpus, full exact-fraction/matching/original variants. Motorcycle remains unavailable, not newly required or activated.
- [ ] **P09-W05 — Build route panel, alternatives, instructions, waypoint editing and cancellation**
  Remaining for P09-W05: Observed regional alternate geometry mismatch; private product/device/source/full acceptance.
  - [x] Maps slice: native legal alternatives keep selected geometry/directed walk/metrics/narrative together; ordered/repeated stops, map picking, truck/static/dismount states, real API/native-proxy cancellation and stale-response guards pass 80 fresh root/subpath browser cells.
  - [x] Three native inventories, 90 legality cases, 12 first-party HTTP/schema responses, 120 map / 80 postal / 70 foundation rendered regressions, 107 ordinary Go race methods, eight lifecycle and five packaging cases pass. [Canonical proof](../../../evidence/P09/P09-W05/manifest.json) and [implementation](implementation.md) retain exact commands/hashes/first failures.
  - [x] Verify opt-in native selected-path save/reload/replacement/annotations in the owned fixed-principal fixture. [Recorded proof](../../../evidence/P10/P10-W04/manifest.json). [Recorded proof](../../../evidence/P13/regional-final/20261026T091816.573472Z/report.json).
  - [ ] Remaining: Actual session/private-product integration, admitted source/India/physical-device/full original acceptance; the observed regional alternate edge-walk mismatch remains unavailable.
- [ ] **P09-W06 — Run reviewed India route corpus and short/long/dense/unreachable measurements**
  Remaining for P09-W06: Actual India legality/performance corpus unexecuted; P04-W06/coverage/rights admission unsatisfied.
  - [ ] Acceptance: Mandatory legality failures zero; engine errors distinguished from genuine no-route.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P09-T001` — Graph readiness requires usable versioned graph; execute all variants.
- [x] `P09-T002` — Source, engine and build configuration identify graph release; execute all variants.
- [x] `P09-T003` — Coordinate order and units are exact; execute all variants.
- [x] `P09-T004` — Malformed, nonfinite and oversized routing inputs; execute all variants.
- [x] `P09-T005` — Every advertised profile uses its actual tested mode; execute all variants.
- [x] `P09-T006` — Directed one-way legality; execute all variants.
- [x] `P09-T007` — Prohibited turn and restriction relation legality; execute all variants.
- [x] `P09-T008` — Grade-separated crossing does not create connectivity; execute all variants.
- [x] `P09-T009` — Divided carriageways and legal U-turns; execute all variants.
- [x] `P09-T010` — Private and access-restricted road handling; execute all variants.
- [x] `P09-T011` — Truck dimension boundary and units; execute all variants.
- [x] `P09-T012` — Pedestrian and bicycle mode-specific access; execute all variants.
- [x] `P09-T013` — Disconnected rural and island destinations; execute all variants.
- [x] `P09-T014` — Coverage boundary includes declared boundary points; execute all variants.
- [x] `P09-T015` — Snapped point outside coverage cannot be accepted; execute all variants.
- [x] `P09-T016` — Inside endpoints do not authorise outside path; execute all variants.
- [x] `P09-T017` — Ferry and coastal coverage policy; execute all variants.
- [x] `P09-T018` — Ordered waypoints preserve visit sequence; execute all variants.
- [x] `P09-T019` — Alternatives retain selected path and instructions; execute all variants.
- [x] `P09-T020` — Identical and nearby endpoints have explicit semantics; execute all variants.
- [x] `P09-T021` — Stale calculation cannot replace newest route; execute all variants.
- [x] `P09-T022` — Cancellation propagates bounded resource release; execute all variants.
- [x] `P09-T023` — Timeout and engine failure differ from no route; execute all variants.
- [x] `P09-T024` — Graph switch pins each route and match chain; execute all variants.
- [x] `P09-T025` — Exact directed path identity survives engine adapter; execute all variants.
- [x] `P09-T026` — Basic map matching detects ambiguity and discontinuity; execute all variants.
- [x] `P09-T027` — Departure time is explicit and versioned; execute all variants.
- [x] `P09-T028` — No traffic feed means static ETA disclosure; execute all variants.
- [x] `P09-T029` — Routing quotas and sensitive location telemetry; execute all variants. **Passed 26 November 2026** on the owned two-edge Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P09/scenarios/P09-T029/nine-resilience/manifest.json), [decisions](../../../execution/maps-priority/nine-resilience/DECISIONS.md). `production_ready=false`.
- [ ] `P09-T030` — Reviewed India corpus and long-route resource envelope; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P09/P09-W01/manifest.json). [Recorded proof](../../../evidence/P09/P09-W02/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P09/P09-W01/manifest.json). [Recorded proof](../../../evidence/P09/P09-W02/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

- [x] Review the applicable small-job assertions/contracts and primary corrections; preserve submitted patches and first failure.
- [x] Pass current combined models, affected root/subpath Chromium/Firefox workspace and one shared CI/lifecycle/packaging selection.
- Historical scope limit: Whole-unit/full-original/source/India/device/operator/production acceptance remains separate. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.

## Verified functional regional continuation — 26 October 2026

Nine-item local application batch verified in scope; the existing original
acceptance checkboxes and dependencies remain unchanged. Reuse/selection, exact
commands, source/artifact hashes and first failures are in OG07 implementation.md
and `evidence/P13/regional-functional/20261026T081129.396771Z/report.json`.
Source/private/India/device/operator/production and whole-unit acceptance remain open.


## National worker engineering checkpoint — 29 October 2026

- [x] Separate local country routing policy, native resource supervisor, fresh graph manifest and tiny four-profile/quota/cancel/no-clobber engineering implemented.
- [x] Execute the single human-approved first country attempt; preserve actual nativeenhancement139failure and all failed data. This is not a successful country graph.
- [x] Reusable read-only graph/corpus verifier and exact failedgraph/node/reference diagnostics implemented and tiny/model checked.
- [x] Experimental fresh process-separated oneCPUrouting recipe matches ordinary tiny graph bytes and native route oracles; concrete retry proposal prepared.
- [ ] Separate human decision for country retry and actual successful national routing build/QA/serving remain missing.
- [ ] Complete original-source country corpus remains unprovided: node-limit and wall-time attempts retained; bounded progress/earlystop tooling is tiny verified only.
- [x] Separate search worker import/snapshot/quota/cancel/no-clobber and readonly fresh-cluster restore/source-query/query-role checks verified on tiny independent data.
- [x] Actual parentSIGTERM cleanup preserves everypreexistingcontainer and leavesnonewfixtures.
- [ ] Country search resource/source approval/build/restore/relevance/serving and national postal/admin/terrain composition remain unfinished. Original93procedures and production remain open.


### Approved country routing trial — 29 October 2026

- [x] One fresh split-process country graph build completes within its approved limits; exact artifact and failure history retained.
- [x] All 5,595 graph-file identities and 16 short original-source four-city/four-profile route samples pass read-only QA.
- [x] Existing workspace pin/269 m regional route and both map roots remain available; owned trial containers retired.
- [ ] Compatible national serving integration, complete reviewed India legality/coverage/profile corpus and original/full/production acceptance remain open.


- [x] 29 October: connect the existing sealed India graph to local8810via30.1million-original-way source guard, exact input/QA/serving pins and a read-only768MiBnativeprovider. Preserve Bengaluru recovery and truthfully separate regional search/postal.
- [x] 29 October: verify16exactoriginalsource4city4profileAPIcases,8root/subpathChromium/Firefoxjourneys andactualnativeoutage/same-pinrecovery, preserving all first failures. Integration evidence: `evidence/P09/country-workspace/20261029T034527.204772Z`.
- [ ] Reviewed whole-country road-law/long-distance/island/completeness/admin/timezone and full original/production acceptance remain open; local integration does not promote them.

- [x] 29 October: address the user-observed interstate gap with country-only32kvertex/2MiB/18secondlimits, continuoussource-verifiedtracechunks, mode-specificconditionalrules andmeasured1536MiBmemory policy. Verify2,172kmDelhi–Bengaluru with17,303vertices/4,160edges inallfourbrowser/pathvariants; final13CI/native/sourcegatespass, firstfailuresretained.

- [x]29October2026 bounded implementation verification:8current rendered root/subpath cases and13sharedCIgates pass (`evidence/P13/regional-functional/20261029T070724.067619Z/report.json`, `evidence/P03/ci-runs/20261029T071011.437916Z/report.json`). This is engineering proof; complete-country search/whole-unit/original93acceptance remains unchecked.

- [x] 29 October 2026 bounded routing-entry and multi-stop correction: current8rendered cases,13CIgates,16original-source route cases and6negativecontracts pass (`evidence/P09/routing-entry-flow/20261029T082300.252635Z/completion-summary.json`). Full unit/country/production/original procedure acceptance remains open.


- [x]29October: reproduce raw release-code presentation in the existing adapter test; translate known typed failures while preserving pin identity/cancellation, and pass12affected methods.
- [x]29October: automate the exact restricted-origin refusal, unchanged stops, Delhi–Kanyakumari rendered pixels and same-pin HTTP-outage/retry in existing journeys;8unique root/subpath Chromium/Firefox cells verified with explicit selective reuse and no automatic retries.
- [x]29October: derive browser routing scope from hashed runtime configuration; wire30existing browser models into14-gate sharedCI and real-country E2E into the main local campaign. Actual native/source/whole-unit/production gates remain separate.


## Original18 checkpoint — 30 October 2026

- [x] Review original criteria and existing coverage for P09-T027, P09-T029; retain scoped source/testing fixes and evidence in `evidence/acceptance/next18/20261030T040914.109098Z`.
- [ ] Complete each original procedure and current required gates; no original checkbox is promoted by this checkpoint.


## 3 November2026 — bounded reviewed-corpus supporting implementation

- [x] Separate guarded200–400case intake/native engineering path and safe per-case metrics implemented; exact-current7contract/5legacy/four native source-canary proof at `evidence/acceptance/postal-routing/20261103T002038.928207Z/engineering-review.json`.
- [ ] P09-T030 actual admitted source/graph,200independently reviewed cases and every original profile/coverage/workload/resource assertion completed. Generated contract data and four source canaries cannot close this row.


## 3 November2026 — actual source starter cases prepared by agent

- [x] Eight new actual-source route examples, original-source expectations fixed before native run, all4profiles, reverse/interior source geometry checked; `evidence/acceptance/source-reference-math/20261103T005959.348378Z/route-example-review.json`.
- [ ] P09-T030 complete200case independently source-reviewed India corpus over every original stratum/legality/coverage/workload requirement with admitted source and full resource evidence. Eight starter examples do not satisfy this original.


## Six-stratum source-reference campaign — 3 November 2026

Prepared216distinct short route/profile cases across54original roads in metro,
rural, mountain, coast, island and border observation windows. Display data
selected IDs only;333original ways and4633original nodes supplied tags,
geometry and independent WGS84 expectations before engine execution. Every
case passed the existing native calculation/way walk; maximum endpoint error
0.109404mrelative to source coordinates, routep50/p95/p99=1.683/9.934/46.693ms.
Native peak455696384bytes under512MiB, one CPU/networknone; native2.136s,
full read-only run31.157s. Owned fixture removed. Source filtering took56.624s
and peak824016896bytes on the host, distinct from native serving memory.

These are dated-source/default-profile consistency references, not certified
current road law, source admission, complete India coverage or capacity. All
cases are short; original long/dense/unreachable workloads, actual source/
legality/coverage and engine/server queue acceptance remain open. P09-T030
therefore stays unfinished. The source-only mode cannot become strict reviewed
acceptance; unchanged legacy16case/shard cap and strict200–400case admitted
intake stay intact. Nine affected intake guards pass. User examples are not
required; the agent resource `HumanResponsibility/resources/stratified-source-route-references-2026-11-03.json`
now points to the exact reference/native review.

First selection had too few80msegments in dense source data. Preserve its code
and failure. The30mreference selection changes no product requirement; original
records are now retained before selection so future changes can reuse them.
ApplicableCP-001/002/005/006/018/033/037/040. Full preflight, source hashes,
source/native commands/results and failures: `evidence/acceptance/pending-maps/20261103T014753.566120Z`. No long test, graph
build/import, identity/gateway mutation or new source permission occurred.


## 3 November2026 — current independent procedure checkpoint

- [x] Original criteria/dependencies and prior receipts reviewed for P09-T030; complete provided/agent/user-only/unavailable distinctions retained at `evidence/acceptance/independent-nine/20261103T025055.538024Z/reviews/`.
- [ ] Complete the unchanged original acceptance for P09-T030; current prerequisites/deferrals remain in `evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md`. No pass or whole-unit completion inferred.


## 3 November2026 — source-interior continuation

- [x] Extend existing pinned source/native checks to every short-route interior, directed interval and finite child metric;12reviewed/5legacy methods and216native cases pass at `evidence/acceptance/independent-nine/20261103T031832.046807Z/source-interior-review.json`.
- [x] Reuse retained source records/graph and exact-current14shared gates; retain first failures and both native runs; owned services removed.
- [ ] P09-T030original: admitted source/full legality/coverage and long/dense/unreachable/engine-queue/resource acceptance remain. Full long validation is deferred; no acceptance count change.


## Current agent source work — 3 November 2026

- [x] Completed and verified retained-source engineering described in `evidence/acceptance/source-agent-work/20261103T090439.174268Z/CURRENT-RUN.json`; failures and hashes retained.
- [x] Reused prior source provision and exact-current checks; no duplicate download/upload or example request.
- [ ] Original P09-T030 admitted corpus/current legality/queue/resource acceptance remains unfinished.
- [ ] Whole-unit completion; no completion-only lessons created.

Official research is paused; Java identity/gateway belongs to its owner. P13 timing diagnosis stays deferred. No immediate user input is required for the completed engineering work.


## Independent route-save/admission slice — 3 November 2026

- [x] Maps current-principal heavy-operation admission implemented and independently verified; scope and first failures: `evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md`.
- [ ] Complete actual Java-derived/native product acceptance and every remaining original criterion. Component passes above do not change original checkboxes or whole-unit status.
