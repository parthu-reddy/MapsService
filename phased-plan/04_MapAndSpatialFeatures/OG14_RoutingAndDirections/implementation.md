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
