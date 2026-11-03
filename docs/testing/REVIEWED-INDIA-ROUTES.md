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

# Reviewed India routing corpus

`scripts/national/reviewed_routes.py` provides a separate intake and bounded native
execution path for 200–400 independently reviewed cases. The existing
`verify_routing.py` remains unchanged and keeps its 4–16 public-source-canary
contract. Neither tool installs source admission or a serving certificate.

The current original P09-T030 is still unfinished. An input checker, generated
unit-test corpus or passing native canaries cannot supply independent review,
actual source admission, first-party path coverage, observed server queue depth
or the full original workload acceptance.

## Required reviewed inputs

The owning resource is
`phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/HumanResponsibility/resources/india-route-review-corpus.json`.
Do not put an empty template or generated unit-test cases there as an approval.

The corpus has `schema_version: 1`, scope
`independently_reviewed_india_routes`, `synthetic: false`, exact
`source_sha256`/`graph_manifest_sha256`, `source_manifest` and `review` references,
`budgets`, and `cases`. References contain a workspace-relative `path` and
`sha256`; unsafe paths, missing/changed files and symlinks are refused.

- The source manifest must satisfy the existing P00 four-gate source-admission
  contract and identify India and the exact original source. All original/terms
  and reviewer-artifact hashes join the input closure. Public availability alone
  does not satisfy admission.
- The separate review records status `approved_independent_expectations`, reviewer,
  UTC review time, method `independent_source_reference_review`,
  `expectations_fixed_before_candidate_run: true`, exact source/graph identities,
  `case_set_sha256` and `adopted_budgets`. The commitment hashes the complete case
  array as sorted-key compact UTF-8 JSON. This binds the reviewed expectations;
  a string saying "approved" does not itself establish genuine independence.
- Every case records unique `id`, native `profile` (`auto`, `truck`, `bicycle`,
  `pedestrian`), two `locations` with `lon`/`lat`, `stratum`, `workload`, boolean
  `expected_no_route`, exact collapsed `expected_way_ids`, `min_metres`,
  `max_metres`, and a pinned independent source `reference`. A renamed duplicate
  request does not count as another reviewed case.
- All six strata (`metro`, `rural`, `mountain`, `coast`, `island`, `border`), all
  four profiles and all four workloads (`short`, `long`, `dense`, `unreachable`)
  must exist. No-route cases have empty ways and null distance bounds. These
  labels must be supported by the independent evidence, not merely filled in.
- Budgets record `max_case_ms`, `p95_route_ms`, `max_memory_bytes` and
  `max_run_seconds`, identical to the reviewer's adopted budgets. The bounded
  tool refuses over 10seconds/case, 512MiB native memory or 180seconds/run. A
  workload exceeding those limits needs a separately measured/operator-approved
  procedure; do not enlarge caps or reduce original assertions to force a pass.

Review means establishing expected answers from source/reference evidence before
comparing candidate software results. An agent may prepare source excerpts and
candidate cases; copying the candidate's answers and calling them independent
is not review. The operator/source decisions and the case judgments remain
distinct. Original uploads stay in OG02; no duplicate data upload is required.

## Reusable command

Pass the exact existing graph, policy and corpus paths and SHA-256 values:

```sh
python3 scripts/national/reviewed_routes.py \
  --build GRAPH_DIRECTORY --build-sha256 BUILD_JSON_SHA256 \
  --policy POLICY_JSON --policy-sha256 POLICY_SHA256 \
  --corpus REVIEWED_CORPUS_JSON --corpus-sha256 CORPUS_SHA256 \
  --output UNUSED_EVIDENCE_DIRECTORY --execute
```

Omit `--execute` for intake and graph-integrity checks only. Missing corpus/review
or unadmitted source fails before native execution. `--engineering-only REASON`
instead consumes the unchanged legacy 4–16-case source-canary format and always
retains `original_P09_T030_complete: false`.

Native execution uses the pinned existing Valhalla image and graph, read-only
mounts, network none, one CPU, 512MiB memory, a single worker and bounded cleanup.
It never builds/imports India data, modifies a release or calls public routing.
Only HTTP400 with integer error code442 is classified as disconnected no-route;
unknown/timeout/server/malformed responses remain errors. This follows the
[engine error contract](https://valhalla.github.io/valhalla/api/route/api-reference/)
and the existing Maps route adapter; case/source/legal review remains separate.

Per-case events preserve safe case/run correlation, stage, elapsed time and finite
error classes. Raw native output retains every initial failure. Reports include
route and all-case timing populations, error classes, cgroup memory peak and
serial client queue depth. Engine/server queue depth remains explicitly unknown;
client serialization cannot certify it. Full first-party coverage/legality and
original resource acceptance remain required even after native checks pass.

Run the distinct contract checks with:

```sh
python3 -m unittest discover -s tests/national -p test_reviewed_routes.py -v
```

Tests use explicitly authored disposable data; their 200 rows are not actual
India cases, actual reviewer approval or a P09-T030 acceptance pass.


## Source-reference engineering campaign — 3 November 2026

`--source-reference-index --engineering-only REASON` consumes a frozen index of
source-reference shards, each validated by the unchanged legacy4–16case contract,
with200–400distinct total requests. The index and preparation report must retain
`source_admitted=false` and `original_P09_T030_complete=false`. Every original
source/preparation/artifact hash, fixed source expectation, six-window inventory
and request identity is verified before native execution. The strict independently
reviewed admitted-corpus intake above is unchanged; it rejects this index.

Current216short source references cover54original roads/fourprofiles/sixwindows.
No engine output supplied expected paths or lengths. They do not supply original
long/dense/unreachable workloads, whole-path coverage, source admission, all
legality judgments or national capacity. No user-authored examples are needed.
See the current remaining-work projection and OG14 implementation for actual
commands, timing/memory, source hashes, first failures and scope.


## Directed source-interior checks — 3 November2026

The source-reference engineering intake now pins `source-excerpts.json` along
with its expectations and requires exact source-way/node IDs, fractions and
requested coordinates before native execution. Every decoded native vertex and
connecting straight segment must stay within2metres of that directed source
interval in a local tangent projection; endpoint displacement and backward
progress are bounded by the same fixed2metres. Nonfinite/malformed geometry,
missing/changed original segments and missing/unbounded child observations fail
closed with finite correlated error classes. This tolerance is a QA allowance
for the short straight references, not a declared surveyed/product precision.

Fresh216case native proof at `evidence/acceptance/independent-nine/20261103T031832.046807Z/source-interior-native-final/report.json`
checks the interiors as well as the existing ways/distances/endpoints. The
reviewed admitted-corpus schema and legacy4–16canary contract are unchanged.
Source admission, real legality, first-party admitted coverage, original
long/dense/unreachable workloads, engine queue and final resource acceptance
remain open; no native engineering result completes P09-T030.


## 3 November 2026 — long, dense and unreachable source checks completed

Added 24 passing dated-source consistency checks: eight long (63–67 km), eight
source-dense Delhi cases and eight independently unreachable cases. All four
profiles are represented. Reuse the unchanged 216 short source-interior checks;
these 240 engineering cases are not a promoted admitted/legal corpus.

Long positive references come from independent source connectivity witnesses.
Dense cases require at least ten observed original ways and three degree-three
junctions within 500 m. Every native edge and whole connecting segment is checked
against unchanged original geometry within 2 m, with directed-way progress,
trace continuity and bounded geographic endpoints. An original pedestrian
crossing exposed a missing reviewed class: footway/pedestrian/steps are now allowed
only for the declared pedestrian default, retaining explicit denial/conditional
refusal. General paths and motor access are not inferred. Closed-way forward
wrapping is distinguished from an actual reversal; its initial failure is retained.

The source-complete negative review inspected 261,587,745 original nodes and all
30,101,478 ways, overapproximating connectivity in both directions even for
non-roads. Any component with a way leaving the review window is excluded.
Five closed road components were found in 31.08 s at 79,872,000 bytes peak RSS.
No cut-window or incomplete-graph absence was called unreachable. Both native
endpoints first pass a local original-segment route/way/geometry control, with
1 m search/radius and minimum reachability zero. Only HTTP400/integer engine442
passes as disconnected. Car/truck mainland checks passed; initial bicycle/walking
requests hit engine154 (recorded distance guards: 500 km/250 km), not no-route.
The closest independently disconnected components are 20.47 km apart; four
selective cycling/walking checks pass there. Their original failures remain.

Original source lookups for missing native-observed road IDs add source records
only; native output never supplies expected source geometry/access/connectivity.
Frozen requests are unchanged. Positive long/dense responses were revalidated
without another native run only after exact requests, graph/build/policy, native
observer code and raw-response hashes matched. Native fixtures ran serially,
1 CPU/512 MiB/read-only/network none; all owned fixtures were removed. Host is
Mac16,12, 16 GiB RAM, ten logical CPUs. Long route p50/p95/p99:
9.375/222.740/222.740 ms; dense: 1.209/804.754/804.754 ms. These are observations,
not a performance objective or national capacity pass. Native peaks are about
135 MiB long and 233 MiB dense. Client queue is zero; engine queue is unknown.

Coverage review reused existing helpers/classifiers and extended the corridor
suite for access/direction, independent witnesses, barriers/restrictions, complete
geometry, immutable observation reuse, closed-way wrap, density and conservative
negative references/endpoint controls (eight methods). Six postal-policy and
three actual tiny-PBF source methods pass; the standalone source scanner passes
five Go methods under race checking and vet. No new application/Java/browser
source changed in this source task; unchanged 216 cases and browser/full CI were
not repeated. This is not a fresh full14gate proof. Source scans were capped at
90 s/1 GiB observed RSS and native runs at 180 s. Broad node extraction exceeded
memory; bounded regional selection passed without raising limits. Per-reference
Python incidence timed out; streaming packed PBF references in the standalone
Go source tool completed full-way review. All first failures remain retained.

Exact commands, input/artifact hashes, snapshots, reuse and scope:
`evidence/acceptance/source-agent-work/20261103T090439.174268Z/CURRENT-RUN.json`, `COMMANDS.md`, and `HANDOFF.md`.
CP-001/002/006/008/009/018/023/028/030/033/037/040 apply.
P09-T030 remains unfinished for actual source/graph admission, independent full
current legality/coverage and original engine-queue/resource acceptance. No
source admission, build/import, serving release or identity/gateway change.
P13-T011 remains deferred as MAPS-VAL-001; no controls/retries or limit change.
Whole-unit acceptance and completion-only lessons remain pending.
