# Inactive routing profile validation

`routinggraph.Lease.ValidateProfileCorpus` executes an operator-owned,
self-authored corpus against one supervised immutable Valhalla graph. Each
profile needs one-way, turn, flyover, carriageway, access, mode-access and ferry
strata; truck additionally needs all twelve dimension-boundary cases and bicycle
needs dismount coverage. Duplicate IDs, missing strata, unsupported options,
wrong mode, changed graph, malformed output or failed expectations cannot create
a `ProfileGate`. Nothing accepts a corpus or gate through HTTP.

The gate identifies the graph, corpus, candidate option fingerprints and observed
paths, excluding computation timestamps. Its construction is engineering
validation, not data admission, certification of Indian roads or a safety promise.
Original OSM XML, P01 acquisition manifest/object, minimal graph-adapter manifest,
PBF, build configuration, native graph, independent expected directed-way walks,
raw requests/responses and failures are retained. Existing graph bundles and
source originals are preserved.

`routing.ProfileCandidateHandler(pool, coverage, gate)` is a separate in-process
candidate composition. Its capabilities advertise car, truck, bicycle and
pedestrian only with a completed matching gate, available graph and available
coverage query dependency. All responses identify the synthetic inactive scope;
`production_admitted=false` remains required. Motorcycle and transit remain
unavailable. The mounted `cmd/maps-routing`, product OpenAPI and browser types
are unchanged. Route-panel integration is W05.

The calculation path composes all W03 input/snap/full-path coverage checks and
returns graph, coverage, gate and effective profile identities. Optional
`graph_release`, `coverage_snapshot`, `profile_gate` and `profile_release` reject
stale context. Every vehicle/ferry option participates in profile identity;
changing computation time does not change route identity. The separate schema is
`contracts/openapi/routing-profile-candidate-v1.json`.

## Frozen candidate controls

| Mode | Native costing | Native maneuver modes/types | Controls |
|---|---|---|---|
| car | auto | drive/car | Fixed static native options; optional hard ferry exclusion |
| truck | truck | drive/truck | Four required SI vehicle fields and optional hard ferry exclusion |
| bicycle | bicycle | bicycle/hybrid; pedestrian/foot for dismount sections | Fixed hybrid bicycle; explicit per-maneuver modes retained |
| pedestrian | pedestrian | pedestrian/foot | Fixed foot profile and optional hard ferry exclusion |

Only `exclude_ferries` is exposed as a boolean native exclusion. `use_ferry=0`
is not advertised as a prohibition. The frozen options explicitly retain access,
one-way and restriction checks, select native static costing, disable
live traffic speed masks, and use a bounded native private-access penalty.
Arbitrary native options, preferences, hazmat/axles, motorcycle, traffic/transit,
departure time and timezone-dependent routing remain unavailable. Unknown,
aliased, null or incomplete controls fail before native work.

Truck requires `height_m` (0.1–10), `width_m` (0.1–5), `length_m` (0.1–30), and
`weight_kg` (100–100000), inclusive and finite. Other modes cannot provide a
vehicle. Metres pass explicitly; kilograms convert to native metric tonnes.
Only exact 0.01 m dimension steps and 10 kg weight steps are accepted, including inspection of the original JSON number before float parsing can erase a tiny excess. Finer precision is rejected. No engine defaults can silently substitute a vehicle. The authored corpus checks
height 3 m, width 2.5 m, length 8 m and weight 10000 kg at below/equal/above
(0.01 m or 10 kg). The pinned engine's comparison accepts equality and avoids
the restricted edge above the limit. Public parser bounds additionally have
adjacent float/NaN/Infinity units; unsupported dimensions stay rejected.

The [pinned truck source](https://github.com/valhalla/valhalla/blob/3.9.1/src/sif/truckcost.cc)
defines native units and comparisons. The
[base costing parser](https://github.com/valhalla/valhalla/blob/3.9.1/src/sif/dynamiccost.cc)
defines the exclusion and bounded options. Native clamp warning 500 is rejected;
a supplied option must not silently become a different profile.

## Access and path postconditions

A native penalty does not prove permission to use a road. After native routing,
the adapter follows each returned leg with bounded `edge_walk` on the same pinned
graph/profile and compares the entire original geometry. It checks the traversed
way IDs against the hash-verified retained source XML. Effective `access`, mode
access and conditional-tag policy remain separate from descriptive metadata.
Private/no-access and unsupported conditional traversal is rejected. Destination
access is allowed only when that restricted traversal is the first or last directed edge
of a leg; ordinary through traversal is rejected. Private destinations are not
implicitly authorised. This conservative policy can refuse a native result even
when a legal alternative exists; it does not search again under a soft preference
or manufacture a disconnected result.

`ROUTE_ACCESS_REJECTED` is an explicit 422 state. It stays separate from genuine
native HTTP400/code442 `NO_ROUTE`, `OUT_OF_COVERAGE`, unavailable dependencies,
stale context and malformed engine data. The initial corpus exposed bicycle and
pedestrian native private/destination through routes; these remain preserved as
failed evidence. The corrected candidate rejects those paths before success.

The [pinned JSON trace serializer](https://github.com/valhalla/valhalla/blob/3.9.1/src/tyr/trace_serializer.cc)
emits directed IDs, ways, direction and shape ranges. IDs are decoded losslessly
as JSON integers and returned as decimal strings. An exact-node edge walk can
append an outgoing edge with zero geometric traversal. The adapter removes only
consecutive identical coordinates and zero-traversal fragments when comparing
with the returned path. Any actual shape difference, discontinuity, wrong mode,
missing ID or range fails. There is no `map_snap` fallback. This engineering
edge walk does not claim protobuf fractional precision, durable road binding or
full matching acceptance; the P02 protobuf work remains separate.

Bicycle dismount maneuvers preserve native pedestrian/foot transitions and their
metrics in `maneuver_modes`, aligned with each leg's maneuvers. They are not
silently relabelled as cycling. Native instructions can say “Continue” for that
section; W05 must render its explicit walking-bike state from the retained mode.
Geometry and SI metric validation reuse W02 after independently checking native
mode/type and normalizing only the shared internal parser DTO.

## Reproducible validation

```sh
python3 scripts/routingprofiles/probe.py
python3 scripts/routingprofiles/regressions.py
```

The runner uses a new tiny acquired XML/graph, a labelled internal network and
owned database volume, capped arm64 Valhalla and a pinned amd64-emulated PostGIS.
It stages its explicit product coverage through the existing P04 adapter and
uses the spatial read role for runtime checks. Its TLS API requests are native
integration evidence, not rendered browser journeys. Coverage includes the
synthetic water span so a real ferry route can be tested with and without hard
exclusion. No land-only mask silently admits water or changes political display.

First failures and scoped retries are immutable and separate. Current acceptance
also requires the ordinary race/CI suite, lifecycle and packaging checks and
unchanged predecessor evidence verification. One cancellation test uses context
and handler-completion barriers with an exhausted owned connection pool; it
proves propagated connection cancellation and recovered candidate capacity,
not arbitrary native CPU preemption. Closing the coverage client disables
capabilities; W03's separate real database stop/restart evidence retains its scope.

The synthetic corpus cannot establish actual India data rights/coverage,
source completeness, all vehicle restrictions, reviewed India route-corpus
acceptance, physical-device behavior or production readiness. Departure/conditional
routing, exact fractional edge/matching integration and full original scenario
assertions remain explicit later gates. No browser or active release changes.
