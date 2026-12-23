# Inactive routing adapter

`internal/routing.CandidateHandler(pool)` composes a first-party Go API with a
verified `routinggraph.Pool`. It is an engineering boundary for tiny owned
candidates. `cmd/maps-routing` still uses the existing unavailable `Handler()`;
no environment variable, header or request can activate this candidate. Coverage
admission and product integration belong to P09-W03 and later profile gates.
The separate contract is `contracts/openapi/routing-candidate-v1.json`; it does
not widen the mounted product contract or change a previously rendered client.

The candidate exposes `GET /api/v1/routes/capabilities` and
`POST /api/v1/routes/calculate`. Compose it with the existing platform server
transport for network quotas, telemetry, request IDs and no-store responses.
Only `car` maps to native `auto`, using the immutable smoke profile's
`use_highways` value. Truck, bicycle, pedestrian, motorcycle and transit return
422 `CAPABILITY_UNAVAILABLE`. Their legality/corpus validation is still open.
Capabilities label car `SYNTHETIC_SMOKE_ONLY`; `production_admitted` and
`coverage_validated` are always false. Exact directed edges, matching, traffic,
transit, departure-time semantics, dimensions and alternatives are unavailable.
An empty options object is accepted; any option member is rejected. No native
options, engine URL or metadata can be forwarded through this API.

Coordinates are required named `lon` and `lat` finite WGS84 values. The adapter
sends them explicitly to the engine and decodes polyline6 into GeoJSON coordinate
order `[longitude, latitude]`. Locations remain requested locations; each leg's
first/last geometry vertices expose its actual path endpoints. Full snap and
coverage decisions remain W03. Every location is a break stop; order is never
optimised. Adjacent identical coordinates return 422 `IDENTICAL_LOCATIONS`;
nearby different points use the native finite minimal-route result. The API
returns distances in metres and durations in seconds, with `static_model` ETA.
Summary, leg and maneuver totals must agree within declared native rounding
budgets (one metre per rounded contribution; 0.01 seconds per contribution).
Maneuver index ranges must be continuous and span the corresponding leg.

Every maneuver has a `type` word and a `street_names` list of at most four names,
each at most 256 bytes; longer, blank and repeated names are left out. A
`roundabout_exit_count` from 1 to 99 appears only when the engine gives one. The
route's `summary.via` holds up to two street names covering the longest distance.
An unknown engine type is returned as `continue` and logged once per route answer
with `error_kind` `unknown_maneuver_type`.

Bounds: 4,096 input bytes, 2–16 locations, 1,000 total decoded geometry vertices,
64 KiB native response, 50 m native search cutoff/radius, one candidate request
per handler, two-second native HTTP timeout, four-second total route context.
The endpoint check permits 51 m spherical distance to account for native shape
serialization; this is an engineering snap bound, not geographic accuracy.
The existing server network budget is 600 requests per minute per network peer,
with 4,096 bounded buckets. Forwarded identity/address headers do not choose a
bucket. Candidate saturation returns 429 `ROUTING_BUSY`; network exhaustion uses
429 `RATE_LIMITED`. Per-account and distributed quotas remain deferred.

Every request pins graph/profile identity, checks native readiness and verifies
immutable graph bytes. A route is verified again before returning; native error
classification also rechecks graph bytes. Stale graph input returns 409
`RELEASE_MISMATCH`. Only HTTP 400 with pinned native code 442 maps to 422
`NO_ROUTE`; timeouts, malformed responses and engine outages return 503
`GRAPH_UNAVAILABLE`. Real disconnected-component coverage is W03; W02 verifies
442 classification with an explicit protocol-fault unit. A result ID hashes its
requested/context/path/metric/instruction content before computation time is
attached. Ordinary logs contain fixed telemetry fields, not coordinates,
traces, headers, paths or native diagnostic text.

Run the reusable native/API and affected regression inventories:

```sh
python3 scripts/routingadapter/probe.py
python3 scripts/routingadapter/regressions.py
```

The native runner first checks every original W01 input/artifact and candidate
hash, copies the two recorded tiny graph bundles into a new owned runtime, and
checks the copies. It starts supervised engines on an isolated internal network
with read-only mounts, pinned arm64 image, one CPU, 512 MiB and 256 PIDs per
engine. Native API tests use real local HTTPS and independent GeographicLib
metre oracles. Deterministic protocol proxies cover cancellation, saturation,
timeout and recovery; they are labelled separately from native pathfinding.
A cancelled upstream HTTP connection and recovered adapter capacity do not
prove immediate cancellation of arbitrary native CPU work. No national build,
source admission, road legality, authenticated/private journey, physical-device,
whole OG14 or production acceptance follows from these tests.
