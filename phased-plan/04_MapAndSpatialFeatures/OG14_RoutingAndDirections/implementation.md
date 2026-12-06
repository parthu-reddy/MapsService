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

### Coverage, reuse and observed fixture correction

CP-001/002/006/008/018/023/028/033/037 apply. Existing reviewed-route/corridor and
complete-component receipts supply240exact native observations. Only source/path
predicate review and their byte closure were recalculated; no240case/browser/long
load rerun or graph build/import. Extend existing
`TestPoolProtocolFailuresCancellationAndPinnedContext` for the distinct actual
admission-count/cancel/drain assertions; no duplicate route harness. Affected
`go test -race -count=1 ./internal/routinggraph ./internal/routing ./scripts/national/queueprobe`
and matching `go vet` pass. New read-only queue probe uses the real Go pool/native
engine, one CPU/512MiB/networknone/readonly and owner-checked teardown.

The first two queue attempts failed readiness because the sealed build configuration
has verbose status disabled, omitting has_tiles. The existing application serving
configuration enables it. The fixture now matches that one setting; readiness
validation, graph/costing data and resource limits are unchanged. First logs and
both executed wrapper snapshots remain in the run; final fixture was removed.
This is a fixture configuration finding, not a changed engine protocol.

The consolidated source-path corpus supports alternative legal source paths;
`scripts/national/reviewed_routes.py` exact-way-word intake remains unchanged and
was not falsely claimed to consume the new resource. The retained deterministic
`review_retained.py --output NEW_JSON` checks240identities, source expectations,
whole-path predicates, existing executed hashes and measured caps. Review took22.2s;
new queue wrapper32.7s including exact graph integrity. Go race packages4.7s/1.6s.

# P09-W01 — Inactive routing graph candidates

The OG14 plan/checklist/W01 validation procedures, P09 milestone guidance,
architecture/geographic/operations contracts, automation rule and exact tracker
dependencies were read before work. P04-W04/P02-W04 current canonical inputs and
artifacts verify. OG01's actual boundary/oracle lessons were read; OG03 and OG06
remain unfinished and have no whole-unit lessons. Source follow-up remains
parked, no new human resource request is due, and identity remains deferred.

`internal/routinggraph` and `cmd/maps-graph` implement the Go candidate boundary.
The reusable [native runner](../../../scripts/routinggraph/probe.py) orchestrates
the existing P04 acquired-object/reference validator, pinned converter and
native arm64 Valhalla. It retains exact original XML/manifest/OSM config,
generated PBF, engine config, smoke profile and native graph files. Sealing
creates an exclusive manifest binding every file, source/config/profile hashes,
graph format and exact engine image digest. Changing a profile changes release
identity; successful snapshots remain read-only and inactive.

One supervisor starts its own engine child on a read-only candidate mount.
Internal readiness verifies the full inventory, native version/verbose status,
known route distance and full decoded polyline endpoints. Native snapping is
bounded to a 50 m search cutoff/radius; first/last canary coordinates must be
within 0.00005 degrees per axis. These fixture tolerances are not geographic
accuracy guarantees. A pinned lease cannot adopt a later pool's graph/profile.
The public gateway/default API remain unchanged and cannot activate candidates.
The product calculation adapter, coverage/profile validation and active-set
switching are later packages. [Operator contract](../../../docs/development/ROUTING-GRAPHS.md).

## Commands and current evidence

```sh
python3 scripts/routinggraph/probe.py
python3 scripts/routinggraph/regressions.py
```

[Current native run](../../../evidence/P09/graph-runs/20261020T124650.910042Z/report.json)
passes eight inventories: frozen native artifacts; actual status/known routes;
old/new pool pinning; wrong native graph rejection; supervisor liveness/readiness;
live graph corruption/good-pool isolation; stop/restart/good-pool isolation; and
a live native process without graph whose route fails and which cannot start
the supervised candidate pool. Five ordinary race methods additionally verify
inclusive 63/64/65-file and 32 MiB minus/exact/plus-one-byte bounds, 64 KiB
metadata boundaries, missing/empty/extra/symlink/corrupt files, no-clobber,
acquired input/profile rejection, malformed shape/endpoints, protocol faults,
redirect/oversized-response denial, bounded cancellation and recovered capacity.
Structural unit bytes are explicitly labelled and are not native graph proof.

Four native builds each contain **12,906 bytes** across seven files, excluding
the manifest. The two frozen-input builds have exactly identical complete
manifests/files and graph identity
`sha256:e74f20d33b39e1d1841134c6011e205f2146cb89a79c3c571984cbcf0deab559`.
Changing only `use_highways` to 0.6 yields
`sha256:ea35e74dc1e331e0e10d4a053afc0ef558b6191b4d3293a26067b663f50bae2a`.
The translated synthetic source and matching canary have a separate release.
Independent GeographicLib distance bounds allow 3 m engine serialization error.
Measured build cgroup peaks range **42,315,776–43,233,280 bytes**, below the
805,306,368-byte cap. One CPU/256 PIDs, network-none builds and capped internal
serving pools are local fixture measurements, not national capacity evidence.

[Current regressions](../../../evidence/P09/graph-regressions/20261020T124744.916022Z/report.json)
pass fresh stable-code CI (76 ordinary Go race methods, seven Python methods,
54 scaffold HTTP observations and locked compile/vet/client/contracts), eight
lifecycle and five packaging cases. Prerequisite/native/public-map/postal scopes
are reused only after exact unchanged-input/artifact validation. No fresh
rendered journey or historical native pass is claimed. Original P09 scenario
states have not advanced. [Canonical W01 acceptance](../../../evidence/P09/P09-W01/manifest.json)
binds these reports, retained attempts and actual candidate bytes.

## First failures and corrections

- [First direct unit result](../../../evidence/P09/graph-baseline/20261020T121643.208374Z/initial-unit-failure.md): the corruption fixture tried to overwrite read-only snapshots and ignored a failed profile write. It now explicitly changes its owned file permissions and checks writes.
- [First native attempt](../../../evidence/P09/graph-runs/20261020T122218.512159Z/report.json): non-verbose native status omitted `has_tiles`; no candidate became ready. The pinned upstream source established verbose request/config requirements.
- [Cancellation fixture failure](../../../evidence/P09/graph-runs/20261020T124029.997643Z/report.json): after status became POST, the fake server left a request body unread and cleanup reached the 45-second test timeout. It now drains the body and bounds the wait.
- [Wrong verbose setting](../../../evidence/P09/graph-runs/20261020T124151.591590Z/report.json): the setting was initially placed under `loki.service`; the pinned source requires `service_limits.status.allow_verbose`. The Go config validator now requires the correct setting.
- [Actual wrong graph accepted](../../../evidence/P09/graph-runs/20261020T124306.007391Z/report.json): a canary snapped about 11 km to a translated graph with nearly identical length. Readiness now validates the native polyline endpoints as well as distance, with bounded snap search. The same real-engine mismatch assertion now passes without weakening it.
- [Superseded regression attempt](../../../evidence/P09/graph-regressions/20261020T124403.354455Z/report.json): graph correction occurred during lifecycle validation; both the lifecycle input guard and collector correctly rejected changed-input evidence. The subsequent run uses stable corrected sources. Failed/incomplete and current passing runs remain separate; no automatic retries.

## Scope and continuation

Source originals, uploads, existing previews, active-release state and original
scenario outcomes remain preserved. No actual-source admission/rights, India
coverage, 200-case legality corpus, full routing API/trace-chain acceptance,
physical-device, national build, paid provisioning, authenticated integration or
production readiness follows from these fixtures. No OG14 lessons file is due
until its entire implementation and applicable acceptance finish.

After W01 local acceptance, next is **P09-W02 / OG14**: bounded first-party public
routing adapter and capability discovery under maps-first dependencies. Coverage,
profile/source gates and deferred identity integration remain explicit.

[Final proof/plan/contracts/source/state checks](../../../evidence/P09/graph-final-checks/20261020T125352.224812Z/report.json) record their actual outcome. Previously passed application inventories were not repeated.

# P09-W02 — Bounded inactive first-party routing candidate

The owning plan/checklist/validation, P09 contract/scenario guidance, exact
maps-first W02 dependency override, existing P02 adapter experiments, W01 proof,
automation requirements and OG01 observed boundary lessons were read. W01's
original source/config/profile/engine/native artifacts remain unchanged and
hash-verified. OG03/OG06/OG14 are unfinished and have no whole-unit lessons.
Source follow-up and identity stay deferred; no new human resource is required.

`internal/routing/candidate.go` composes the engineering API with a verified
immutable `routinggraph.Pool`. The new `routinggraph/route.go` explicitly sends
car as native auto with its frozen profile; it validates complete polyline6
geometry, ordered break stops, maneuver ranges and summary/leg/maneuver totals.
SI values, graph/profile context, static ETA, requested locations, actual leg
endpoints, content-derived result identity and computation UTC are returned.
Capabilities advertise only candidate car smoke; all other modes/options,
matching, directed-edge extraction and live traffic remain unavailable.
[The adapter contract](../../../docs/development/ROUTING-ADAPTER.md) records the
budgets, status mapping, point semantics, rate/concurrency limits and integration
boundaries. `cmd/maps-routing`, the mounted product OpenAPI and generated browser
types remain unchanged; this candidate is composed only by isolated tests until
coverage/admission and later profile gates pass. Its separate candidate OpenAPI
is schema-checked against actual HTTPS observations.

```sh
python3 scripts/routingadapter/probe.py
python3 scripts/routingadapter/regressions.py
```

[Current native/API proof](../../../evidence/P09/adapter-runs/20261020T132636.178145Z/report.json)
passes seven inventories and 55 HTTPS schema observations, including both real
native graphs, independent GeographicLib SI oracles, reverse/nearby/repeated
ordered waypoints, inclusive 16-stop/4096-byte limits, unsupported controls,
stale context, unchanged product isolation, network quota with changing forged
forwarded addresses, deterministic proxy cancellation/busy/timeout/outage and
recovered capacity. Three new ordinary race methods cover strict API input,
malformed engine geometry/metrics/modes, L−1/L/L+1 decoded vertices and native
protocol faults. HTTP400/code442 NO_ROUTE mapping is a protocol unit; actual
disconnected components and input/snap/full-path coverage belong to W03.
Connection cancellation does not establish immediate native CPU preemption.

## Retained failures and current closeout

- [First API attempt](../../../evidence/P09/adapter-runs/20261020T131543.935826Z/report.json): native tests passed; the schema harness lacked method-error fallback for GET on the POST calculation path. It now checks the documented 405 error schema; later native/API runs pass. No product assertion was waived.
- [First regression attempt](../../../evidence/P09/adapter-regressions/20261020T131811.129027Z/report.json): CI passed 79 ordinary Go race methods; lifecycle correctly rejected changed input inventory after the independent search chat added `internal/searchindex` files during validation. The search work is preserved. This failed run does not count as lifecycle acceptance.

- [Strict graph-context regression](../../../evidence/P03/fast-feedback/20261020T132615.906243Z/report.json): an explicitly empty `graph_release` was treated like an omitted field, contrary to the candidate schema. The regression first failed; parsing now rejects any supplied non-digest value before engine work. The refreshed native/API run includes the passing strict-input race inventory.
- [Second regression attempt](../../../evidence/P09/adapter-regressions/20261020T132351.595831Z/report.json): the CI run passed its pre-fix inventory; subsequent lifecycle/source integrity correctly rejected the routing strict-input edit. It is retained as invalidated evidence, not current acceptance.

- [Third regression attempt](../../../evidence/P09/adapter-regressions/20261020T132755.825021Z/report.json): all eight lifecycle cases passed, then the unrelated-container assertion failed because three independent P11 fixture containers present at the initial snapshot were removed by their owner. [Start-ID and owner-cleanup correlation](../../../evidence/P09/adapter-concurrency-audit/20261020T133330.923599Z.json) is retained separately; this failed attempt stays failed. Retry began with only the two preserved long-lived previews present.

[Current regression closeout](../../../evidence/P09/adapter-regressions/20261020T133716.891788Z/report.json)
passes current CI (84 ordinary Go race methods), eight fresh lifecycle cases and
five fresh packaging cases. CI is explicitly reused from its exact current
input/artifact inventory; the passing lifecycle run also executes its required
current CI validation. The prior failed preservation attempts remain failed.
A further preservation retry at `20261020T133229.992187Z` also passed all eight
cases but saw a temporary container disappear; the final retry records a
3.37-second quiet window before running the unchanged assertions. All prior
native/rendered scopes verify without a new browser claim. Native serving
snapshots measured 49.87 and 58.59 MiB under 512 MiB caps (instantaneous samples,
not peaks or capacity guarantees). [Canonical W02 acceptance](../../../evidence/P09/P09-W02/manifest.json)
binds current code, contracts, candidate bytes, commands, retained failures and
all raw artifacts. The maps slice is verified; full W02 remains in progress.
Next safe action is W03 input/snap/full-path coverage and genuine no-route states.
Original P09
scenario states, source/admission/profile/coverage, authenticated/private,
physical-device and production acceptance remain open; no lessons file is due.

[Final proof/plan/contracts/source/state checks](../../../evidence/P09/adapter-final-checks/20261020T134106.396721Z/report.json) record their actual outcome. Previously passed application inventories were not repeated.


# P09-W03 — Input, snap and complete path coverage

The owning plan/checklist/validation, exact W02/P04-W02 prerequisites,
architecture/geographic contracts, automation rule, current checkpoint and
OG01's actual boundary/oracle lessons were read. OG03/OG06/OG14 remain unfinished
and have no whole-unit lessons. W02/P04 canonical inputs remain unchanged.
Source follow-up and identity remain deferred; no new human resource is due.

`internal/routing/coverage.go` freezes the canonical union of synthetic
`product_supported` coverage from the P04-derived postal read model, with exact
source, release, geometry and graph identity. Runtime uses the existing spatial
read role in read-only transactions. Region/vertex counts are bounded before
union; missing source, missing/invalid coverage or database failure fail closed.
The snapshot cannot adopt later source/geometry edits. Political display shapes
are excluded and no processing buffer expands service admission.

`CoveredCandidateHandler` is a separate calculation-only engineering composition.
It checks every requested location before routing, then both snapped endpoints
of every leg and the complete original polyline6 path with native `ST_Covers`.
Outer/hole/island rings are included; hole interiors and positive gaps fail.
No clipping or simplification can turn an unsupported path into a success.
Responses distinguish `OUT_OF_COVERAGE`, native disconnected `NO_ROUTE`, coverage
unavailability and graph/engine failures. Successful results include exact
coverage identity and per-leg snaps, with `coverage_validated=true` and
`production_admitted=false`. The mounted product, W02 smoke handler/capabilities,
product OpenAPI and browser inputs remain unchanged.
[Detailed operator/developer contract](../../../docs/development/ROUTING-COVERAGE.md).

```sh
python3 scripts/routingcoverage/probe.py
python3 scripts/routingcoverage/regressions.py --resume evidence/P09/coverage-ci-selection.json
```

[Fresh native/API run](../../../evidence/P09/coverage-runs/20261020T140541.401852Z/report.json)
passes nine inventories and 30 HTTPS schema observations. The real P04 acquired
object adapter stages seven tiny authored coverage variants. Real Valhalla
routes within two disconnected networks and reports no route between them.
Boundary plus/minus 1e-9-degree inputs, holes between otherwise covered route
vertices, rejected outside snaps, region unions, every waypoint/leg, immutable
snapshot/source/graph context and actual database stop/restart/recovery pass.
Read-only denials and cancelled pool acquisition recover capacity. Explicitly
labelled structural SQL fixtures test 63/64/65 input regions and
9,999/10,000/10,001 aggregate input vertices; they do not claim acquired-source
identity. The new graph builds at 42,766,336 bytes measured cgroup peak under a
768 MiB build cap; serving/database samples are retained as instantaneous
observations, not peak or national-capacity guarantees.

The separate JSON schema checks real HTTPS responses and invalid missing context,
coverage flag, coordinates and negative metrics. Two ordinary race methods test
strict coverage context and fail-closed missing snapshots; existing W02/graph
race inventories remain current. Full local CI passes 86 ordinary Go race
methods. No browser input changed, so no new rendered journey is claimed.

## Retained first failures

- [First seal failure](../../../evidence/P09/coverage-runs/20261020T140151.721342Z/report.json): native graph construction succeeded but the existing strict graph manifest reader rejected the full acquisition manifest's extra fields. The owned fixture now retains the full acquisition manifest and supplies the same explicit minimal graph adapter manifest used by W01. The original source/object and failed graph remain preserved; W01 code and its proof are unchanged.
- [First schema failure](../../../evidence/P09/coverage-runs/20261020T140301.376586Z/report.json): all six then-current native checks passed, but the new candidate schema omitted `OUT_OF_COVERAGE` from its error enum. The schema was corrected; fresh expanded native/API runs pass. This failed attempt is retained separately.
- [Eight-case supporting run](../../../evidence/P09/coverage-runs/20261020T140422.898355Z/report.json) passed before the explicit every-waypoint/every-leg gap was added. The current nine-case run supersedes it for the expanded scope; neither is counted twice.

Water traversal follows explicit service polygons rather than an accidental
land-only mask. The geometry-layer island/water-span comparison passes;
actual ferry paths/exclusions, full profile legality, exact-edge/matching,
actual coverage/source rights/admission, original full scenarios, authenticated
integration, physical devices and production acceptance remain open. The tiny
disconnected graph explicitly disables the optional native connectivity grid;
its actual pathfinding returns 442 and that setting joins graph identity.
No source, active release or optional supplemental capability is admitted.
No whole-unit lessons file is due. Next is P09-W04 profile legality validation.

[Current regression closeout](../../../evidence/P09/coverage-regressions/20261020T140739.992418Z/report.json)
passes eight fresh lifecycle cases and five fresh packaging cases. The separately
fresh CI (86 ordinary Go race methods) is reused only after exact current
source/artifact verification; the lifecycle runner also executes its required
current CI. All prerequisite/native/rendered scopes verify unchanged. No new
rendered journey is claimed. [Canonical W03 proof](../../../evidence/P09/P09-W03/manifest.json)
binds commands, hashes, original failed acquisition/build snapshots and current
passing artifacts. W03 remains in progress for full actual-source/product/original
scenario acceptance; its verified maps slice supports W04 profile legality work.

[Final proof/plan/contracts/source/state checks](../../../evidence/P09/coverage-final-checks/20261020T141357.418178Z/report.json) record their actual outcome. Previously passed application inventories were not repeated.

# P09-W04 — Four-mode candidate profile legality

The owning plan/checklist/validation, W03 maps dependency, exact tracker,
geographic/architecture/fixture contracts and automation rule were read before
continuation. OG01's actual boundary/oracle lessons were applied; OG03/OG06/OG14
remain unfinished and have no whole-unit lessons. Original source documents,
prior routing/coverage evidence, active resources and parallel discovery/search
work are preserved. Source follow-up and identity remain deferred; no new human
resource or optional motorcycle scope is activated.

`routinggraph/profile_candidate.go`, `profile_access.go` and `profile_corpus.go`
add explicit static car/auto, truck, bicycle/hybrid and pedestrian/foot candidate
profiles. A runtime-created `ProfileGate` requires the complete operator-owned
synthetic corpus to execute against one supervised immutable graph. Missing
strata, wrong mode, graph/context drift, malformed output or an unfulfilled
expectation cannot approve any mode. Gate/profile identities include effective
options, graph, corpus and observed directed paths; computation time is excluded.

`routing/ProfileCandidateHandler` composes that gate with the W03 immutable
coverage snapshot. It advertises only the four validated synthetic modes while
both graph and coverage query dependency are available. Calculation retains every
input, per-leg snap and full-path coverage check. Truck requires four finite SI
fields with explicit kilogram-to-tonne conversion; only hard ferry exclusion is
exposed alongside those controls. Native dismount maneuvers preserve their
pedestrian/foot modes and metrics. Unsupported options, conditional/departure
semantics, motorcycle, transit and live traffic stay unavailable.
[Detailed candidate contract](../../../docs/development/ROUTING-PROFILES.md).

The source-access guard rejects private/no-access and unsupported conditional
traversal, and limits destination-only access to first/last directed traversal.
This is a conservative postcondition: it may refuse a native path even when an
alternate exists, and does not mislabel that refusal as disconnected `NO_ROUTE`.
Native penalties are preferences, not permission. The actual path is checked
with bounded same-graph/profile `edge_walk`, using lossless decimal JSON IDs.
Only zero-geometric endpoint fragments and consecutive identical coordinates
are removed when comparing the exact path. There is no `map_snap` fallback or
claim of protobuf fractional precision/durable road binding.

```sh
python3 scripts/routingprofiles/probe.py
python3 scripts/routingprofiles/regressions.py --resume evidence/P09/profile-ci-selection.json
```

[Current native/API evidence](../../../evidence/P09/profile-runs/20261020T145246.047056Z/report.json)
passes all 90 independently authored legality cases and 121 actual HTTPS schema
observations. The corpus covers one-way/contra-flow, no-turn/only-turn, disconnected
flyovers, divided carriageways, no/private/destination access, mode-specific
foot/cycle/motorway use, dismount, all twelve truck below/equal/above cases, and
ferry traversal/hard exclusion. Results are 82 supported native paths, four
genuine disconnected native no-routes and four conservatively rejected
bicycle/pedestrian private/destination through paths. The TLS API repeats all
90 outcomes through its coverage/gate boundary and tests strict controls,
stale graph/profile/gate/coverage identity, default product isolation, bounded
capacity/cancellation/recovery and coverage-client outage disabling capabilities.

The new native graph contains 51,361 bytes in 11 files; build cgroup peak is
45,178,880 bytes under a 768 MiB cap. These are tiny fixture measurements, not
India-scale capacity. Ordinary tests additionally cover exact SI conversion,
adjacent-float/nonfinite input bounds, profile fingerprints, incomplete gates,
wrong native modes, dismount normalization, dependency/protocol faults,
clamp/oversize/redirect denial and cancellation. The pre-precision full CI passes 96
ordinary Go race methods, including four parallel discovery methods; exact current
input/artifact verification controls reuse of that CI result.

## Retained failures and corrections

- [First corpus attempt](../../../evidence/P09/profile-runs/20261020T142854.208053Z/report.json) passed 76/90. Reverse/exact-node trace parsing rejected zero-traversal outgoing fragments; bicycle dismount output contained genuine walking maneuvers; bicycle/pedestrian private/destination through routes violated the intended public access policy. No gate was created.
- [Diagnostic attempt](../../../evidence/P09/profile-runs/20261020T142956.734465Z/report.json) retained exact native requests/responses. It confirmed that broad private penalties do not establish access and exposed native clamping of an over-large penalty. The candidate now uses the supported bound and rejects clamp warnings. The source guard blocks unsupported access before success, dismount modes remain explicit, and exact shape comparison handles only truly zero-geometric tails.
- [Supporting native pass](../../../evidence/P09/profile-runs/20261020T143218.704151Z/report.json) passed all 90 after those corrections; [supporting API pass](../../../evidence/P09/profile-runs/20261020T143732.502388Z/report.json) then passed 90 cases and 118 HTTPS observations. Neither substitutes for the later expanded protocol/ferry/dismount acceptance.
- [Expanded unit attempt](../../../evidence/P09/profile-runs/20261020T143927.561450Z/report.json) failed the existing W02 100 ms route-context assertion while full CI was also running. The new profile fault test passed. Full CI subsequently passed the same stable sources, and a separate native retry passed all ordinary/native assertions. No existing deadline/assertion was relaxed; concurrency is a possible scheduling contributor, not a proven product cause.
- [Expanded schema attempt](../../../evidence/P09/profile-runs/20261020T144236.237303Z/report.json) passed all 90 native cases and 118 HTTPS observations, then failed schema startup because AJV was unavailable in the shared web dependency directory. The runner now installs an exact package/lock copy in its own runtime. The current fresh run passes its independent locked schema check. Failed reports, graph/source snapshots and raw observations remain immutable.

The mounted product command/OpenAPI/browser types remain unchanged. No actual
India source rights/admission/coverage, all-road restrictions, reviewed India
corpus, departure/conditional routing, full exact-edge/matching or authenticated
integration, physical-device or production acceptance follows. W04 remains in
progress for full original acceptance; its verified maps slice supports W05
route-panel/waypoint/instruction/cancellation work. No whole-unit lessons file
is due, and no new rendered journey is claimed.

## Exact vehicle precision and concurrent prerequisite refresh

Final input review found that a finer-than-tag vehicle value could be rounded
away by float32/native modelling or even float64 JSON decoding. The candidate
now checks the original JSON number with bounded exact rational arithmetic,
requires 0.01 m dimension steps and 10 kg weight steps, and rejects unsupported
precision before native work. A request such as height `3.0000000000000001`
cannot silently become `3`. Internal typed options enforce the same precision.
The separate candidate schema documents those steps. Two added ordinary tests
and three new actual HTTPS negative controls verify both sides of that boundary.
The current native/API run above passes all 90 cases and 121 HTTPS observations.

[First regression collector](../../../evidence/P09/profile-regressions/20261020T144701.126226Z/report.json)
passed its eight lifecycle and five packaging cases, then correctly failed
predecessor evidence integrity after the independent P11-W02 discovery migration
advanced the two database test catalogues from 11 to 12 migrations. The discovery
owner's accepted refresh preserves previous proof bytes and validates the additive
migration with actual native database evidence. Current routing acceptance checks
those refreshed prerequisite records; the failed collector is retained separately.
No unrelated migration or search change was reverted or claimed as routing work.

[Post-precision full CI](../../../evidence/P03/ci-runs/20261020T145401.016705Z/report.json)
passes 98 ordinary Go race methods with current compiled inventory and all local
CI gates. The current 90-case/121-HTTPS native run includes exact original-number
precision rejection and uses an isolated locked schema dependency copy. Earlier
supporting passes remain scoped to their earlier input hashes.

[Current regression closeout](../../../evidence/P09/profile-regressions/20261020T145607.659887Z/report.json)
passes eight fresh lifecycle and five fresh packaging cases against the precision
change. Its independent current CI reuse verifies all 98 ordinary Go race methods'
source/artifact inventory; lifecycle also executes its required current CI. All
refreshed prerequisite and prior native/rendered evidence verifies in its original
scope. [Canonical W04 proof](../../../evidence/P09/P09-W04/manifest.json) binds
actual commands, input/artifact hashes, retained failed collectors and their child
reports, native source/graph snapshots and the passing candidate. The maps slice
is verified; full W04/source/product/original scenario acceptance remains open.
The main checkpoint now points to P09-W05; parallel P11 work is preserved.

[Final proof/plan/contracts/source/state checks](../../../evidence/P09/profile-final-checks/20261020T150135.991324Z/report.json) record their actual outcome. Previously passed application inventories were not repeated.

# P09-W05 — Directions panel implementation and validation in progress

The current checkpoint and original W05 dependencies (W04 profile maps slice and
W04 map experience slice), owning plans/checklists/validation, automation rule,
shared routing/geographic/fixture contracts and actual OG01 lessons were read.
OG03/OG06/OG09/OG14 have no completed whole-unit lessons. The prior memory's P06
checkpoint was stale; execution/STATE.json and CHECKPOINT.json controlled this
continuation. Original source documents, frozen product contracts, active
resources/releases, independent search work and deferred identity are preserved.

`RoutePanel.tsx` and `directions.ts` implement ordered coordinate/map stops,
validated modes and explicit truck SI fields, alternative selection, per-leg
metrics/instructions/dismount labels, instruction highlights, cancellation,
request-generation guards and style/retry reconstruction. Route overlays are
created when a result exists; an empty panel does not start their GeoJSON work.
Default product routing stays unavailable. The explicit inactive Go directions
composition uses the runtime-created W04 gate and coverage snapshot, validates
every native alternative's source access/exact directed walk/full path, and binds
path/control/context identities. A separate candidate OpenAPI leaves the frozen
product contract/types unchanged. Saving a selected path and its reload remain
P10-W04/deferred authenticated integration; no anonymous save route was added.

[Reusable commands, contracts and limits](../../../docs/development/DIRECTIONS.md)
describe the owned native fixture and rendered journeys. Development failures
and corrections are retained in
[the observed event ledger](../../../evidence/P09/directions-development/observed-events.json)
and immutable `evidence/P09/directions-runs/` / `directions-browser/` attempts.
Native supporting runs pass actual equal-choice alternatives, four-mode ordered
and repeated stops, explicit identical/short/path/coverage/access/no-route states,
plus the complete 90-case W04 legality gate. These supporting native checks do
not make a failed browser parent run successful. Focused browser passes prove
selected path/narrative correspondence, order/reordering, stale success/failure,
actual API/native-proxy cancellation/capacity recovery and style/retry/resize in
their recorded selections. Full current matrices and affected regressions remain
required before the maps slice is accepted; no canonical W05 pass is claimed by
this in-progress entry.

Cancellation observation uses a fixture-only delay after consuming its body,
with independent per-test API and native-proxy counter baselines. Evidence writes
are held in a bounded 64 MiB collector and flushed after timed calls, avoiding
synchronous fixture disk work on the native response path. This is not proof of
Valhalla CPU interruption during arbitrary expensive production routing. Existing
engine/application deadlines remain unchanged. Identical/sub-5m inputs and native
short reverse paths that cannot retain an exact edge walk have explicit refused
states; there is no fabricated route, false disconnected result or HMM fallback.

Full W05/OG14, original scenarios, actual India data/rights/coverage and reviewed
200-case corpus, durable fractional binding/matching, saved-path reload, physical
devices and production acceptance remain open. P09-W06 still needs P04-W06/source
admission; the user-deferred source follow-up remains parked with no new human
request. No whole-unit lessons file is due.

## W05 verified maps slice and current continuation

P09-W05 has a verified inactive directions maps slice: 80 fresh root/subpath
browser cells cover native alternative selection, matching path/metrics/instructions,
ordered/repeated waypoint editing, map picking, explicit truck/static/dismount
states, cancellation/stale responses and style/retry reconstruction. Three native
inventories, all 90 prerequisite legality cases and 12 first-party HTTP/schema
observations pass. Current affected regressions pass: 120 map, 80 postal explorer
and 70 foundation browser cells, 107 ordinary Go race methods, eight lifecycle
and five packaging cases. The retained root map pass was hash-verified with only the exact final screenshot timeout change; the subpath map inventory reran. [Canonical W05 proof](../../../evidence/P09/P09-W05/manifest.json)
and [OG14 implementation](implementation.md)
retain commands/hashes, first failures, source snapshots and the mobile capture
limitation. Full original/P06/save-reload/source/physical-device/production gates
stay open; unverifiable short reverse paths are explicitly refused. P09-W06 waits
on P04-W06/source admission. Independent P11-W03 maps/API work is already verified. Next is P11-W04 reviewed multilingual/typo/address relevance corpus;
source follow-up stays parked and identity remains deferred.

Actual accepted reports:

- [routes](../../../evidence/P09/directions-runs/20261020T160455.271156Z/report.json)
- [maproot](../../../evidence/P06/map-runs/20261020T161633.586082Z/report.json)
- [mapsubpath](../../../evidence/P06/map-runs/20261020T191726.420897Z/report.json)
- [explorerroot](../../../evidence/P07/explorer-fixture-runs/20261020T192233.687546Z/report.json)
- [explorersubpath](../../../evidence/P07/explorer-fixture-runs/20261020T192603.184537Z/report.json)
- [foundation](../../../evidence/P03/foundation-e2e/20261020T192928.346332Z/report.json)
- [regressions](../../../evidence/P09/directions-regressions/20261020T193103.739826Z/report.json)
- [validation](../../../evidence/P09/directions-validation/20261020T191725.349285Z/report.json)
- [route-0](../../../evidence/P09/directions-browser/20261020T160533.742765Z/report.json)
- [route-1](../../../evidence/P09/directions-browser/20261020T161111.143761Z/report.json)
- [explorerroot-browser](../../../evidence/P07/explorer-runs/20261020T192255.048800Z/report.json)
- [explorersubpath-browser](../../../evidence/P07/explorer-runs/20261020T192619.939036Z/report.json)
- [ci](../../../evidence/P03/ci-runs/20261020T193103.812820Z/report.json)
- [lifecycle](../../../evidence/P03/lifecycle-commands/20261020T193226.042450Z/report.json)
- [hygiene](../../../evidence/P03/repository-hygiene/20261020T193451.662328Z/report.json)
- [visual](../../../evidence/P09/directions-visual-review/20261020T161230Z/report.json)

The frozen 53,519-byte owned graph was reused only after current source/profile/
OSM-config/engine/file verification and copying into a separate runtime. All 90
legality cases and the current native/API/browser inventory reran; no previous
browser pass was substituted. Current Go/TypeScript snapshots, raw native
requests/responses/timings, binaries, browser revisions, traces/screenshots and
failed attempts remain hash-bound. Existing independent-client proof passed exact
current-input/artifact verification and retains its original scope; its example
client imports no application workspace/API.

The native proxy delay first failed to observe disconnect because it had not
consumed the body. It now holds only the actual alternatives RPC after draining
that body, and every browser cancellation must increase both independent API and
native-proxy counters before a fresh route succeeds. The native raw collector is
bounded to 64 MiB and writes after timed work. Three earlier corpus cases failed
closed under native availability deadlines; fixture disk work was a possible
contributor, not a proven cause. No application/engine deadline was relaxed.

Other retained development findings include component/model module-name casing,
Node ESM test resolution, wrong coordinate wire names, an unsuitable alternative
fixture and truck clearance assumption, short reverse trace collapse, sandbox
launch and internal-network loopback failures, asynchronous audit response races,
journey/capture harness budgets, an option-disabled assertion mismatch, and a
completed non-navigation Add stop click stalled in the driver's navigation wait.
That repeated click now has explicit per-action stop-count and unchanged-URL
assertions. An empty panel defers route GeoJSON setup until a result exists.
Malformed response shapes have one bounded friendly failure state.

A separate rendered mobile inspection found one app/header/workspace before and
after capture, no page errors/overflow, and clean viewport/CSS-scale images. One
original tall native-DPR full-page image repeats content and is excluded from
positive layout evidence; its exact raster/capture cause remains unconfirmed.
The separate inspection adds no E2E acceptance count or physical-device proof.

No whole-unit lessons file is due. Full W05/OG14/original scenario/source/rights/
India corpus, selected-route persistence/reload, exact fractional binding/matching,
physical-device, capacity and production acceptance remain open. Source follow-up
stays parked; no new human input or active release was requested/created.

[Final proof/plan/contracts/source/state checks](../../../evidence/P09/directions-final-checks/20261020T193729.215665Z/report.json) record their actual outcome. Previously passed application inventories were not repeated.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J37–J48/J59: literal independent SI endpoint expectations, lexical truck controls, unavailable/duplicate modes, finite summaries, edge/maneuver guards, exact 1,000 vertices, bicycle dismount, opaque selection tokens and distinct alternative-count limits.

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


## 26 October 2026 — regional alternate proof diagnosis

The 35-ready-package review reused the retained regional failure and performed
three bounded read-only native requests against the existing sealed development
graph. The primary `edge_walk` returns its exact calculated geometry (nine edges).
The pedestrian alternate returns HTTP 200 but a different geometry (also nine
edges). Thus a successful native response cannot verify that alternate. Exact
requests/responses, hashes and configured-host hash are retained in
`evidence/P09/regional-alternate-diagnosis/20261026T104646.842013Z/report.json`.
The strict whole-path guard and explicit unavailable alternative capability remain;
no parser, source guard, acceptance or source/production admission is weakened.
This diagnosis is not a new full route-profile/browser acceptance run. Applicable
CP-002/006/018/020/023; source-backed primary engineering remains separately
verified and the native alternate compatibility limitation remains open.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 46 to 43. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Reviewed actual-source/profile/India legality and performance corpus, complete restriction/exact-edge/matching variants, private/product/device acceptance and regional alternate compatibility remain open. Primary four-mode regional routing and opt-in native path save/recalculation are verified.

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

## 27 October 2026 — acceptance checkpoint, stopped by user

P09-T001/T002 now have reviewed candidate-fixture receipts; missing serving graphs are typed unavailable and exact loaded graph/profile are proven. Actual source/product/India acceptance remains open. See `evidence/acceptance/session/20261027T033159.374242Z/HANDOFF.md`. Per-row statuses are recorded; final historical-proof/plan/execution integrity checks are pending. CP-001/002/006/009/018/023/033 apply. No unit closeout or completion-only lessons is claimed.

## 27 October 2026 — ordered/current/cancelled routing acceptance batch

Reviewed current owner/checklist/validation, exact tracker prerequisites and OG01 lessons. CP-001/002/006/014/018/023/028/033 apply. Extend the existing three-stop, late-response, cancellation and strict-mode journeys instead of adding duplicate cases: independently compare every leg endpoint/index, save B after late A, measure native/API cancellation under the existing five-second observation bound, and inspect transit/live-traffic disclosure with native refusal. Reuse only hash-verified immutable authored g4 graph bytes; rerun current native/profile/Go and 40 selected root/subpath five-profile browser cells with one worker, unchanged timeouts. Expected 5–9 minutes. Shared owned process-group cancellation replaces bare wrapper subprocesses; existing cleanup/finally retains failures and removes owned fixtures. Exact selection: `evidence/acceptance/session/20261027T053759.450866Z/routing-preflight.json`. Actual source/India/Java/physical/whole-unit acceptance stays open.

The following native review reuses the existing 90 authored independent profile cases and nine coverage inventories without adding equivalent tests. Current compiled closure changed; run the existing two wrappers serially after browser completion, with full Go dependency hashing and owned signal teardown. Frozen profile/covers/snap/whole-path assertions and budgets remain. Expected 2–4 minutes for tiny fixtures. Candidate/full-procedure map and exclusions: `evidence/acceptance/session/20261027T053759.450866Z/routing-native-preflight.json`. No matching/ferry/India source or product permission claim follows.


## 27 October 2026 — final bounded nine-item continuation

Reviewed this owner plan/checklist/complete candidate validation and existing native/browser bodies, exact dependencies and OG01 lessons. CP-001/002/005/006/007/018/023/028/033 apply. Shared preflight `evidence/acceptance/session/20261027T053759.450866Z/final-nine-preflight.json` maps nine candidate procedures to existing assertions and exact small extensions. Run existing fixture owners serially, reuse current archived/graph bytes with complete hash checks, preserve all original browser paths/resource bounds/failures. This is supporting engineering only; Java/source/India/operator/physical/full-unit/production gates remain open.

Final selected native/browser run `evidence/P09/directions-runs/20261027T085940.551232Z/report.json` passes90current profile cases, allfour native direction inventories, native/store persistence and10selected browser executions acrossfiveprofiles/root/subpath. P09-T005 same-stops mode semantics and P09-T019 exact second-alternative save/reload are reviewed separately. Prior long annotation/history journey remains intact and its deadline unchanged. No Java/source/India/operator/whole-unit/production acceptance.

Review description corrected: this selected run omits --saved-selection, so it claims page reload and actual store persistence only. Earlier separate database/process-restart proof retains its own historical scope. Exact correction/old wording retained at `evidence/acceptance/session/20261027T053759.450866Z/routing-final-description-correction.json`; no requirement/status/test result changed.


## Next100 batch02 route contract review —27October2026

Read current OG14 plan/checklist/full procedures, OG01 actual lessons and prerequisite implementations, current90case direction report and stale covered-profile report. Applicable pitfalls CP-001/002/005/006/007/009/016/018/020/023/028/029/030/033/040. Exact selected assertions, current reuse and runtime are recorded before new tests in `evidence/acceptance/session/20261027T093122.960964Z/batch-02-preflight.json`. Extend the existing strict profile HTTP case, reuse actual graph/native helpers and keep unimplemented/missing original variants open. Source/India, Java/private, whole-unit/operator/production gates remain separate.

### 27 October 2026 — current native failure lifecycle and regional ETA/recovery

Current90legality/native directions proof:
`evidence/P09/directions-runs/20261027T103158.551893Z/report.json`.
Extended the existing nativefixture with real in-flight timeout, owned engine
stop/start marker controls, readiness/graph check and recovered routes; retained
all earlier strict/no-route/access/profile/selection assertions. First failure
`20261027T103034.007858Z` timed out because marker handling was mistakenly added
to an unused helper. The actual native-readiness loop now owns those actions;
first failure and exact corrective decision remain in the session evidence.
This was test orchestration, not an observed application cause. CP-013/023/033.

Rebuilt current regional HTTP/models/race:
`evidence/P13/regional-functional/20261027T114510.089540Z/report.json`.
All five current browserprofiles passed:
`evidence/P13/phone-preview-checks/20261027T114710.340353Z/report.json`.
Static ETA/no-traffic disclosure and unavailable transit are asserted in rendered
controls. P09-T023/025/026/028 scoped receipts retain actual evidence. Short-route
minimal semantics, explicit API departure, level-aware matching at the exact
flyover, general graph-switch chains, source/Java/operator and package acceptance
remain open rather than inferred from related tests.


## 27 October next100 native analysis follow-up

CP-002/005/006/013/040 applied. Extended existing native groups; no duplicate suite. Current proof evidence/P12/analysis-runs/20261027T125745.426313Z/report.json passes90legality/19analysisgroups andownedcleanup. P09-T008: actual native HMM upper1013/lower1014 edgewalks remainonlevel; L-shaped crossing422TRACE_MATCH_UNCERTAIN. 90caselegality route throughlevels and NO_ROUTE disconnectedturn retained. Native source/protobuf bytes and fullGo closure retained. Preflight/reviews evidence/acceptance/session/20261027T093122.960964Z; no Java/source/DEM/national/wholeunit/production admission.

###28October2026 — endpoint semantics continuation (Maps only)

Read owner plan/checklist/validation, exact P09-W02/W05 dependencies, current
common pitfalls and completed OG01 lessons. P05-W05/private product and source
admission remain unfinished; the existing Maps-first local fixture slice may
progress independently without any Java edits. CP001/002/006/008/018/020/023/028
apply. The existing DistinctFailuresAndShortRoutes case already requests
identical/~1m/reverse endpoints but only checks422. Extend it with exact
non-NO_ROUTE codes, a real finite minimal forward route bounded by an independent
straight-road metric, explicit short reverse verification refusal and unchanged
following normal-route recovery. No duplicate unit/browser test is needed.
Reuse exact sealed graph/source/config/profile bytes and the original90-case
legality corpus; run one existing native-only suite (estimated75s), retaining
original captures and failures. Product behavior is unchanged unless current
native evidence exposes a contract bug. Preconditions/reuse/runtime are in the
new delivery continuation preflight; Java source/config/runtime stays untouched.

Current endpoint proof: `evidence/P09/directions-runs/20261028T025259.685803Z/report.json`,28.765s with exact sealed graph verification/reuse. P09-T020 reviewed and recorded; no runtime product changes were needed. All90 legality and original directions/selection/native engine-stop/recovery assertions pass. Short reverse remains PATH_VERIFICATION_UNAVAILABLE; departure time and actual-source/private/deployed acceptance remain unfinished. Count347/507,160remaining.

## 29 October 2026 — separate bounded national routing worker

Read current common pitfalls, OG06/OG14plans/checklists/validation, actual OG01lessons and native/predecessor source. CP001/002/006/008/013/018/023/028/033/040/041apply. Preflight `evidence/P04/national-routing/20261029T003143.088100Z/preflight.json` maps existing worker/recipe/fixture coverage to the new distinct approval namespace, graph manifest and native profile-distance assertions. Reuse the exact pinned Valhalla3.9.1image and installed native help/default config. No countryOSMparse/build was performed; only its SHA256was rechecked.

Implementation reuses one country native supervisor/isolation/quota/deadline/log/cleanup envelope with separate basemap and graph output sealers. Existing regional caps and basemap recipe remain unchanged. New routing policy and fixed native recipe require independent inactive_local_routing_development approval before source access; basemap approvals are explicitly refused. Source/recipe/config/file hashes, actual cgroup peak and finite native exit/OOM/failure receipts remain. Graph output remains native_graph_built_pending_route_qa with production/activationfalse. Unadmitted admin/country-overrides/elevation are disabled, not fabricated. No native-stage resume or national serving/profile/coverage acceptance is claimed.

All9existing actual tiny basemap controls pass in51.48s in native-first. The same initial campaign builds thetiny graph and195mcar/truck/bicycle/pedestrian routes, but parent fails because the new route oracle was erroneously invoked on deliberately failed quota/cancel outputs. Preserve native-first and every output. Correct only fixture placement; native-routing-retry passes all3routing cases plus fourprofile190–201mindependentbounds and existing-output refusal in18.212s. Pure worker/CLI/routing policy/recipe/graph-manifest guards pass in4.499s; `evidence/P03/ci-runs/20261029T004251.909554Z/report.json` passes all13sharedgates. No unchanged India build, browser matrix or full old-proof preservation is repeated for this unmounted builder.

Agent prepares exactreviewable first inactive routing proposal and source/binary/resourcehashes in OG06HumanResponsibility. Separate operator decision is missing; no national routing attempt starts before it is provided. Source rights/geography, national data/feature composition, all93original Maps procedures and whole-unit/production gates remain open. Java source/config/runtime unchanged. No completion-only lesson file is due.


## 29 October 2026 — read-only country graph QA and approved first attempt

Extended the same source/worker unit after reviewing existing routinggraph (regional32MiB/64file limits), tiny native distance proof, owner plans/procedures and common pitfalls CP001/002/006/018/023/028/033/041. The new engineering command scripts/national/verify_routing.py verifies exact build/policy/recipe pins, complete graph-file bytes/hash/inventory and successful native exit before/after a readonly isolated512MiB/oneCPU native service. An independent public-source corpus must cover all4profiles and exact original way IDs, endpoint positions and authored distance bounds. Five distinct pure guard tests pass; four native samples pass in2.649s reusing the already-built832byte tiny graph. Wrong original-way and distance corpora are separately rejected by the actual native path in2.586s/2.568s. No graph or basemap is rebuilt for these checks; no private/source/country/production acceptance is claimed. Full exact-current537CI input hashes remain unchanged; current metadata75plan/recursive execution/contracts/doctor/repository/whitespace gates pass before the operator decision. Preflight/results/source snapshots: evidence/P04/national-routing/20261029T003143.088100Z/routing-qa-development.

Human then approved the concrete first inactive India routing attempt. Decision/approval hashes, exact command, stdout/stderr and runtime checkpoint are retained in evidence/P04/national-routing/20261029T003143.088100Z. The build started at00:55UTC on29October2026 and reached native way parsing. This is one running attempt, not a completed graph or accepted route service. Limits, active8810workspace/8830preview and all93original procedure states remain unchanged. No Java changes or completion-only lessons.


## 29 October 2026 — first country graph result and serial search native proof

The approved country attempt finished failed after1195.614s:4,893initial tiles/19,386,624nodes/48,571,048directededges were written, then enhancement segfaulted, nativeexit139. Cgrouppeak4GiB,101,978max events, zerooom/oom_kill. Exact instruction/root cause and any relationship to cap pressure remain unknown; no automatic native retry/resume or accepted graph exists. The native fixedimage lacks a debugger, and core dumps were disabled. Read-only size inventory finds no empty/short/link graph files; it does not establish complete native graph validity. Preserve all failed data and warning lineage. Actual full-source read-only sample preparation and a distinct pinned-format edge-target inspection are bounded diagnostics; independent geometry/access/coverage/production requirements remain unchanged. Detailed outcome: evidence/P04/national-routing/20261029T003143.088100Z/country-first-outcome.json.

Serial tiny native search first run evidence/P04/national-search-native/20261029T011620.487295Z/report.json retains a parent failure at an over-small16MiBrestore fixture bound, while worker import/seal,quota and actualimport-log cancellation passed. The two-source-row dump is18,109,542bytes, cgrouppeak382,611,456bytes, import27s; successful physical DB scratch is removed after native pg_restore-list and SHA verification, failed scratch stays. Restore guard now reuses existing regional256MiBsnapshotbound plus exact independent synthetic-source SHA and <=4rows, preventing a country input. No production worker budget changed. First selective restore lacked group20 at its dropped-capability root entry; the next revealed a reverse-POI-only test assumption and cross-UID signal denial. Preserve each native report and publicfixture response. The exact original line9001 and cafe1 both touch the authored point; P11W03 contract allows a nearby source feature and never certifies a reverse address. A finite two-feature source/name/coordinate oracle retains that requirement. Signal the process as its actualPGowner rather than addingKILLcapability. Final read-only restore evidence/P04/national-search-native/20261029T011853.842890Z/report.json passes in10.023s, distinct database systemID, original source/snapshot unchanged, node1forward/way9001reverse and actualquery-rolewrite denial. No import repeated during the selective corrections. Separate country search admission/resource proposal, original-source relevance, all93original procedures and production remain open.


## 29 October 2026 — bounded diagnosis and experimental native stage isolation

Preserve the original country enhancement139failure and all17.375GiBlogical output. Pinned primary3.9.1source was inspected: it supports end=build/start=enhance and writes/reads the required OSMData dictionaries only at the earlier stopping boundary. The original failed monolithic attempt has no certified resumable dictionary state and is never resumed or modified. Separate-process preparation/enhancement withoneCPUis implemented behind an explicit optional policy field. This is a pressure/state hypothesis, not a confirmed native crash fix. Scoped models/CLIs pass in5.106s; only the new split_successnativecase runs in11.305s and allgraphfileSHAs/manifestmatch the original tiny ordinary graph exactly, with four195mprofile routes still within independently authored190–201mbounds. Newrecipe/binary/policy/resources and concrete31GiBwork/8GiBreserve/90minproposal are prepared; retrydecision is missing and no countryretry starts. Currentfull13CIis running once after source/testimplementation freeze.

Read-only failedgraph diagnosis checks all4893headers/files,48,571,048directededge targets and19,386,624node edge/adminreferences; zeroinvalidreferences found in23.070s. It checks a particular dereference hypothesis and byteidentity, not full native semantics or the faultinginstruction. First target-only19.455sreport remains distinct. Four pure layout/reference tests use independent bitfields plus the existing832bytenative fixture; no graph reconstructed.

Source-only oracle attempt1hit250000retained-nodebound after116.040s. Reducing public samplewindowskeptthebound but attempt2exceeded240swall+5sgrace, without completing a corpus. Bothfailuresremain, with no nationalQApass. Sourceengineer now emits bounded atomic public progress and stops onceall4road/searchwindowsaresatisfied, still recheckingexactoriginalsourcehash andfileidentity. Twelve source/output/binarymodels pass in0.199s; thisfuturecodewasnotusedto relabelthefailednationalpasses. A later fullsource sample attempt needs a new recorded runtimepreflight/grace and remains sample-only.

Searchparentcancellation adds a distinct actualSIGTERMproof after nativeimportlogbarrier: exit130/interrupted, no newcontainersremain and every pre-existingcontainerID remains,9.821s. The runnerreconcilesonlyexactnewfixturepinswhenGo exitsbeforedefers; faileddataremain. ThisextendsRunSearchcontextcancellation ratherthanduplicatingit. Current evidence evidence/P04/national-search/20261029T010225.531074Z/parent-cancellation.json. Wholeunit/original93/productiongates remainunfinished; no completion-onlylessons or Java changes.


Final grouped shared CI `evidence/P03/ci-runs/20261029T012944.902160Z/report.json` passes all13gates; allcurrent542recordedinputhashesmatch. Retain selective actual tiny CLI telemetry failure/canonicalfixture-path retry (`stage-isolation-development/source-telemetry-models.json` and `source-telemetry-canonical-retry.json`); no product symlinkguard relaxed. The corrected originalsource sampler now has a fresh read-only600swall/30scleanupgrace preflight based on the observed240stimeout, oneparserworker andunchanged250000nodebound. Its result remains pending; no failed pass is promoted. Country native retry decision remains pending.


Source-sampler progress correction has an explicit source-only600second/oneparserworker/250000retained-node preflight at `evidence/P04/national-routing/20261029T003143.088100Z/source-oracle-progress-correction/preflight.json`. This replaces no native build approval and no earlier failed result. Exact source code/lock snapshots and raw command output remain beside it. The correction records progress and early termination; it does not claim a complete source scan from a satisfied sample corpus.


## 29 October 2026 — original-source sample lookup correction completed

The600second source callback pass reached240,434,517nodes before ways, then cancelled with finiteCANCELLED_OR_DEADLINE after605.774s; it retained atomic progress and partialpublicpointobservations. Preserve this additionalfailure. Code-owned native ID filters replace callbacks across every original node: four sealed-MVT tile lookups select only96candidateoriginalwayIDs, and independent raw PBF waytags/references plus789originalnodepositions create16public routingcases in19.546s, peak497,975,296bytes. Every expectedcoordinate/tag/distance/wayID is checked against originalPBF, not display/nativegraph geometry. Candidates selectedfromdisplay cannot detectdisplayomissions or establish geographic completeness; actualroutegraph andcanonicaldata are never derivedfromtiles. Preflight/twoindependent nativefiltermodelcases/current14methodpass:evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples. OriginalsourceSHA verifiedbefore/after; completecorpus/hashandoriginalexcerptsretained. No country graph/indexQAoradmission has passed.

For search, reuse15alreadyrecordedexactoriginalOSMpoint/name/positioncanaries, includingDelhi/Mumbai/Kolkata/Chennai. Their recordedsourcecanaryhash andall16priorQAinputhashes match; no PBF/display reparse. First reusecheck wronglyexpectedgenericpassedstatus; retained actualpassed_native_archive_semanticsstatusandcorrected metadata-onlyretry. This is a sourceexpectationpool, not an actualNominatimresult/relevance/reverseaddresspass. evidence/P04/national-search/20261029T010225.531074Z/reused-public-source-canaries/report.json. Current sharedGo/web13CIinputs remain unchanged; source engineeringextension runs itsaffected14methods without repeatingnativeworkers/browsers. Retryoperator decision stillmissing.


The final current-metadata check refused `scenario_coverage_report_source_hashes_current` after checkpoint metadata changed. Retain `indexed-source-samples/final-integrity/0.stdout` and first-failure.json. Rebuild only the derived scenario coverage index before the selective plan/guard/whitespace retry, following CP007; original scenarios/acceptance documents remain unchanged. No application/native regression is repeated for this metadata dependency.


## 29 October 2026 — directly approved country routing retry execution

Human directly approved the reviewed experimental retry: “I approve, try it, let me know the reseults”. Exact decision/UTC/source/policy/recipe/executable hashes and resource observations are retained in `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/operator-decision.json` and command/stdout/stderr beside it. Before launch, all binary/recipe/policy/currentowningsourcehashes matched,39.67GiBfreeand8,319,504,384DockerRAMbytes were observed, no othercountrybuilderwasrunning, bothmaps returned200 andthenewoutputdidnotexist. The same single4GiB/1CPU/31GiBmonitoredoutput/8GiBreserve/5400secondattempt began02:07UTCat `.tools/national/india-routing/20261029T-stage-isolated-attempt`. It uses native end=build/start=enhance inonecgroup/shareddeadline. Preserve the originalfailed139graph; no serving activation or production permission is inferred.

Reuse current13sharedCIgates,14sourceQAmodels, tiny11.305s split graph byteequivalence and existing16original-source routecases; source/recipe/executableinputs areunchanged. No baselinebuild/browser/nativefixture repeats. Read-only postbuildQA plan `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/post-build-qa-plan.json` verifies everyoutputgraphfile/pin before/after the existing16nativepublicsamples under512MiB/oneCPU. This is a four-city samplecheck, not complete India legality/coverage acceptance. Actual liveBengaluru269mroute remainsHTTP200 whilecountryworkruns; receipt `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/regional-live-baseline.json`. Common CP001/002/006/008/013/018/023/028/033/040/041 prevention retained. No completion-onlylesson is due.


## 29 October 2026 — approved country routing retry succeeded

The directly approved fresh split-process, single-worker attempt completed in 1,674.830 seconds under the reviewed 4 GiB / 1 CPU / 31 GiB monitored output / 8 GiB reserve / 90 minute limits. Native preparation took 1,227 seconds; fresh enhancement completed in 154 seconds, and the second native process finished enhancement/hierarchy/shortcuts/restrictions/validation/cleanup in 438 seconds. Native exit was zero, with zero OOM/oom_kill events; cgroup peak reached 4 GiB and max events were 145,652. The combined workaround succeeded in this attempt; the exact original crash cause remains unknown.

Output `.tools/national/india-routing/20261029T-stage-isolated-attempt` contains 5,595 graph files totaling 5,001,124,008 bytes, sorted manifest SHA-256 `cf26d427562112a1bf056ecf7ba5c5608c2848f6528d2881cd0ff9d5da07aa95`. The worker reverified the original 1,711,013,503-byte source and recipe before sealing. Complete graph/policy/recipe/file inventory hashes passed before and after an isolated 512 MiB / one CPU native QA session. All 16 short public-source route cases passed across Chennai, Delhi, Kolkata and Mumbai with auto, bicycle, pedestrian and truck. Actual distances were respectively 42, 63, 62 and 39 metres on the exact independently checked original way IDs. QA took 12.191 seconds; native QA memory peak was 420,589,568 bytes. Candidate selection bias and lack of complete India legality/long-distance/island/coverage acceptance remain explicit.

First failed output is preserved. Both map roots still return HTTP 200; the existing pinned regional route still returns 269 metres, and the workspace pin is unchanged. Owned build/QA containers are gone. Successful native temporary build data was cleaned by the engine; no failed evidence or other project data was deleted. Remaining source warnings include time-condition parsing, 33 ferry connections, and absent timezone/elevation/transit inputs. Admin/country overrides were excluded by the approved recipe, so no complete road-law/ETA or production claim is made. The built country graph remains inactive and workspace directions remain Bengaluru. No original scenario checkbox or acceptance count is promoted.

Exact command/decision/exit/resources, native logs, before/after pins and results are retained in `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/`. Reuse current 13 CI gates and 14 source engineering models at unchanged source hashes; no source/product code changed during this operator attempt. Final metadata/recorded-evidence checks follow after this outcome checkpoint. Whole-unit completion and lessons remain unfinished.


Final verification preflight: evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/final-record-checks/preflight.json. Source/product code is unchanged; verify the 542 CI inputs, 35 owning source pins and 14-model input closure, then reuse their passing reports. Run derived coverage before plan validation (CP007), full recursive recorded-evidence integrity (~150 seconds), contract/doctor/repository/whitespace checks. No repeated country build, source scan, native fixture or browser suite is needed. Check original accepted projections and all ledger rows remain unchanged; scope/counts remain as before.


Final record checks passed: evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/final-record-checks/report.json. All 542 shared CI inputs, 35 owning source hashes and the 14-model input closure match; original accepted projections and all ledger rows/counts are unchanged. Recursive accepted-evidence integrity passed in 82.844 seconds; coverage, plan, contracts, doctor, repository and whitespace gates passed. The retained reuse-wrapper schema failure was corrected to check the existing status receipt (CP-013), without rerunning native/product tests. Trial result remains an inactive graph with 16 passing short samples; full India serving/quality and original 93 procedures remain open.


## 29 October 2026 — local India routing workspace integration

The user directly requested finishing the next priority: connect the already built country graph to the local workspace. This authorizes the local development provider/composition only, without production publication or a new graph build. Read OG14/OG07/OG09 owning plans, checklists, validation and OG01 observed prerequisite lessons; apply CP001/002/006/007/013/018/023/027/028/033/040/041. Existing national graph, basemap/archive, source corpus and Bengaluru/search/postal data remain. Current preflight/source/proof snapshots: `evidence/P09/country-workspace/20261029T034527.204772Z/preflight.json`.

All30,101,478original OSM ways stream to a fixed-width sorted access-policy index (361,217,808bytes; SHA2569a0f10fe3e2aa88a1e48610d4c47f0c2a83b39ab0ff2c5c0c0ea16b8dd4c7382) in419.475s, peak130,383,872bytes. One worker,600second/512MiBoutput limits hold. SourceSHA is verified before/after. NativeTag callback first used the wrong property and a retained tiny fixture failed; corrected owning field k and independent binary mode/precedence/refusal tests pass. Completed-index receipt preservation is now explicit on repeated failed no-clobber attempts. This index is not a geography or road-law admission.

The Go country provider verifies every completed graph byte/manifest, source index ordering, original-source/QA/corpus bindings and serving configuration before startup; live checks retain file/directory identities. Each returned directed edge must exist in the original source index and pass the existing mode/private/conditional/destination guard. Current graph/profile/access pins identify a new immutable development set; regional data/search/postal pinning remains separate. Geographic bounds are an extract envelope and source-way membership, not complete reachable-country coverage. Native directions preserve existing geometry/metrics/walk/cancellation and source controls.

A separate768MiB/oneCPU/read-only loopback native provider runs at8832. First startup correctly refused because the build recipe has service_limits.status.allow_verbose=false; native tiles were present but the required has_tiles status was omitted. A separate serving configuration changes only that status field totrue, and Go requires semantic equality to the original recipe apart from that one flag. Original graph/recipe bytes remain. The retained first lifecycle/candidate failures are separate from the corrected native/candidate passes. No graph rebuild occurred.

The candidate at18810passed all16exact original four-city/four-profile route bounds and wayIDs plus six malformed/stale/unsupported/outside-extract contracts, and regional search. Live8810was then reloaded to that verified composition; Bengaluru native graph remains available for recovery. UI labels now distinguish India development routing from Bengaluru-only search/postal, with static ETA/no timezone/live traffic/complete legality acceptance.

Existing grouped focused Go race, directions/country models, web build and16source model checks pass. Canonical temporary-path refusal was retained and corrected only in the fixture. The first rendered journey retained an old1.29km regional golden while the country graph/recipe selected1.58km; do not promote that old-golden failure or copy the new observed total into it. For the country graph, check independently summed geodesic geometry under the declared local journey envelope and exact graph pin, while retaining the unchanged regional golden and16exact original four-cityway/metric oracles. Exact root browser failures and the native source comparison remain retained. A later country map reconstruction exceeded the generic7secondexpectation without network errors (all33recordedresponses200); use the existing45secondcountry-map readiness budget, preserving route/product deadlines. The initial selective CLI mistakenly let variadic --project consume the filename; corrected --project=chromium-desktop remains a separate pre-browser retry. Final browser/recovery/shared proof gates are recorded below when verified.

Coverage/reuse: extend the existing directions guard/capability and country/regional browser journeys; add only distinct binary-index/hash/path-identity checks. Reuse the exact completed graph/native QA, country archive/full decode and original corpus. No repeated source scan, graph build or unrelated native/browser suite. Full original93 and complete India legality/long-distance/island/quality/admin/timezone/production gates remain open; Java and automatic cleanup startup remain untouched/deferred.


The final source/index model inventory passes16methods including receipt-preserving no-clobber. The original country index remains bound to its exact executed producer snapshot, while newer parser-version/no-clobber guards are tiny-fixture verified without rescanning the source. The country Chromium selective journey passes32.402s. The first full matrix then found that the new wording “No live traffic or timezone database.” no longer met the existing truthful disclosure contract “No live traffic.”. Restore that exact sentence and separately disclose the missing timezone database; do not weaken its assertion. This is retained at `evidence/P13/regional-functional/20261029T040355.202226Z`. The combined release now names its India-routing/Bengaluru-data scope. Current full root matrix passes4/4 withzero skips/flakes; final subpath/native recovery/shared checks follow.


Final rendered matrix `evidence/P13/regional-functional/20261029T040627.554620Z/report.json` passes8/8cases (4root+4subpath,Chromium+Firefox), zero skips/flakes/automaticretries, in202.992seconds including subpath build/start. It includes actual India tiles, source-backed Mumbai39m route, country/regional display changes, style reconstruction, Bengaliuru search/postal/source details, ordinary route editing/stops, cancellation, failure/retry and exact immutable context.

Actual native country stop/recreate/start passes in12.024s (`evidence/P09/country-workspace/20261029T034527.204772Z/native-recovery/report.json`): no fresh context or route during the outage and no regional routing fallback; existing pinned search remains available; the same country pin, distance and directed walk recover without app reload or graph rebuild. Serving config writes now preserve identical bytes/mtime, so a native restart does not invalidate the sealed input identity. Native peak before stop426,078,208bytes (406.34MiB), all memory max/OOM counters zero under768MiB. Temporary18810verification app is retired; live8810andstandalone8830remain. Shared CI and final recorded-evidence preservation follow; full country legality/coverage and original93acceptance remain open.


## 29 October 2026 — user-observed Delhi–Bengaluru gap addressed

During integration the user correctly noted that PIN/place search and intercity routing did not yet match Bengaluru. Answered that search/postal stay regional and inspected their actual route failure. The composed route failed at the regional3-secondnativeheader/64KiBpayload/1000vertex limits. Direct native route is2148.085km,119,298bytes and16,788vertices. The first long-route probe then caused a confirmed768MiBOOM(exit137); preserve its Docker/native diagnostics and restore the owned provider. First local smoke/browser passes did not establish this long-route envelope and are not promoted.

Country-only limits now allow32,000vertices,2MiBnative/coordinator/client responses and18secondroute budget (12secondheader,22secondUI). Existing regional limits and coordinator2MiBmaximum remain unchanged. Long traces are verified in continuous100km/2000vertex chunks, with boundary-edge fragments merged before whole-leg source checks. Native re-clipping produced an observed one-microdegree/0.111metre endpoint rounding difference in two chunks. Permit at most one1e-6degreequantum and0.16m only at country chunk endpoints; every interior remains exact, and the original route geometry is unchanged. Independent boundary/overflow/default-regional/protobuf hard-rule tests pass. Source-denied edges may be retried under native hard exclusions at most3times/64edges; every returned path still passes the original-source postcondition. An unresolved/unknown/denied path never becomes a display route.

The earlier country index copied the regional any-conditional rule and incorrectly made hgv/motorcycle-only conditionals veto cars. Refine only all452flaggedways from the same originalPBF using nativeIDfilters; preserve the originalv1index and exactproducer. The source-backed mode relevance/override fixture preserves genericaccess:conditional and private/destination denial, adds relevant one-way and truck-size conditionals, and leaves unrelated motorbike/truck restrictions out of car decisions.408recordschange, in11.014s, output361,217,808bytes/SHAeae9fb58f789b8bcf805e41fd26efed795d0d471249f47bd8f31473ea9c3c23e. This is a source-policy correction, not acceptance of unknown time conditions or countryroadlaw.17source/indexmodels pass.

A separate serving-only memory correction lowers four reserved-label capacities to100,000 and enables clear_reserved_memory. Exact semantic comparison permits only those memory fields and verbose status; every graph/build/cost/access input remains unchanged. Runtime cap1536MiB/oneCPU, read-onlygraph, within the existing8GiBDockerVM. Source/access/long-route-budget semantics now identify a distinct profile gate.

The exact public-source Delhi stop(77.21561026,28.62951652) to Bengaluru road stop(77.5857517,12.9235041) passes the composed candidate:2,172,322metres,17,303geometryvertices,4,160source-checkededges,1.086s warm. The initially requested city-center coordinates still refuse rather than traversing source-denied roads; no route is forced. Native/current metadata and controls remain bounded. PIN/place search still has no national index and remains the next separate priority. The final existing browser journey now fills these stops through ordinary controls and requires the route summary plus visible route pixels; current root4/4passes with no skips/flakes. Final subpath/shared/evidence gates follow.

First sharedCI `evidence/P03/ci-runs/20261029T041051.540379Z` passed12of13commands but the unchanged areas abuse vertex/length=false request hit its5secondclientdeadline during the parallel all-package race run. Keep that failure; do not relax its request deadline or assertion. The final fresh CI usesGOMAXPROCS=2 to bound compiler/package concurrency after native/browser work, with the same gates/assertions. No unrelated feature source is changed.


Final current integration gates pass:13sharedCIcommands at `evidence/P03/ci-runs/20261029T044258.589079Z/report.json`; all8rendered root/subpathChromium/Firefoxcases at `evidence/P13/regional-functional/20261029T043748.723842Z/report.json` including an independently asserted visible2,172.32kmDelhi–Bengaluru route. Final liveAPI verifies16exactfour-citysourcecases, sixnegativecontracts andinterstate17,303vertices/4,160edges/2,295independently source-allowedways with geometric length consistency. Current memory-correctednative stop/recreate/start recovers the samepin/route withoutappreload; regional search remains available duringtheoutage. Exact currentresult `evidence/P09/country-workspace/20261029T034527.204772Z/result.json`. Historical source/proof preservation andfinalmetadata integrity follow onceafterallgroupedcodechanges. Original93/statuscounts/productionacceptance remain unchanged.


## 29October2026: user Bengaluru access-rejection feedback

Owning implementation preflight and exact pre-change snapshots: `/Users/parthureddy/Documents/MapsService.nosync/evidence/P09/route-access-feedback/20261029T061454.134052Z/preflight.json`. Applicable CP-001/002/006/018/023/040. Existing directed-path/private/unknown/allowed/protobuf guards were inspected before extending their owning test; the existing country rendered journey is extended, without a separate browser case. Exact user stops reproduce carNO_ROUTE; original OSM way401390113 carriesaccess=private/foot=private. Nearby public-road destination returns3,438m and is an explicit alternative, never an automatic replacement. Code preserves the access-refusal cause when source-denied-edge native replan returns442; direct disconnected coverage and native503 stay distinct. The UI gives public-stop guidance. Source/geometry/access rules and private-edge rejection remain unchanged. Affected model checks run first; heavy browser/sharedCI wait for the approved32GiBnational-search import to finish, per measured serial-heavy-job policy. No completed scenario or broader India/private-road authority is claimed.


29 October 2026 route feedback verification: after the separately running search import stopped at its quota, run the already extended original-country journey at root/subpath in Chromium/Firefox, followed by13sharedCIgates, serially. Exact coverage/reuse/runtime preflight is `evidence/P09/route-access-feedback/20261029T061454.134052Z/browser-regression-preflight.json`. Affected models and live API/assets already pass; rendered acceptance remains pending until this run completes.


First post-import lifecycle invocation was sandbox-refused at the existing ps ownership gate before stopping anything; the host-permitted selective invocation reloads successfully at `evidence/P13/regional-lifecycle/20261029T070417.460920Z`. Browser root then found the existing inherited6000msforwarder cutoff for a country route. Retain all failure artifacts at `evidence/P13/regional-functional/20261029T070430.819385Z`; CP040/018 correction gives only country graph forwarding25000ms, leaving actual18second native/22second UI deadlines/assertions unchanged. Selective failed/unexecuted browser root/subpath and shared CI follow without another app reload.


## 29 October 2026 — grouped source and rendered verification passed

Current source verification:8/8root/subpath Chromium/Firefox cases pass at `evidence/P13/regional-functional/20261029T070724.067619Z/report.json`;13/13sharedCIgates pass at `evidence/P03/ci-runs/20261029T071011.437916Z/report.json` with 558source hashes. Exact requested private-road destination is refused with the clear access message, requested inputs stay unchanged, and the explicitly chosen public destination renders a source-guarded route. Existing interstate, country/regional switching, postal/regional search and both URL bases remain covered. Retain the initial forwarding timeout, sandbox process/browser refusals and selective retries separately. No product deadline/assertion/source-access guard was relaxed. The optional country-search adapter stays inactive because no usable native index exists. Both full-country import quota failures remain; original350/507scoped acceptance and all93Maps procedures are unchanged. Final exact-history and plan/execution/contract/guard checks: `evidence/P04/national-search/20261029T050741.556393Z/final-current-checks/report.json` (pending at record creation).


## 29 October 2026 — route action availability and added-stop feedback

User screenshots and correction identified a disabled Calculate action, then an added stop without directions. Previous diagnostic proved a905mroute for the visible rounded pair, but explicitly checked availability first and therefore did not test the reported cold-control state. Owning preflight and pre-change snapshots: `evidence/P09/routing-entry-flow/20261029T082300.252635Z/preflight.json`. Applicable CP001/002/006/007/010/011/012/018/020/023/040; actual OG01 prerequisite lessons and existing country/regional/directions models were inspected. The previous implementation initialized caps=null and disabled Calculate until a separate manual request completed; editing cancels that pending request and could strand caps=null.

Implementation groups input validation before dependency work, automatic bounded capability discovery on Calculate, unchanged selected-mode/release/source validation, cancellation/stale guards,8secondinitial capability and22secondcountry route stages. Known unavailable modes still refuse. New stop creation focuses its longitude input and explains fill/pick/calculate; a blank intermediate stop cannot send a route request. Safe workflow failure diagnostics contain generated correlation, fixed stage/cause and duration only. Existing country journey is extended for cancelled capability discovery, automatic retry/calculation, explicit blank-stop refusal with no route request, and visible ordered three-stop/two-leg routing. Existing regional added-stop/cancellation/retry journey remains distinct. Initial four direction-input models and web compilation passed; full grouped selection is retained separately. No engine/data/native-build changes. Existing actual-source/nativegraph/profileQA is reused by unchanged hashes, not rerun.

Run affected shared map models, owned source reload, existing8root/subpath Chromium/Firefox cases and13CIgates serially, expected about300seconds. Final exact-history and metadata/contract integrity follow once after grouped source/docs changes. First failures remain separate; no original scenario, full India or production completion is claimed.


29October2026 CP001/018/023 multi-stop continuation: first browser run passed cold/edited capability and blank-stop assertions, then refused the arbitrary roundabout-centre intermediate point. A second point on the pinned prior905mroute also refused. Retain both, not a manufactured three-stop pass. Read-only native analysis found source-denied directed edges on BOTH legs; directionAccess returned at the first denied leg, spending successive attempts on later-leg discoveries. Collect denials from every verified leg before the SAME bounded retry, preserving all source checks, maximum3attempts/64deniededges/18secondcountrydeadline. The existing Go protocol guard is extended to require exact distinct IDs from two legs, and the actual ordered three-stop rendered case remains required. Evidence `evidence/P09/routing-entry-flow/20261029T082300.252635Z/three-stop-native-diagnosis/report.json`. Fixture point origin is disclosed separately from original-source authority.


**29October2026 CP018/040 rendered wait recurrence:** retain `evidence/P13/regional-functional/20261029T083634.224140Z`: root4pass; subpathChromium2pass; Firefox country case observes the successful three-stopHTTP200near6931ms, then its generic7000msinstructions assertion ends before browser projection. The app still allowed its declared22000mscountrybudget. Wait for Directions ready under that existing stage deadline before inspecting Leg2; no product timeout or assertions/source guards change. Exact trace timings and final matrix/runtime decision are in `evidence/P09/routing-entry-flow/20261029T082300.252635Z/resume-after-interruptions-preflight.json`. Desktop interruptions stopped8810; restore the exact owned app/native resources and verify after startup without rebuilding country data.


## 29 October 2026 — routing entry and ordered-stop verification complete

All 8 current root/subpath Chromium/Firefox cases pass at `evidence/P13/regional-functional/20261029T084432.797831Z/report.json`. This includes cold Calculate, interrupted manual capability discovery followed by automatic discovery, focused added-stop input, blank-stop no-request refusal, exact ordered three-stop/two-leg routing and visible pixels. The 905 m three-stop fixture middle point is explicitly chosen on the earlier route; it is not the user's unknown added point or independent canonical source authority. Source/graph identity, private-access refusal, interstate, overlay/style recovery and regional postal/search behavior remain asserted.

All 13 shared CI gates pass at `evidence/P03/ci-runs/20261029T084724.717463Z/report.json` with 558 current source hashes. The changed multi-leg source-access adapter also passes the reused original-source 16 four-mode route cases, 6 negative contracts, interstate geometry/allowed-way checks and regional-search read at `evidence/P09/country-workspace-http/20261029T084926.349995Z/report.json`. No graph/native data is rebuilt; no resource/road-access policy/deadline relaxed. Existing 29 map models and focused Go race passes are retained separately. Preserve all first failures, successful narrower diagnostics and selective retries. The desktop restart left8810unavailable; exact owned reload restored the application and7existing native containers remained running.

The identified implementation bugs are corrected. Reproduction of the exact user's additional point remains optional pending its coordinates/message; do not claim the fixture equals that point. Final history/plan/execution/contracts/guard closure is linked at `evidence/P09/routing-entry-flow/20261029T082300.252635Z/final-integrity/report.json` (pending at record creation). Original 350/507 scoped acceptance and all93Maps procedure statuses remain unchanged; full source/legal/coverage/production gates remain open.


## 29 October 2026 — automate reported route/release failures

The user required repeatable regression and E2E coverage for reported issues.
Read the owning plan/checklist/validation and current source/coverage before
changes. Applicable CP-001/002/006/009/014/018/023/033/034 prevention is recorded
in `evidence/P09/route-recovery-automation/20261029T093428.015249Z/preflight.json`.
Existing source16/four-mode, actual native outage/restart, release-client pin and
regional/country browser suites were inspected; no duplicate native build/fixture.

A new directions-adapter regression first reproduces raw RELEASE_UNAVAILABLE
escaping before the JSON error mapper. Translate known typed release failures
into readable unavailable/reload/mismatch guidance, retaining cancellation and
the existing ReleaseClient pin/recovery behavior. The12affected adapter/release
methods pass. Extend the existing country journey with Delhi–Kanyakumari route
pixels and resource/endpoint bounds, the exact user-private-origin refusal with
unchanged inputs, and an injected HTTP503 followed by a real same-pin route.
Original OSM ways1095879532/1313226339 both have access=private/highway=service;
the read-only native candidate and original-ID-filtered tag proof live in the
cleanup review's user-route directory. This is no guarantee for arbitrary pairs.

The initial browser run exposed a hidden MAPS_COUNTRY_ROUTING flag dependency.
Derive routing expectations from the exact current runtime config, record its
hash and refuse drift. Existing browser-inventory foundation tests now include
that distinct helper contract;4methods pass. Discovery and execution share the
new optional grep/project selection, retaining inventory/no-skip/no-retry checks.
A later functional journey still expected the obsolete raw code; update only
that expectation. Preserve both first browser failures and selectively rerun only
failed/unexecuted cells. Never promote the whole failed parent for its one passing
Chromium/country cell. Exact-current reuse is separately hash-bound.

Shared CI previously omitted the existing browser models. Add all8existing Node
test files serially as a required14th gate and include their source hashes and
the runner imported by the foundation regression. Hosted foundation workflow
already calls this same command; no hosted workflow was dispatched in this chat.
Country data/browser and native suites remain reusable local automation with
separate actual-source/operator/Java/device/production acceptance. Verification
results follow in this record after the grouped source changes settle.

The existing serial Maps93 campaign now includes the same country-workspace E2E
command in its default selection. This is a suite-wiring change, not a new
fixture or full-campaign pass; keep its archive/data/resource preflight. Explicit
CLI selection/help and Python syntax pass. Future full campaigns incur the
measured country-browser runtime; this session reuses the current selected cells.

Final affected verification passes:8unique browser cells across Chromium/Firefox
and root/subpath, with zero skips/automatic retries. Seven cells newly pass; one
exact-current Chromium/country pass is retained from a failed parent, whose
functional failure remains failed. Shared14-gate local CI passes, including30Node
model methods and14foundation methods. All declared CI inputs rehash current.
Exact results, first failures, selective commands and reuse:
`evidence/P09/route-recovery-automation/20261029T093428.015249Z/completion-summary.json`.
Country graph/archive/source-policy bytes remain reused unchanged. Original
scenario outcomes and350/507scoped counts remain unchanged; full original/Java/
source/geography/device/operator/production gates are not advanced. Final history
and metadata integrity follow separately.

Historical exact-byte preservation passes414supported proofs;1old documentation input is rebound to its retained bytes, with all original scenario outcomes unchanged. Actual audit runtime722.879s; no historical application test was replayed. Final required metadata/plan report: `evidence/P09/route-recovery-automation/20261029T093428.015249Z/final-metadata-checks/report.json`.


## Original18 procedure checkpoint — 30 October 2026

Targets owned here: **P09-T027, P09-T029**. Reviewed full original preconditions/steps/assertions and exact dependencies against current source and existing suites. Selected Go routing profile exposes static_model and departure_time=false; timed restriction fixture, explicit-offset contract/native validation and before/at/after assertions remain agent implementation. Unsupported semantics are truthfully refused, not a full pass.; Current public native quota/privacy checks do not cover the original editor ingress paths. Complete identity-derived editor quota/log/trace/metric validation follows the explicitly scheduled Java/gateway integration.

Applicable shared pitfalls: CP-001/002/005/006/007/009/018/023/033/037; source roles and original procedures stay unchanged. Coverage/runtime preflight, first failures, exact commands/hashes, host resource snapshot and remaining criteria are retained in `evidence/acceptance/next18/20261030T040914.109098Z`. Heavy suites remain serial. Current measured host pressure (load above150 and approximately13GiBswap at the first snapshot;16GiBphysicalRAM) stopped further heavy execution; it is an environment observation, not proven causation for the earlier native readiness refusal. The cancelled fixture removed only exact owned resources and preserved all7pre-existingcontainers. No new original acceptance pass, whole-unit completion or lessons file is claimed.


## 30 October 2026 — original18 continuation, temporal boundary preflight

User requested continuing and finishing the same13unfinished originals. Read owning plan/checklist/validation, exact P09-W02/W04 dependencies, OG01 lessons and CP-001/002/005/006/007/009/016/018/023/029/033/037/040. Resume preflight and exact before-edit snapshots: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z`. Extend the existing90case native profile fixture and strict HTTP assertion family; preserve static public time capability=false. Add an independent authored conditional road and tiny synthetic Asia/Kolkata polygon through the pinned engine's actual SQLite/SpatiaLite loader, recording build-versus-serve config and zone hashes. Two native host timezones check literal before/at/after start/end oracles; three Go local zones check every explicit/ambiguous/absent time refusal before native work and actual omitted-time static computation context. This is the missing selected-engine prerequisite and current frozen unsupported public boundary, not public temporal activation or source admission. Existing ordinary profile/coverage/recovery assertions remain. One serial fixture expected2–4min, maximum two512MiBengines+768MiBDB+256MiBtest; no world timezone download. Shared CI follows grouped current work.


## Original18 complete procedure review — 30 October 2026

P09-T027 now passes: Complete declared local departure-time boundary under the frozen static-only public contract: actual selected Valhalla3.9.1 conditional through-road fixture with real embedded synthetic Asia/Kolkata timezone, six before/at/after start/end source-derived geometry oracles under UTC/Honolulu engine hosts. Actual first-party HTTPS rejects every supplied explicit/ambiguous/invalid/native time field before native work under three Go timezones, omitted departure stays static and exposes graph/profile/computation UTC context. Exact current owning Linuxarm64 test executable matches the executed proof;90existinglegality/192HTTPS and14CIgates pass. Public time-dependent routing remains unavailable, as original expected assertion permits; no source/India/Java/deployed/production claim. Exact criteria/hash review: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z/reviews/P09-T027.json`; canonical: `evidence/P09/P09-T027/manifest.json`. All first failures remain retained; no unique assertion, public time/capability/source/production gate was weakened. SharedCI14/14: `evidence/P03/ci-runs/20261030T070120.534035Z/report.json`. Current count365/507scoped,26/168deliverycomplete,142unfinished=78Maps+61Java+3language. The original18batch has7complete/11unfinished. CP-001/002/005/006/007/009/016/018/023/029/033/037/040; no whole-unit completion or completion-only lessons file is due.


## Resumed source review / actual bounded DEM — 2 November2026

Targets owned here: P09-T030. User explicitly resumed source reviews;
identity/gateway work and long validation remain deferred. Current source-role
selection, original data and first failures are retained.

Still unfinished: P09-T030 — At least200independently reviewed actual India legality/coverage cases across the original strata and admitted source/graph context are absent. Existing90synthetic profile cases and sparse country canaries cannot substitute..

Actual source/quality review, exact commands/tool/input/artifact hashes and
complete criterion reviews: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z`. CP-001/002/005/006/007/009/012/018/023/033/040/042/043 apply. Existing fixture/oracles were
extended, not weakened; no alternate postal parse, duplicate upload, national
build or source-manifest production promotion occurred. Shared14CIgates are an
exact-current composite:73passingracepackages before the retained120stimeout,
only unfinishedreleasepool rerun, then four remaininggates.74testpackages and
20no-default-testpackages accounted. All first failures remain distinct.

Full work-package/unit/dependency/source/operator/identity/production gates stay
open. Do not create completion-only lessons before full unit acceptance.


## 3 November2026 — actual India corpus and tooling inventory

Read the current plan/checklist, source corpus generator and native checker.
Retained country sample corpus has16profile cases over4simple metro corridors;
independently reviewed India acceptance cases remain0. The checker explicitly
accepts4..16public_source_samples, so it is not a200case legality/resource harness.
Preserve that engineering scope; adapt the proper original-product workload path
when admitted source/graph, reviewer/source-backed expectations and adopted budget
inputs exist. Missing inputs are recorded at `evidence/acceptance/source-rights/20261102T233645.795471Z/missing-original-evidence.json`.
No200case or native/resource pass is claimed. Existing90synthetic legality cases
and country canaries are reused with their exact limitations; no fresh source
parse/build or redundant native run. CP-002/006/018/023/033/037 apply. P09-T030 and
all original short/long/dense/unreachable measurements remain unfinished; the
separate user-deferred long rated/load/soak stage stays at the end.


## 3 November2026 — guarded reviewed-corpus path implemented; originals unfinished

`scripts/national/reviewed_routes.py` now accepts a separate200–400case reviewed
corpus with exact source/graph/review/reference/budget pins, all6strata,4profiles
and4workloads. The P00 actual-source admission contract is retained; production
activation is never required or performed. The legacy4–16canary contract remains
unchanged. Safe native diagnostics distinguish HTTP400/integer442 from other
errors, retain timing/error populations and expose engine queue depth as unknown.
No source/display/whole-path coverage or legal oracle is inferred from way IDs.
Usage and exact input fields: `docs/testing/REVIEWED-INDIA-ROUTES.md`.

Seven distinct reviewed-input/response/cleanup contract tests and five existing
routing-QA regressions pass. One real four-profile Chennai source-canary execution
passes with the existing pinned graph/image, network none, readonly input,
1CPU/512MiB: native elapsed0.460s, cgroup peak200,937,472bytes; complete host review
19.98s. Its owned container was removed. Exact native program/data/image/graph
are reused after host-only diagnostic/cleanup refinements; exact executed host
bytes are archived and current pure guards verified. Proof: `evidence/acceptance/postal-routing/20261103T002038.928207Z/engineering-review.json`.

Coverage/reuse preflight: existing source/graph identity and16case QA methods were
read before creating the distinct reviewed-input contract. No graph build/import,
postal reparse, native/browser suite expansion or deferred long workload occurred.
Initial test discovery unintentionally included imported18source-intake methods;
all24passed, then the helper import was made a module to restore the intended
selection. First selection/tail and corrected runs remain. CP-002/006/018/023/033/
037 apply. No completion-only lessons file is created.

**P09-T030 remains unfinished.** The planned actual independent corpus/source
admission is absent; this tool cannot create reviewer judgments or certify full
first-party coverage/server queues. Missing corpus and attempted legacy promotion
are refused before native execution. Original workload/hardware/resource gates
stay explicit. No additional original passed:404/507scoped,65/168delivery,39Maps
remaining; original nine-target batch remains7passed/2unfinished.


## 3 November2026 — eight new agent-created source routing examples verified

User requested a few agent-created examples. `create_source_route_examples.py`
freezes8new source-derived cases before native execution, using retained original
way/node/tag excerpts and GeographicLib WGS84 expectations, without reading
candidate routing results. Four source corridors (Chennai/Delhi/Kolkata/Mumbai)
cover car/truck/bicycle/pedestrian with reverse-direction and shorter interior
segments. Native paths retain every expected source way and both endpoints;
maximum coordinate-relative endpoint discrepancy0.082742m. This is not a ground
accuracy or current road-law claim; absent source restriction tags do not certify
real-world access. These are8starter examples, not a200case/full-strata review.

Fresh8case native run passes under readonly/network-none/1CPU/512MiB using the
existing pinned graph/image; peak459,489,280bytes, native0.454seconds/whole host
13.996seconds. Owned engine removed. The reusable client now emits safe endpoint
error distances, so reverse cases cannot pass merely because swapped endpoints
are both within a coarse50m radius; the source-example review independently
requires<=2m. Seven current contract tests pass. No new graph/import, repeated
source parse, browser/long run, Java identity/gateway change or publication.

Resource: `HumanResponsibility/resources/source-derived-route-examples-2026-11-03.json`.
Evidence `evidence/acceptance/source-reference-math/20261103T005959.348378Z/route-example-review.json` and readable `evidence/acceptance/source-reference-math/20261103T005959.348378Z/RESULTS.md`.
CP-002/006/018/023/033/037 apply. P09-T030 remains unfinished: expand/review actual
cases over all original strata/legality/coverage outcomes to at least200 and
complete admitted-source/product coverage/queue/workload/resource assertions.
Agent owns case preparation; the user is not required to invent route examples.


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


## 3 November2026 — independent nine prerequisite review

Original targets: P09-T030. No original closed;405/507scoped,66/168delivery,38Maps remain. Reuse216short source-reference requests on54roads/sixwindows/fourprofiles. Full admitted-source/legality/coverage and long/dense/unreachable/engine-queue acceptance remain. No user-authored examples requested and no unchanged native run repeated.

Evidence: `evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md`, per-original `reviews/`, `requirement-feature-audit.json`, `publisher-recheck.json` and `user-order-decision.json`. Before-record snapshots retain exact previous bytes. CP-001/002/006/007/009/018/023/033/037 apply. Coverage review reuses existing source/native/browser/contract suites; no new test or repeated heavy fixture is justified for this record-only work. Current short checks are in `final-checks.json`. IdentityService/ApiGateway/shared-auth code/config/services, source uploads, active releases and original procedures remain unchanged. Whole-unit acceptance and completion-only lessons remain pending.


## 3 November2026 — complete source-segment geometry verification

Review of the existing reviewed-route/native code found that same-way IDs, total
length and correct endpoints did not check an interior excursion or reversal.
Extended the existing source-reference loader/client and test class rather than
adding a service, duplicate corpus or fixture. Source segments/node IDs/fractions
are now pinned before native execution. Full decoded geometry, directed progress
and endpoints use a fixed2mshort-interval projection tolerance; every child row
must include finite bounded source metrics before the parent accepts it. New
failures retain safe operation/stage/run/case/elapsed/error classification only.

Test-first missing-hook failures are retained, followed by12passing reviewed-route
and5legacy methods. Distinct negative controls cover a same-way interior detour,
backtrack, interval escape, moved endpoint, nonfinite/boolean/malformed geometry,
unpinned/changed source references and omitted/invalid child metrics. Two actual
216case native runs pass; the first preceded the parent metrics requirement and
remains separate. Final worst source/endpoint displacement is 0.109403505m;
backtrack 0.053190794m; native peak456900608bytes
under512MiB/1CPU/networknone. Owned fixtures are removed. Exact first-run source
was recovered only after byte-for-byte SHA256agreement with its recorded input.

Preflight/coverage/reuse and full commands: `evidence/acceptance/independent-nine/20261103T031832.046807Z/preflight.json`,
`native-final-command.json`, `source-interior-review.json` and `shared-reuse.json`.
All675inputs/26artifacts of the retained14shared gates remain exact-current;
unchanged Go/browser/shared suites were not rerun. Existing source records and
graph are reused, with no country PBF reparse/build. CP-001/002/005/006/018/023/028/030/033/037apply.

Original P09-T030 remains unfinished for source admission, independent full
legality/coverage, long/dense/unreachable workloads, engine/server queue and
original resource acceptance. Long validation stays deferred by the user's
current reply. No original closed;405/507scoped,66/168delivery,38Maps remain.
No identity/gateway, release, source admission or production change; whole unit
and completion-only lessons remain pending.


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


## Targeted E2E coverage review — 3 November2026

User requested verifying existing E2E and adding only necessary cases. Read actual
Directions, regional/country, workflow and live release browser bodies/configs,
shared fixtures and CP-018/AUTOMATION before selecting checks. TypeScript check
passes; actual Playwright discovery succeeds:12directions journeys/60projectcells,
2default regional journeys/4cells,13workflow journeys/65cells and2default live
release journeys/10registered cells. Registration is not execution or a pass;
source/outage/skew variants retain their explicit fixture/skip conditions.

P09-T030 added no browser E2E. Its new queue assertions extend the existing Go
protocol/cancellation test and use an actual engine probe. The240source checks
remain source/native evidence. Existing rendered calculation/alternative/stop/
cancel/stale/error/recovery journeys already cover the relevant user behavior;
no distinct browser gap was found for this change and no duplicate test added.
No browser fixtures,240case rerun or acceptance-count change. Current audited
inventory, behavior mapping, input hashes and limitations: `evidence/P09/e2e-coverage-review/20261103T114817.243213Z/report.json`.


## Route-save/admission Maps slice — 3 November 2026

Implemented Maps-only heavy-operation admission using trusted in-process access.Identity and existing Controls. Canonical route aliases share budgets; seven operations remain independent. Network checks precede authority resolution; anonymous and issuer/subject namespaces remain separate. Resolver concurrency/deadline handling, no error-to-anonymous fallback, bounded buckets and privacy-safe diagnostics are verified. Existing body/current ACL/native worker gates remain authoritative. Actual Java mounting, adopted ingress policy and full native/scoped quota acceptance remain pending.

Read owning plan/checklist/validation and actual retained prerequisite records;
CP-001/002/006/007/017/018/022/023/033/037/042/044 apply. Coverage/runtime selection
and reuse review: `evidence/acceptance/save-admission/20261103T135708.239102Z/coverage-runtime-preflight.json`. Existing control,
worker, domain and receipt assertions are reused rather than replaced. The new
admission test boundary and pending-write transition cases are distinct. One
heavy browser fixture ran at a time; no full load, country build or P13 timing
retry was launched.

Final checks:102 browser cells (17 contracts,3 pinned browsers,2 paths),68 Go
race methods (8 admission,51 HTTP,9 routing),67 client models and shared short
gates pass. Initial empty-query guard failure and premature-release browser
fixture failure remain separate from selective/current passes. Exact source
hashes, inert snapshots, cleanups and remaining original assertions are in
`evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md`. Originaldelta0;407/507scoped,68/168delivery,36Mapsremain.
Original procedures and whole-unit status remain unfinished. No completion-only
lessons file, new human input request, production rating or Java change is due.

## National graph rebuilt for Valhalla 3.9.3 and served on staging — 6 December 2026

The 4 December engine decision ("do what's needed for production ready application": Valhalla 3.9.3, national routing
graph rebuilt for it) was carried out after the user's go-ahead in chat on 6 December ("proceed"; then "I approve you to
do the needful", which also approved deleting the superseded local build first). Staging had been serving the
29 October 3.9.1 graph with the 3.9.3 engine since the 5 December image swap (CP-098).

- Approval for the changed policy (`c7da663c…`, engine image `valhalla:3.9.3@sha256:d9b50084…`; limits unchanged: 4 GiB,
  1 CPU, 31 GiB output, 8 GiB reserve, 5400 s) recorded in OG06 `HumanResponsibility/resources/
  national-routing.local.stage-isolated.valhalla-3.9.3.approval.json`. Worker built from current source
  (`.tools/national/india-routing/maps-national-routing-20261206`, sha256 `55ceeb61…`; package tests passed).
- Freed before the build: the 29 October graph tiles (4.7 GB) and the failed first attempt's tiles (986 MB). Their
  build, exit, memory and failure records stay in place.
- Build: same admitted source `ac4a79b5…` and recipe `c43abc1f…`; exit 0 in 2173 s; 5,595 files, 5,001,123,944 bytes;
  manifest `b6c7b698…`; build.json `179f1262…`. Output `.tools/national/india-routing/20261206T-valhalla-3.9.3`.
- Route QA (`verify_routing.py`, same 16-case corpus `563272b1…`): passed, all 16 cases, 17 s, peak 414,404,608 bytes.
  Report sha256 `e098bb0d…`.
- Staging: `national_services.py prepare` then `push` (5,604 files, 5,002,024,999 bytes, every hash verified on the VM);
  `ship.py --skip-publish` deployed it (76/76 checks, `evidence/deploy/oracle-staging/stack/20261206T093430Z-deploy.json`).
- `national_services_check.py`: first run failed `place_search` and `release_headers` from one 504 on a single place
  query (`20261206T093807Z-check.json`), consistent with the restarted search warming up (not proven). The same query
  then answered 200 in about 0.4 s three times; the rerun passed all 17 checks (`20261206T094117Z-check.json`), the
  interstate route exactly the recorded 2,172,322 m.
- Consumers moved to the new build: `config/deploy/national-services.json`, `scripts/national/serve_routing.py`, and
  the manifest asserted by `tests/e2e/regional/route-oracle.ts`. Evidence: `evidence/P04/national-routing/20261206-valhalla-3.9.3/`.

This does not establish nationwide legality, coverage or route quality beyond the 16 public samples and the interstate route.
