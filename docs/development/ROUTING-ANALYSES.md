# Bounded routing analysis candidate

P12-W03 / OG17 owns this inactive Go API/domain composition. Product commands do
not mount these routes. `AnalysisCandidateHandler` accepts operator-owned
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
The final distinct 25×25 observation took 16.4 s against the 20 s engineering
deadline; the separate 3 s pilot target remains unmet.
No rendered analysis UI or physical-device journey is claimed.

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
