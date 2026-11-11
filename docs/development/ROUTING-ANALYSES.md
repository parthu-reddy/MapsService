# Bounded routing analysis candidate

P12-W03 / OG17 owns this bounded Go API/domain composition. Product commands keep
these routes closed by default. The explicit synthetic local configuration now
mounts them in maps-graph; see the opt-in composition below. `AnalysisCandidateHandler` accepts operator-owned
immutable coverage, the P09-W04 profile certificate, optional synthetic DEM and
five separately supervised graph pools: ordinary routing plus matrix, isochrone,
matching and stop ordering. Construction rejects shared endpoints or graph skew;
endpoint aliases still require operator process supervision. No anonymous writes,
account roles, national builds, traffic/transit or supplemental features are added.

Run the reusable proof with:

```sh
python3 scripts/analyses/unit.py
python3 scripts/analyses/probe.py
```

The probe builds a new tiny owned graph, runs the 90-case prerequisite profile
corpus, stages two acquired synthetic coverage snapshots in disposable PostGIS,
and exercises actual first-party TLS JSON APIs. One snapshot has a hole across a
path whose endpoints remain covered. Raw native requests/responses, API captures,
commands, binaries, source/config/graph hashes, limits and failures are retained.
Each engine process has its own CPU/memory cap and the fixture owns its cleanup.
The original host-bind distinct 25×25 observation took 16.4 s against the 20 s
engineering deadline. The later shared read-only Linux volume configuration
measured 1.69 s; that tiny-fixture observation does not establish rated capacity.
The isolated native probe does not claim a rendered analysis UI or physical-device journey.
The separate actual-Java local browser proof is recorded in the integration packet.

| API under `/api/v1/routes/` | Inputs and semantics | Per-request budget |
|---|---|---|
| `matrix` | 1–25 ordered sources and 1–25 ordered targets, SI metres/seconds, directed static guarded route costs | 20 s; 625 cells |
| `optimise` | 2–10 stop occurrences, exact Held–Karp minimum over the returned additive directed static duration costs | 20 s |
| `isochrones` | Origin, strictly increasing 1–4 cutoffs, `time_s` up to 3600 or `distance_m` up to 20000 | 10 s; 128 expanded edges, 4000 expansion/contour vertices |
| `match` | 2–5000 ordered coordinates; timestamps absent everywhere or strictly increasing Unix seconds in 0–4102444800 | 8 s; 1000 output geometry vertices |
| `elevation` | 2–1000 path vertices, 10–10000 m spacing, `m`/`ft`, `interpolation: none`, graph pin | 2 s; 100 km, 5000 samples |

Every feature has one execution slot, no queue and an independent 60 requests per
minute network quota with bounded buckets. The ordinary route quota remains
separate. JSON bodies are capped at 1 MiB before parsing, including compressed
and expanded representations. Responses cap at 2 MiB; stored returned path
geometry across a matrix caps at 25000 vertices. Invalid options, unknown/case
aliased/null fields, duplicate keys, mixed/nonmonotonic timestamps and unsupported
fleet/capacity/time-window/departure options are rejected. These engineering
budgets are not measured pilot latency guarantees. An at-limit input can return
a typed timeout/proof-budget error; no result is truncated or silently clamped.

Matrix cells retain source and target indices, including repetitions. A covered
identical input requests zero travel (`IDENTITY_NO_TRAVEL`), which asserts no road
connectivity. Every other successful cell retains its actual source-guarded,
same-graph/profile path after input, snapped-endpoint and entire-polyline6 coverage
checks. Disconnected cells have null metrics and `UNREACHABLE`; unsupported path
coverage and access rejections remain separately labelled null cells. Dependency,
protocol and cancellation failures cannot become unreachable/empty success.
Paths are deduplicated within the response and repeated coordinate pairs reuse
only the same request's result. There is no cross-request cache.

Stop ordering fixes occurrence zero as start. `fixed_start_fixed_end` also fixes
the final occurrence, while `fixed_start_roundtrip` appends occurrence zero. Every
other occurrence, including coincident stops, appears exactly once. Legs are
independent stop-to-stop paths with metrics summing to the returned totals.
No complete feasible order returns a typed error. There is no claim of a fleet
optimum, elapsed-time ETA, turn-state continuity through a stop, or optimisation
under live time-dependent costs.

Isochrones first obtain the pinned engine's complete Dijkstra expansion for the
same origin, profile, options and contours. Every expanded geometry is exact
edge-walk/source-access checked and the entire expansion is covered, including
expansion beyond the cutoff. Missing/oversized/discontinuous proof fails closed.
Only then may native polygons pass valid/nonempty Polygon/MultiPolygon and
coverage/complexity checks. Contours are returned in requested cutoff order.
The outer `data.metric`/`data.cutoffs` use requested seconds or metres. Retained
native GeoJSON properties use `metric=time` with minutes or `metric=distance`
with kilometres; each feature is checked against its matching requested cutoff.
There is no clipping as proof. Native raster contours are approximate envelopes;
their interior is not a pointwise reachability or exact-boundary guarantee.

Matching explicitly uses HMM `map_snap`, retains input order/timestamps and
validates every matched point, continuity, displacement and native edge sequence
against an exact walk of the returned geometry. Every path/input is covered and
source access is rechecked. Unmatched/discontinuous output is rejected. Even an
accepted output is labelled `approximate_match_ambiguity_possible`, with native
relative confidence (null when the pinned engine supplies none) and `durable_road_binding: false`. Parallel-road identity,
fractions and resource authority cannot be inferred from this result. Timestamps
are validated and retained, but static costing supplies no elapsed-time ETA.

Absent DEM returns `DEM_UNAVAILABLE`. The optional immutable grid constructor
accepts only explicitly synthetic, tiny owned rasters. Real raster ingestion and
DEM admission stay with OG16 and G-DEM-SOURCE. Profiles name the DEM source/date,
resolution, vertical reference and content-derived release, plus graph, geometry,
direction, sampling, units and policy in their identity. Sampling follows great
circle chainage and includes endpoints; numerical spacing ticks within one
micrometre of the endpoint coalesce. Spacing cannot be finer than declared source
resolution. Nearest-cell samples carry their method; void/outside values stay
null, and total ascent/descent stay unknown if any sample is missing. Unsupported
interpolation is rejected. These are surface samples, without road-grade,
bridge/tunnel or survey accuracy claims. Hillshade never substitutes for a profile.

Reference semantics were checked against the official
[Valhalla matrix](https://valhalla.github.io/valhalla/api/matrix/),
[isochrone](https://valhalla.github.io/valhalla/api/isochrone/),
[map matching](https://valhalla.github.io/valhalla/api/map-matching/) and
[expansion](https://valhalla.github.io/valhalla/api/expansion/) documentation.
The actual pinned 3.9.1 engine fixture decides compatibility; current upstream
features do not automatically become candidate capabilities.


## Approved analysis controls — 27 October 2026

`AnalysisWithControls` passes one compiler-issued immutable acceptance token to
the isochrone expansion and contour requests. Both use the shared trusted
protobuf costing builder, exact approved polygon exclusions, directed/partial
preference factors and the maximum of approved/requested truck height. Existing
source/access, exact-walk, whole-expansion coverage, contour validity and resource
checks remain mandatory; failure returns no certified partial result. Native
captures verify identical options for both computations apart from action flags.

The pinned engine's HMM matcher was observed ignoring a polygon exclusion.
Matching with any active control revision therefore returns
`UNSUPPORTED_ROUTING_CONTROL` before native work, including direct gate calls.
An accepted empty policy retains approximate matching with static timestamps.
Withdrawal is reflected in the next request; an already accepted token keeps its
original policy. Capabilities describe the current default car policy.

The native Dijkstra expansion was also observed seeding a height-restricted
initial edge. With an approved height, every expanded source way now receives
an additional conservative decimal-metre maxheight check. Exceeding it returns
`ROUTE_ACCESS_REJECTED`; unknown height units/values cannot certify a traversal.
This can refuse an entire expansion even if another legal route exists. The
API does not synthesize a smaller contour or clip out the forbidden edge.

The extended existing fixture verifies car polygon/preference effects, truck
height refusal and compatible success, policy identity, current withdrawal and
exact native protobuf settings. Other source/profile/production acceptance
remains open. Reusable cancellation verification:
`python3 scripts/analyses/cancellation_probe.py`. It sends actual SIGTERM during
the native test and verifies expected failed evidence and complete owned Docker
teardown while preserving pre-existing containers.

Required directions control compilation failures return503 `CONTROL_POLICY_UNAVAILABLE` while retaining operation/stage/correlation diagnostics; they cannot fall back to uncontrolled native pathfinding. The capabilities reason `CONTROL_POLICY_UNSUPPORTED` remains a separate availability value.

27Octoberowned-elevationfixturebudget:5000sampleprofile<=8MiB Goallocations and<=2s inexistingmodeltest; actualHTTP retains2sdeadline/100km/1000vertices/10–10000mspacing. Controlledmid-loopcontextcancellationreturnsno partialprofile. SyntheticD1/D2handleractivation/pinnedrequestsandreverseendpointoracles do notadmitactualDEM or implyproductionterrain.


## Bounded actual raster profiles — 2 November2026

`routinganalysis.NewRasterGrid` reuses OG16's hash-verified north-first Float32
loader and a caller-owned current source-use guard. It returns nearest original
cells under the existing interpolation:none contract, never bilinear display
values. Missing coverage and covered voids remain distinct; zero stays a valid
height. Admission and immutable raster identity are checked before sampling and
before a complete result escapes. Source/graph/DEM identities, m/ft, ordered
chainage/endpoints, precision and existing cancellation/sample/byte limits remain.
The original synthetic Grid is unchanged for its existing fixtures. No product
route or production DEM is mounted by this constructor.

The approved local Bengaluru original and existing converted grid are retained.
108actual samples across four forward/reverse m/ft profiles match independently
read original TIFF cells, with independent spherical chainage checks. Those are
source-reference checks, not surveyed accuracy or road/bridge-deck evidence.
Exact source-use decision and command/results: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z/`.

Terrain serving distinguishes raw sample footprint from advertised fully covered
coarsest-zoom tiles. `Raster.CoveredTileBounds` reserves the shading halo inside
the data; `HTTPConfig.SampleBounds` is an optional trusted raw footprint covering
the advertised bounds. The server copies that configuration and continues
refusing void/outside samples without partial PNG or invented zero/fill. Existing
callers without the optional field retain their previous footprint semantics.


## Opt-in synthetic application composition — 7 November 2026

`python3 scripts/dev/local_routing_fixture.py --analyses` reuses the owned sealed
loopback-only graph and scoped database credentials. Four additional containers
(matrix, isochrones, match and optimise) each supervise their own native process,
with256MiB/one CPU and no published port. Their internal analysis network is
connected only to the routing coordinator; workers receive no database secrets.
The ordinary directions pool remains separate. No graph recipe or source
admission rule is relaxed. Without the explicit configuration, mounts stay closed.

The worker supervisor exposes only six fixed native protocol operations, with
one execution slot/no queue,1MiB input and2MiB output, a two-second native-call
budget, fresh graph checks and a checked graph-release header on each response. It drops account,
proxy and arbitrary upstream headers. The application handler retains its own
per-feature request deadlines, quotas, profile and complete traversal proofs.
The exact public gateway routes omit account credentials and have matching
operation-specific response timeouts. Neither gateway nor proxy exposes native
worker paths. This is not a new generic gateway or account service.

Route elevation uses a separate pinned129×129 analytic point grid,450m declared
resolution and an explicitly synthetic vertical reference. It does not reuse
hillshade or terrain tiles, admit an actual DEM or claim surveyed road grade.
The optional directions configuration pins analysis-dem.json by SHA-256.

The Routing analyses panel reuses the current Directions stops, options and
selected path. Matrix indices and unknown cells are explicit, stop ordering
preserves occurrences, match/contour overlays remain approximate and elevation
samples show units/source/datum/unknowns. Editing options or directions clears
results; cancelled and late work cannot repopulate them. No request credentials,
private saved geometry, browser-storage entries or new sign-in UI are introduced.
