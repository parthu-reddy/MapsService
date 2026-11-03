# P07-W01 — Public postal identity and geometry API

**20 October 2026:** W01/W02 are locally verified on tiny self-authored sources.
OG11 remains in progress. Next is P07-W03, versioned cache/fallback, pagination
and response bounds. The W02 continuation is recorded below; the W01 account
retains its historical scope. Login/session work stays deferred.

The owning plan, checklist, validation, milestone, current tracker/checkpoint,
shared API/geospatial contracts, automation rule and P04-W02 import evidence were
read. OG01's actual lessons were read. OG06 is unfinished and has no whole-unit
lessons; no OG11 lessons file is due. The two original source Markdown documents,
uploads, inactive candidates, previews, active release (null), full scenario
statuses and supplemental plan remain unchanged. There is no new human request;
the existing OG02 source follow-up stays parked. Actual India/source/rights and
future production admission remain open.

The Go spatial process now composes an optional read-only postal store pinned to
an explicit release. Migration 0009 adds separate postal release/source/code,
office, full MultiPolygon, coverage and graph read tables. Only the operator can
populate them; maps_spatial receives SELECT, while ingest/routing/tile roles
cannot publish or read these sources. W01 adds no promotion or active pointer.
The native setup uses the real P01 intake and P04 parser/stager, then a test-only
operator copies the owned synthetic candidate into the read model.

Country-qualified lookup, explicit canonical geometry, neighbours and at-point
reads expose source hashes, separate directory/boundary/coverage IDs and nullable
effective/acquired dates. Unknown code, missing geometry, incomplete coverage,
missing graph, release mismatch and database failure differ. Complete-empty
requires explicit completeness and a compatible completed graph. A fixture
isolated code exercises that state; its graph is manually populated and is not
W02 graph-generation proof. Holes, islands, tiny coordinate precision and all
shared-boundary candidates survive the canonical read. Any incomplete code
conservatively prevents a complete point answer, including an empty one.

Each read uses one read-only repeatable-read transaction. There are deadlines,
statement/lock timeouts, a bounded pool, inclusive 128-result and 1 MiB encoded
output budgets, safe typed errors and no-store responses. Oversized results fail
atomically with TOO_COMPLEX. W03 still owns pagination, conditional HTTP/cache,
fallback and release-switch protocols. Private DSN file and verified-TLS
configuration are checked; synthetic access needs an explicit local engineering
setting. The default process and edge capabilities still advertise no active
postal data. The production proxy example routes the new country paths. Fixed
telemetry operation/error labels retain privacy and bounded cardinality.

See [the API and state table](../../../docs/development/POSTAL-API.md),
[canonical acceptance](../../../evidence/P07/P07-W01/manifest.json) and
[acceptance receipt](../../../evidence/P07/acceptance/20261020T093706.965639Z/receipt.json).

Actual validation in this continuation:

| Layer | Actual result and retained evidence |
|---|---|
| Unit/contract | Four postal Go race-test methods; 16 malformed/default-availability variants, inclusive encoded-output budget and private-file/TLS guards. Current CI passes **62 top-level Go methods**, seven Python methods, generated TypeScript/build, vet/integration compilation and **54 existing scaffold HTTP observations**. [CI](../../../evidence/P03/ci-runs/20261020T093357.113517Z/report.json) |
| Postal native/API | **9/9** inventories and **36 actual HTTPS responses** covering all five OpenAPI response families; literal independent point/code fixtures, multiple offices, null dates, parts/holes/precision, unknown/partial/empty states, missing/mismatched sources/graph, read-role write denial, cancellation, 127/128/129 offices and a controlled snapshot interleaving. [Current run](../../../evidence/P07/api-runs/20261020T093207.354843Z/report.json) |
| Affected native regressions | **6 database**, **10 P04 postal import**, **5 telemetry/privacy**, **8 lifecycle** and **5 packaging/hygiene** inventories pass. The selective resume reuses only the exact-current passing database/import reports from earlier in this turn. [Current collector](../../../evidence/P07/regressions/20261020T093207.283952Z/report.json) |
| Browser reuse | No new rendered journey. Four current root/subpath map/foundation builds match every file from their earlier browser inventories. Existing product UI tests retain their original scope. [Rebuild comparison](../../../evidence/P07/browser-reuse/20261020T093256.990504Z/report.json) |
| Proxy example | Pinned Caddy syntax validation passes for the additional public country path matcher. No ingress or deployment test is claimed. [Syntax run](../../../evidence/P07/gateway/20261020T093637.935166Z/report.json) |

Reusable commands:

```sh
make postal-api-test
python3 scripts/postal/regressions.py
python3 scripts/postal/browser_reuse.py
python3 scripts/postal/gateway.py
```

The regression runner can resume a retained run with `--resume <report.json>`;
only individually passing reports with exact current inputs/artifacts are reused.
`--rerun postal` forces the selected inventory. It preserves first failures and
never performs hidden retries. Raw HTTP observations, source/manifest/fixture,
application/build/tool/image hashes, stdout/stderr and owner-checked cleanup are
retained with each run. Native Go workers are capped arm64 Linux; PostGIS is
amd64-emulated. These are bounded local engineering results, not national
capacity, admitted India data, real database TLS deployment or production proof.

Observed failed and superseded runs remain separate:

- The first copied runner referenced a nonexistent command path; it was fixed
  before native acceptance. Early passes preceded the current schema, snapshot,
  completeness, TLS and telemetry checks and are not the accepted inventory.
- Migration tests initially retained the old cleanup version after moving the
  injected future migration to 10. The fault fixture deleted version 9 instead,
  causing recovery and subsequent lock checks to fail in its disposable DB.
  The cleanup now targets 10; the fresh six-case native run passes.
- A concurrently finishing owned DB made the first postal-import preservation
  check fail. [Exact Docker events](../../../evidence/P07/regression-reconciliation/20261020T092935.328620Z/report.json)
  identify its ownership and destruction. That original run remains failed;
  the new sequential import run passes without waiving an unknown loss.
- The expanded telemetry test initially mounted only the old postal prefix;
  its new country requests reached a 404. The fixture now mounts the new public
  route, and all privacy/cardinality and actual-process inventories pass.
- The pinned Caddy binary carries NET_BIND_SERVICE file capability, so a check
  dropping every capability failed to execute it. Validation passes with only
  that binary-required capability, no network and a read-only container.

The acceptance recorder hash-verified historical artifacts, archived the previous
65 affected canonical proofs and reconciled only the reviewed shared inputs
against the current native/CI/build evidence. Old source/engine/identity/browser
results keep their original limits. All original full scenarios stay unchanged;
in particular T004's sidebar and the explorer's W04 browser journeys remain
open. No new source admission, graph-generation, physical-device, publication,
full OG11 acceptance or production readiness is claimed.

[Final proof/plan/source/contracts/repository checks](../../../evidence/P07/final-checks/20261020T094038.490740Z/report.json) record the actual final outcome. Passed application inventories were not repeated.

# P07-W02 — Exact postal graph and separate quality findings

**20 October 2026:** W02 has local synthetic engineering acceptance.
The graph does not certify source completeness or establish source rights,
actual India coverage/quality, a published release or production readiness.
W03/W04/W05 and the complete original scenario inventory remain open. There is
no new human request; the existing OG02 source follow-up remains parked.

The owning plan/checklist/validation, milestone, shared geographic/API rules,
tracker/checkpoint, P07-W01 and P02-W06 evidence and OG01 lessons were read.
OG03/OG06 are unfinished and have no whole-unit lessons to read. The baseline
preserves previous sources, state and code under
`evidence/P07/graph-baseline/20261020T094602.100749Z/`; Go copies use `.go.snapshot`.
The two original source Markdown documents, uploads, active release (null),
previews, scenario statuses and separate supplemental plan remain unchanged.
The other chat's test-runtime tooling and evidence remain separately owned.

The Go package `internal/postalgraph` and `cmd/maps-postal-graph` now build an
explicit inactive synthetic read snapshot. Migration 0010 adds coordinate-range
constraints, an indexed geography candidate path, a restricted SQL classifier
and operator-only build reports. No existing migration is rewritten. Runtime
spatial/ingestion/routing/tile roles cannot call the classifier, read quality
reports or escalate to build. The operator CLI reads a private DSN file with
verified TLS by default and prints safe result/error codes. It refuses every
admitted-labelled snapshot until the separate source-admission path exists.

One unordered entity pair is classified on whole unsimplified canonical
geometry. Identical/containment/interior overlap takes priority over common
boundaries. A positive full-precision geodesic line is `EDGE_NEIGHBOUR`; a point
is `POINT_CONTACT` with zero length. Holes/multipart lines are combined once,
without snapping, clipping, repair, display rounding or a hidden length floor.
Gap findings use separate inclusive reported `distance_m <= 3` diagnostics.
The 3.001-metre broad-phase candidate margin never changes that final threshold.
Defects commit an operator-only `quality_rejected` report and no public graph.
The read API therefore keeps unavailable graph distinct from complete-empty.

Builds lock canonical inputs and serialise graph writes, then commit the report
and public graph atomically. Canonical EWKB/source/code/release/algorithm/engine
identity and sorted full-precision results determine the hashes and a custom
v8 adjacency UUID. Retries verify actual persisted graph rows as well as the
report. Changed canonical input, corrupted graph rows or an existing hand-seeded
graph cannot be replaced. Concurrent workers return one deterministic result.
There are explicit 128-code/boundary, 20,000-vertex and 2,048-candidate bounds,
20-second context, 15-second statement and 3-second lock limits. These table
locks and caps are engineering bounds, not measured national build capacity.
See [operator/algorithm contract](../../../docs/development/POSTAL-GRAPH.md).

## Actual commands and results

`python3 scripts/postalgraph/probe.py` passed
[eight native inventories](../../../evidence/P07/graph-runs/20261020T095413.813282Z/report.json).
The run records input/fixture/binary/artifact SHA-256 values, pinned engine and
worker images, caps, raw stdout/stderr and label-checked cleanup. It exercises
the real CLI, real PostGIS and real postal read store, with 28 topology fixtures /
56 directed classifications. Frozen independent GeographicLib common-border
vertices and gaps at 2.999/3/3.001 m at 10°/30° verify lengths/distances within
2e-6 m. Both directions, corner exclusion, canonical hashes, invalid admission,
immutable retries, actual code/vertex limits, candidate overflow, injected write
rollback, cancellation at an advisory-lock barrier, concurrent builders and
real runtime-login denial pass. These are native integration checks; no new
rendered user journey is claimed.

`python3 scripts/postal/regressions.py` passed
[the fresh sequential inventory](../../../evidence/P07/regressions/20261020T095513.250034Z/report.json):
nine postal API inventories / 36 HTTPS schema observations, six database cases
over ten forward migrations, ten postal import inventories, five telemetry,
eight lifecycle and five packaging/hygiene inventories. Full local CI passes
seven Python tests, 64 ordinary Go race-test methods, all integration test
compilation, vet/module verification, typed browser build/generated-schema
stability and 54 scaffold HTTP observations. Existing UI/domain behavior is
unchanged; historical rendered/source/engine evidence keeps its original limits.
The quick feedback inventory from the other chat is not counted as graph or
full browser acceptance.

`python3 scripts/postalgraph/record.py --graph evidence/P07/graph-runs/20261020T095413.813282Z/report.json --regressions evidence/P07/regressions/20261020T095513.250034Z/report.json --baseline evidence/P07/graph-baseline/20261020T094602.100749Z`
hash-verified current reports and historical artifacts, archived affected
canonical proofs and refreshed only reviewed existing database test changes
against the current native/CI evidence. [Canonical W02 proof](../../../evidence/P07/P07-W02/manifest.json)+and [acceptance receipt](../../../evidence/P07/graph-acceptance/20261020T101235.958212Z/receipt.json)
record the exact validation and reuse boundary. Database test oracles advance
from nine migrations / future version ten to ten / eleven. No original full
scenario status was advanced and no OG11 lessons file is due.

## Retained failures and fixes

- [First graph run](../../../evidence/P07/graph-runs/20261020T095047.775398Z/report.json):
  all 28 topology fixtures passed, then an already-cancelled call closed the
  shared operator connection. The builder now checks an already-cancelled
  context before starting a transaction; a dedicated connection tests actual
  cancellation while waiting on an advisory lock. Helpers now use each active
  subtest's `testing.T`, preserving the correct failure location.
- [High-vertex failure](../../../evidence/P07/graph-runs/20261020T095145.949206Z/report.json):
  the 20,000-vertex boundary reached the real 15-second statement timeout. A
  sequential OR plan evaluated costly geodesic distances for far polygons.
  Separate indexed bbox/geography candidate queries, with sequential scans
  disabled only during candidate enumeration, pass the same actual vertex
  boundaries without increasing the timeout. The subsequent earlier pass at
  `20261020T095319.291076Z` is superseded by the final run adding coordinate
  range/CRS and actual runtime-login checks.
- The first acceptance-recording invocation rejected a relative baseline path
  before writing progress/proof. The recorder now resolves its input path;
  [retained recording attempts](../../../evidence/P07/graph-record-attempts/)
  distinguish that failure from the passing invocation.

[Final proof/plan/source/contracts/repository checks](../../../evidence/P07/graph-final-checks/20261020T101502.248354Z/report.json) record the actual final outcome. Passed application inventories were not repeated.


# P07-W03 — Postal cache, bounded pages and inline geometry (20 October 2026)

P07-W03 is locally verified in synthetic native/API scope. The exact prerequisite
P07-W02 and P02/P04 proofs, this owner plan/checklist/validation, shared API/cache
contracts and actual OG01 lessons were inspected. OG03/OG06 remain unfinished
and have no whole-unit lessons. [Canonical W03 proof](../../../evidence/P07/P07-W03/manifest.json)
and [acceptance receipt](../../../evidence/P07/cache-acceptance/20261020T103753.158787Z/receipt.json)
record current inputs and artifacts. Original sources, inactive data, active
releases/previews, original scenario statuses and separate supplemental scope
are preserved. No new human action is required; source follow-up stays parked.
Next is P07-W04, the public rendered postal explorer.

The Go postal reader now supports edge/corner summaries and explicit canonical
inline FeatureCollections with total/returned counts and a signed stable cursor.
Default page size is 32, maximum page/total candidates 128. Every page pins the
postal/boundary/adjacency release, three source records, graph algorithm, target,
corner/format flags and limit. Tampering/expiry is 400; incompatible context is
409 RELEASE_MISMATCH. Inline features match the page's identities/relations/lengths
and preserve all canonical parts, holes and binary64 precision. There is no
simplification, silent truncation or links-only substitution. Too-complex requests
return 422 and a smaller-page/individual-detail remedy. Inclusive limits are
20,000 page vertices, 100 KiB summary and 1 MiB encoded inline/detail output.

An optional pinned Valkey-compatible adapter uses bounded AUTH/GET/SET EX over
verified TLS in configured deployments. Only signed public complete pages and
known complete-empty results enter its 60-second namespace. Corruption, cache
loss/eviction, auth/network failure or expiry falls back to PostgreSQL. Even warm
hits first verify source/release/graph compatibility in the same read-only
repeatable-read transaction. A failed DB is 503, never a cached empty success.
Cache operations have 150 ms limits; the existing three-second read context,
two-second SQL and 500 ms lock limits remain. HTTP remains no-store; canonical
GET geometry supports weak/list If-None-Match with an empty 304. The server
creates no production active pointer; immutable Store values support pinned
serving configurations and test-only concurrent selection. Shared signing keys
are necessary for replica/restart cursor continuity; default keys are ephemeral.
See [API/configuration contract](../../../docs/development/POSTAL-API.md).

Actual verification:

- `make postal-cache-test`: [seven native inventories / 76 HTTPS schema observations](../../../evidence/P07/cache-runs/20261020T103422.933251Z/report.json), including actual Valkey hits, unsigned poison fallback, owned cache/database stop/up controls, exact inline pages, corner exclusion, tampering/expiry/mismatch, canonical ETag/precision, 127/128/129 candidates, 19,999/20,000/20,001 vertices, smaller-page recovery and 20 concurrent A/B serving selections. The runner records source/fixture/binary/image/artifact hashes, caps and ownership-checked cleanup. Native Valkey plaintext is confined to the owned internal network; Go tests additionally exercise verified local TLS RESP and invalid/truncated/oversized frames.
- `python3 scripts/postalcache/regressions.py --resume evidence/P07/regressions/20261020T095513.250034Z/report.json`: [passing affected inventory](../../../evidence/P07/cache-regressions/20261020T103502.870477Z/report.json). Eight fresh graph inventories (28 topology fixtures), nine fresh W01 inventories / 36 HTTP observations, native telemetry/lifecycle/packaging and full local CI pass. Six database and ten import inventories are reused only after exact current input/artifact verification. CI has 67 ordinary Go race-test methods, seven Python foundation tests, 54 scaffold HTTP observations, integration compilation, vet, module verification and typed/generated browser builds.
- `python3 scripts/postal/browser_reuse.py`: [four exact root/subpath browser-build comparisons](../../../evidence/P07/browser-reuse/20261020T103503.976561Z/report.json) pass. Only erased API types change in the browser source. Prior rendered results keep their original limits; no new UI or fresh rendered postal E2E is claimed.
- `python3 scripts/postalcache/record.py` verifies those reports, archives affected old canonical proof contexts and updates current evidence/trackers. The receipt retains its exact arguments. Old runtime/source/identity/browser evidence is reused only within the reviewed unchanged behavior scope.

The [first failed run](../../../evidence/P07/cache-runs/20261020T103208.601155Z/report.json)
found two harness errors: the summary oracle rejected office point coordinates,
and a restored admin connection closed before the next subtest. The oracle now
checks for bulk neighbour geometry, and the restored connection lives through
the parent suite. The [second failed run](../../../evidence/P07/cache-runs/20261020T103324.248435Z/report.json)
passed all native assertions but repeated setup from an accidentally duplicated
hook in deferred evidence output. The hook is now singular; the complete fresh
passing run is distinct. These events remain evidence, not a whole-unit lessons
file. OG11/full original scenarios, W04 explorer, W05 actual-source sample,
production certificate/deployment and national capacity gates remain open.

[Final proof/plan/source/contracts/repository checks](../../../evidence/P07/cache-final-checks/20261020T103927.563601Z/report.json) record the actual final outcome. Passed application inventories were not repeated.

[Final proof/plan/source/contracts/repository checks](../../../evidence/P07/cache-final-checks/20261020T104046.533396Z/report.json) record the actual final outcome. Passed application inventories were not repeated.

## P07-W04 — Verified public postal maps implementation

The product workspace now searches six-digit country-qualified PINs, selects
canonical polygons from map clicks and offers equivalent keyboard/list actions.
Selected geometry is blue, exact edges teal and optional corner contacts orange
with dashed outlines. The sidebar shows API lengths, source dates/release and
loaded/total counts. It requests 16 explicit inline GeoJSON neighbours per page,
pinned to the lookup release, and rejects changed graph/release identities,
duplicate/inconsistent pages and unavailable geometry without substituting MVT.
Positive lengths below 0.01 m remain visible as `<0.01 m`.

New searches/corner toggles cancel prior requests and advance a generation guard.
Late responses cannot restore old selections. Style/load/idle installation and
map retry restore canonical source data. Coordinate picking takes priority over
postal polygon selection; postal point picking offers ambiguous candidates and
preserves incomplete coverage instead of declaring an empty result. Public
postal requests omit account cookies, verified with an HTTP-only canary.

The runner uses the actual Go postal handler/store and a disposable capped
PostGIS fixture. The existing P04 fixture setup is extended by an authored read
model with 17 edge neighbours and one corner; this is not another graph-builder
or source-admission claim. The actual graph builder remains separately verified
by W02. Native production handlers/stores and private/authentication behavior
are unchanged. No active release or existing preview is reset.

[Canonical proof](../../../evidence/P07/P07-W04/manifest.json) contains actual
commands and SHA-256 identifiers. Final fresh root/subpath explorer matrices
pass 80/80 cells, map regressions 120/120 and foundation 70/70. CI passes 67
ordinary Go methods; seven model checks pass. Current postal/cache/graph and
other native proof is retained in its measured scope, with explicit reuse of
unchanged lifecycle functionality after the picker-only UI edit. Reviewed
current desktop/Android/iOS screenshot pixels exactly equal the manual visual
review after that interaction correction. Emulation does not prove physical
touch, and original full scenario statuses are preserved.

Observed failures and corrections are retained in the proof: internal-network
fixture publication prevented readiness; sandboxed Chromium failed before any
test; the first point oracle assumed complete-empty despite incomplete fixture
coverage; WebKit could miss initial layer installation; a solid corner outline
under dashed paint weakened the dash pattern; coordinate picking could also
select a postal polygon. The final implementation fixes these UI issues and
regressions cover them. Type/visual-harness setup failures and concurrent
resource/changed-input collection failures are separate from passing product
cases. Final browser acceptance is serial; previous runs remain immutable.

W05 actual India review still waits on P04-W06/G-POSTAL-SOURCE. The existing
[OG02 source responsibility](../../01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/human-responsibility.md)
remains parked by the user; no new human action is requested. Full source,
rights, coverage, physical-device, original-scenario and production acceptance
remain open. OG11 is unfinished and has no whole-unit lessons file. The next
safe maps work is P07-W06 / OG12 bounded spatial relation domain engineering,
with private/authentication restrictions preserved.

[Final proof/plan/source/contracts/repository checks](../../../evidence/P07/explorer-final-checks/20261020T112835.193340Z/report.json) record the actual final outcome. Passed application inventories were not repeated.

The first final dependency check correctly rejected a full `locally_verified` W04 status while P06-W04 full acceptance is deferred. [Classification correction](../../../evidence/P07/explorer-classification/20261020T113058.276436Z/context.json) records W04 as `in_progress` with `maps_implementation.status=verified`, preserving the full dependency graph and gates. Application code and the 270 passing browser cells are unchanged.

[Final proof/plan/source/contracts/repository checks](../../../evidence/P07/explorer-final-checks/20261020T113658.909314Z/report.json) record the actual final outcome. Passed application inventories were not repeated.


## Normal public release composition — 26 October 2026

The existing explorer/source-detail client now participates in the normally configured immutable release workspace. OG07 owns the single integration runner and records coverage/reuse, native model guards and four root/subpath Chromium/Firefox journeys, including PIN handoff, edge/corner display, style/retry restoration and revocation. See OG07 implementation.md and execution public_postal_composition. Original full scenario statuses, source/India/private/device/production and whole-unit acceptance remain unchanged.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J13–J24/J61: honest postal states, exact coordinate/page/cursor/aggregate limits, multipart bounds, complete-empty/corner results and continuation drift. Corrected Node module resolution and ordered unrounded vertex fixtures retain all original postal assertions.

Read owning plan/checklist/validation, exact tracker prerequisites and actual OG01
lessons; CP-001/002/005/006/007/009/018/023/026/027 apply. Coverage/preflight,
full submitted diffs, base hashes and primary corrections are retained at
`evidence/planning/small-agent-64-integration/20261026T025439.802214Z`. Most additions extend existing tests; only the distinct release
constructor contract adds a method. No unique prior assertion is weakened.

Current combined Node run passes 43 methods in 0.433 s; eight existing
Chromium/Firefox synthetic-workspace journeys pass across root/subpath
(26.283/21.317 s); current shared CI, eight lifecycle and five packaging cases
pass (84.535 s wrapper). First postal Node resolution failure is preserved at
`checks/models-first`; corrected current run is `checks/models-final`. These
are bounded model/rendered/shared results. Earlier native/browser commands and
source snapshots retain their historical scope; no new actual-source/native
engine/India/device/operator/production/original scenario result is claimed.

All 64 preparation jobs are reviewed: 60 patch jobs integrated with corrections,
J49/J64 implementation findings resolved, J63 correspondence verified and J62
already covered. Final canonical closure/metadata outcome is in the same run
folder and execution `small_agent_64_integration`. Unit/full-original acceptance
remains open; no whole-unit lessons file is due.

## Functional regional application continuation — 26 October 2026

Participating feature work is verified only within the nine-item local Bengaluru
batch. The normal Go server/ordinary workspace uses real regional source data,
exact pins and honest missing/unavailable states. Full original/source/India/device/
identity/operator/production and whole-unit gates remain open.

See OG07 implementation.md, `docs/development/REGIONAL-FUNCTIONAL-BATCH.md` and
`evidence/P13/regional-functional/20261026T081129.396771Z/report.json` for exact
commands, existing coverage/reuse, 12 native source canaries, four rendered
Chromium/Firefox root/subpath cells, restart/outage proof and retained failures.
Applied CP-001/002/006/009/012/013/018/023/026/027/028/030/031/033.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 41 to 38. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: P07-W05 actual India pair/coverage review needs admitted source releases; complete W04 acceptance still needs its original P06-W04 dependency, source/device and all scenario variants. Public same-pin postal exploration is verified within selected data coverage.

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

29 of the 31 original postal procedures accepted on declared synthetic/API/browser fixtures; P07-T019 and P07-T030 remain open. See the canonical per-scenario manifests linked from validation and `evidence/acceptance/session/20261027T033159.374242Z/`.

Coverage preflight reused existing methods/helpers and source/proof closures; source HTTP replacement/recovery, CRS non-mutation, safe redirects, postal zero-length corner labels, rejected-graph reads, exact invalid-input hashes, whitespace PINs and cold DB-outage recovery extended their owning cases. CP-001/002/006/007/009/018/023/033 apply. Source tests passed 18/18 after retained first failures; current postal native/API/cache and browser inventories passed. The local browser runner now works without a preview tunnel. No whole-unit completion or lessons file is claimed.

## Controlled retained postal pin continuation — 27 October 2026

Mandatory preflight: `evidence/acceptance/session/20261027T093122.960964Z/wave-10-postal-preflight.json`. Extend existing W03ConcurrentServingSwitchPinsCompletePair with barrier-controlled actualHTTPS A response during B activation and explicit retainedA pages/geometry, preserving20concurrent whole-pair and crossreleasecursor assertions. Existing independent canonical polygon/point/directory/corner/page oracles remain. FullGo compileclosure/inert snapshots and GOMAXPROCS2/-p2 added to existingrunner; heavyfixtures serialized. Expected150seconds. CP002/005/006/013/018/023/036 apply. No activepublication/source/India/Java/productionadmission.

Controlledretainedpinpassed `evidence/P07/cache-runs/20261027T144128.194947Z/report.json`: all16nativegroups,88actualHTTPschemaobservations,actualcache/dbdown/up,20concurrentA/Bpairs,barrierA→B plusretainedAcanonicalgeometry/pages. Firstfailure `20261027T143950.495029Z` retained: newdispatcher lackedsharedserver.HandlerrequestIDs; strictschemaassertioncaughtemptyrequest_id althoughnativechecks passed. Fixedmiddlewarewrapper; allrequestID/schema/privacyassertionsretained. P07-T019receiptpassed; fixturecompositionnotactualpublication/sourceadmission.


### Final16 shared-wave preflight — 27 October2026
Read current common pitfalls/owning plans and existing native tests; see `evidence/acceptance/session/20261027T093122.960964Z/wave-20-final16-preflight.json` for assertion mapping, commands, runtime and scope. Extend the existing groups and reuse full immutable input closures. CP-001/002/005/006/007/013/017/018/019/022/023/024/025/026/033/036 apply as relevant. Java/source/operator and full original/whole-unit/production gates remain separate.


### Remaining-item wave result — 28 October2026
Postal cache191739 passes the prior inventory plus20 open arrivals at10ms over three codes after actual Valkey hot-key eviction. An actual SQL relationship lock and pool capacity2 yield explicit503 and200 distributions, no dropped arrivals, correlated responses and zero final acquired connections. Successful and recovered answers match independently recorded warm hashes; this proves bounded local repopulation, not distributed single-flight or production rated capacity.


### 28October2026 — exact intermediate wrapper recovery
CP-006 recurrence: final historical audit194725 refused the older postal wrapper source98463133. Recover its exact bytes from current commitfb4b2288, retaining full SHA-256 comparison and immutable version snapshot. Preflight other changed logical sources before retry. First failed audit and exact recovery records remain under `evidence/acceptance/session/20261027T093122.960964Z`; native/runtime results and acceptance scopes are unchanged.


## 29 October 2026 — selected national office lookup with regional canonical geometry

Cross-owner continuation with OG06/OG15: `evidence/acceptance/maps93/20261029T102726.387626Z/preflight.json` and `completion-summary.json`. The P07-W01 states and exact P04-W02/P04-W06 source gates remain; OG01 completed lessons and shared CP-001/002/006/007/018/023/033/041 apply. Existing postal state/geometry/native suites and the selected CSV adapter were reviewed/reused; no topology, canonical polygon parse, cache or new neighbour algorithm is added. The local regional adapter optionally reads the selected full office directory under its exact SHA, retaining165,627source rows/19,586PINs, unknown status and230unavailable invalid coordinate pairs. Country directory membership stays distinct from the existing regional polygon sample. Actual source-row oracle/HTTP verifies110001known without geometry,560001with exact prior canonical geometry, unknown000000, source/release checks and422missing/incomplete relations; current source/PIN rendered root/subpath Chromium/Firefox tests pass. Original P07-T030 actual national polygon/quality/admission and whole-unit acceptance remain open. No completion-only lessons file is created.

Process correction: the participating postal-owner plan/checklist/validation review was completed during closeout rather than before the local adapter edit. Exact existing source-role/state contracts were reused and source/topology gates were preserved. Include participating owner documents in the initial preflight read, not just its owner ID, before the next cross-owner change.


## 29 October 2026 — selected original boundary range index preflight

Read this owner plan/checklist/validation, selected-source registry/reuse rules and completed OG01 lessons before edits. Coverage mapping: `evidence/P07/postal-geometry/20261029T111556.295407Z/preflight.json`; CP-001/002/006/007/018/023/033/041 apply. Reuse full19,312PIN source inventory and exact geometry hashes; new bounded streaming offset metadata is needed only because the retained index has no random-read offsets. Tiny independent point/ring/duplicate/CRS/cancellation/source-change checks precede any actual source inventory. No held source, alternate parse, topology repair, country index preparation, admission or serving change is yet authorized by the compact place decision.


## Selected original geometry locally active — 29 October 2026

Exact source/decision/results: `evidence/P07/postal-geometry/20261029T111556.295407Z/completion-summary.json`. The approved5,594,865-byte range index matches all19,312prior geometry hashes and all3,340,177coordinates; runtime direct reads pass9independent geographic source PINs. Source-original bytes are not copied, repaired, simplified or admitted. Current8rendered Chromium/Firefox root/subpath postal/common-pin journeys pass exact110001geometry hash, visible boundary pixels/style reconstruction, office/source roles and ordinary regional search/route/recovery. Native source/CLI/range/release/read-failure tests and14sharedCIpass, with focused standalone cancellation/native-test updates recorded separately. The active binary and every referenced web asset match the verified isolated candidate exactly; liveHTTP20cityqueries plus110001/560001original geometry/office oracles and stable pin pass. Point lookup is still regional; adjacency is incomplete; >20,000vertices/1MiB refusal stays. No full original scenario is promoted by this component; current351/507scoped counts/92Maps remain after separate P06-T019 closure.


Documentation-only final guard correction: the75-check plan rejected an unrelated security-scenario ID in this owner’s progress note. Replace only that cross-owner ID with the descriptive malformed-filter procedure label; original owned procedures/counts/results remain unchanged. Exact first failure/source snapshots and selective metadata retry: `evidence/acceptance/maps93/inspector-gap-20261029T120527.231480Z/final-checks`. CP-007 prevention is updated; no product/browser/native rerun is needed for this wording correction.


## Resumed source review / actual bounded DEM — 2 November2026

Targets owned here: P07-T030. User explicitly resumed source reviews;
identity/gateway work and long validation remain deferred. Current source-role
selection, original data and first failures are retained.

Still unfinished: P07-T030 — Exact official/admitted postal source lineage/version and independently reviewed metro/rural/mountain/coast/island pair oracles remain absent. Supplied geometry and distributor-byte matching are retained; no duplicate upload needed..

Actual source/quality review, exact commands/tool/input/artifact hashes and
complete criterion reviews: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z`. CP-001/002/005/006/007/009/012/018/023/033/040/042/043 apply. Existing fixture/oracles were
extended, not weakened; no alternate postal parse, duplicate upload, national
build or source-manifest production promotion occurred. Shared14CIgates are an
exact-current composite:73passingracepackages before the retained120stimeout,
only unfinishedreleasepool rerun, then four remaininggates.74testpackages and
20no-default-testpackages accounted. All first failures remain distinct.

Full work-package/unit/dependency/source/operator/identity/production gates stay
open. Do not create completion-only lessons before full unit acceptance.


## 3 November2026 — official postal lineage follow-up, no duplicate parsing

Fresh official PIB announcement and AIKosh metadata confirm the dataset's stated
Department of Posts origin and OGLIndia label, but do not bind the selected exact
polygon bytes/version. AIKosh's public metadata gives an external OGD resource;
fileDownloadableUrl/filePath are null. The CDN image is not data. Current OGD HTML
is a generic testing shell. Receipts: `evidence/acceptance/source-rights/20261102T233645.795471Z/primary/`; exact remaining original
preconditions: `evidence/acceptance/source-rights/20261102T233645.795471Z/missing-original-evidence.json`. Existing selected original,
normalization and inventory are reused; no held input reparse or duplicate upload.
The independently reviewed five-stratum pair resource remains absent. P07-T030
stays unfinished; no acceptance delta, official lineage or accuracy claim.
CP-002/006/018/023/037 apply; no new tests or native services were needed.


## 3 November2026 — official download boundary investigated

Public official AIKosh application documents were retained by exact URL/hash. The
public dataset Download handler redirects to account/login; no authenticated
file/version record was acquired. The metadata still has no bound file hash or
download path. A current official state-catalogue fetch timed out. CUA browser
access is disabled in Work settings; no UI/account/access-control bypass or
agreement acceptance was attempted. Evidence: `evidence/acceptance/postal-routing/20261103T002038.928207Z/source-findings.json` and
public-document receipts. Existing selected postal source/index and prior full
inventories were reused; no held dataset, duplicate download or polygon reparse.
P07-T030 still needs exact official-version/terms linkage and independent five-
stratum pair expectations. Public publisher metadata does not bind exact bytes.
No original acceptance change; CP-002/006/018/023/037 apply.


## 3 November2026 — agent calculated and reviewed actual regional postal pairs

User explicitly requested mathematical calculation from existing data. Used the
selected source and existing5.59MBbyte-range index, reading10features/55,883bytes;
no full-source polygon reparse, held input or source repair. Source CRS84 header,
original90,323,809byte identity, exact feature hashes and before/after identity
are verified. Five regional pairs (Delhi110001/110003, rural-area Rajasthan303008/
303009, Manali175131/175143, Kochi682001/682002, Andaman744101/744102) all have
EDGE_NEIGHBOUR in the supplied data; Delhi110001/Andaman744101 is DISJOINT.
Shared borders are2442.754,19834.305,12328.668,4573.954 and1169.993metres.

GEOS3.13.1/Shapely2.1.2 DE9IM classification is cross-checked with exact original-
decimal segment intersections and independent GeographicLib2.1 WGS84 lengths;
all6pairs agree exactly and both directions match. Shared GEOS ancestry with
PostGIS is explicit; the rational-grid boundary check does not call GEOS.
Seven tiny fixtures cover edges, corners, disjoint, containment/identity/overlap,
holes, split collinear segments, multipart and invalid/no-repair geometry.
First fixture exposed an unnecessary12decimal-place reference limit;18places
now supports normal IEEE-coordinate serialization without rounding original
coordinates. First failure/source snapshots and corrected checks are retained.

The actual source-relative pair reference is now **provided by the agent** at
`HumanResponsibility/resources/india-postal-pair-review.json`; no user pair list
is requested. Source-relative geometry truth is separate from surveyed accuracy,
upstream authority/terms and admitted postal/adjacency release comparison, so
P07-T030 remains unfinished. Reference proof: `evidence/acceptance/source-reference-math/20261103T005959.348378Z/postal-first/report.json`;
readable results: `evidence/acceptance/source-reference-math/20261103T005959.348378Z/RESULTS.md`. Applicable CP-002/006/018/023/031/037;
no production/source/whole-unit acceptance or completion-only lessons.


## Actual source references compared with product SQL — 3 November 2026

Six existing mathematical source pairs now match the actual unchanged
`spatial.postal_relation_v1` in both directions:12observations, maximum shared
length difference7.87e-9metres. The comparison used10retained source features,
read-only queries and one owned network-isolated PostGIS under256MiB/one CPU;
cleanup removed the fixture. No source was relabelled synthetic, admitted,
repaired or seeded into an accepted release. P07-T030 remains open for official
canonical admission and the applicable admitted postal/adjacency release pair.
Prior source origin/version/metadata confirmation and mathematical references are
provided; no duplicate upload or user-authored answers are requested.

Coverage/reuse, commands, exact hashes and failures: `evidence/acceptance/pending-maps/20261103T014753.566120Z/preflight.json`,
`postal-product-first`, `postal-product-retry`, `postal-product-final/report.json`
and `reference-review.json`. First bootstrap SQL connection terminated; next
setup exited137. Exact host cause remains unknown. Waiting for the final TCP
listener rather than the temporary bootstrap Unix socket passed. No product
criteria or source gate changed. ApplicableCP-001/002/006/018/020/033/037.


## 3 November2026 — independent nine prerequisite review

Original targets: P07-T030. No original closed;405/507scoped,66/168delivery,38Maps remain. Current official catalogue/resource snapshots retained; the resource remains a sandbox shell without exact supplied-byte/version binding. Origin/version/metadata and six mathematical pairs/twelve SQL comparisons remain provided. No duplicate upload/download or polygon reparse.

Evidence: `evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md`, per-original `reviews/`, `requirement-feature-audit.json`, `publisher-recheck.json` and `user-order-decision.json`. Before-record snapshots retain exact previous bytes. CP-001/002/006/007/009/018/023/033/037 apply. Coverage review reuses existing source/native/browser/contract suites; no new test or repeated heavy fixture is justified for this record-only work. Current short checks are in `final-checks.json`. IdentityService/ApiGateway/shared-auth code/config/services, source uploads, active releases and original procedures remain unchanged. Whole-unit acceptance and completion-only lessons remain pending.


## 3 November2026 — actual official portal retrieved

Normal public GET retrieves the IndiaPost KnowYourPINCode page and its public
application documents. This advances the earlier transport failure; it does not
supply the exact polygon source/version/checksum/terms binding. No authentication,
CAPTCHA or session endpoint was bypassed, and no dataset download or polygon
reparse occurred. A helper's chunk-naming assumption failed before retrieval;
resolution then used the explicit actual public webpack path. All source
origin/version/metadata confirmations and mathematical/product comparisons stay
provided. P07-T030remains unfinished for actual admission/release acceptance; no
repeat input request. Findings/documents: `evidence/acceptance/independent-nine/20261103T031832.046807Z/official-portal-findings.json`.
CP-002/006/009/018/023/037apply; no original acceptance change.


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
