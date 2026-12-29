# Directions candidate and rendered map panel

P09-W05 adds the route panel to the existing public map workspace. Check routing
availability, enter longitude/latitude stops in visit order, choose an advertised
mode, optionally exclude ferries, then calculate. Truck routing requires four
explicit SI dimensions. A selected route owns its geometry, metrics, per-leg
instructions, native maneuver modes and directed edge walks. Selecting an
instruction highlights its start on the map; bicycle dismounts say to walk the
bicycle. Static-model time estimates have no live traffic.

The component keeps state outside MapLibre, reinstalls sources/layers on style
creation and invalidates work on stop/option changes, cancel, clear and unmount.
Each request has an abort controller plus a generation guard; late success or
failure cannot restore an obsolete result. Route stop inputs stay out of URL/history
and browser storage; public view links retain the map viewport as before. Saving a selected route remains P10-W04, with authenticated
integration deferred by the maps-first schedule; no anonymous write is mounted.

`routing.DirectionsCandidateHandler` is an explicit inactive engineering
composition. Default product commands and frozen public OpenAPI stay unchanged.
`GET /api/v1/routes/capabilities` uses the W04 graph/profile gate and available
coverage dependency. `POST /api/v1/routes/directions` requires the exact
`graph_release`, `profile_gate`, `coverage_snapshot`, `profile`, and 2–16 named
`{lon,lat}` locations. Only W04 truck/ferry controls are accepted. The separate
[candidate OpenAPI](../../contracts/openapi/routing-directions-candidate-v1.json)
describes one bounded result set with `id`, `routes`, `coverage_snapshot`,
`coverage_source_release_id`, `profile_gate`, `alternatives_supported`. Each
route carries the W04 geometry/SI/narrative/native-mode fields plus per-leg
`edge_walks`; IDs are strings and preserve values above JavaScript's safe integer.

Each instruction also carries `type`, a fixed word such as `right` or
`roundabout_enter`; `street_names`, at most four names of at most 256 bytes each
(a longer, blank or repeated name is left out, never cut); and, when the engine
gives one from 1 to 99, `roundabout_exit_count`. Each route has `summary.via`: up
to two street names, counted by the first name of each instruction, that cover
the longest distance. An engine type this build does not know becomes
`continue`, and one warning with `error_kind` `unknown_maneuver_type` is logged
for that route answer, without instructions, names or coordinates. A selected
route without valid details cannot be saved or restored.

At most two native alternatives are requested for two stops. Multipoint routes
have one result and retain the exact requested order, including non-adjacent
repeated stops. This follows the pinned engine's supported API; see the
[official native API reference](https://github.com/valhalla/valhalla/blob/master/docs/docs/api/route/api-reference.md).
No alternative is synthesized through different costing or automatic stop
optimisation. Every returned alternative must pass source access, exact directed
walk, input/snap/full-polyline coverage, profile and metric/narrative validation.
A failed check rejects the set. Context, paths and effective controls bind
identities; computation timestamps do not change result identity.

Adjacent identical stops receive `IDENTICAL_LOCATIONS`. Stops at most 5 metres
apart receive `LOCATIONS_TOO_CLOSE`, rather than pretending a verified zero route
exists. The pinned engine can collapse some short reverse same-edge traces;
`PATH_VERIFICATION_UNAVAILABLE` states that limitation explicitly. Where the
engine stops on a path it found itself (code 443), a country route is walked in two
pieces that meet at the vertex it stumbles over; each piece must match the path
exactly, and `stage=path_walk_split` is logged. There is no HMM/map_snap fallback. `NO_ROUTE`, coverage refusal, access refusal, stale
context, busy workers and dependency failure remain distinct. Calculations have
one API slot and a four-second parent deadline, 16 stops, 1,000 shape vertices per
route and the existing bounded native response size. Browser fetch has an
8-second deadline and a streaming 1 MiB response cap; public requests omit account
cookies and use no-store.

## Reusable validation

```sh
node --test tests/map/directions.test.mjs
python3 scripts/directions/probe.py --project chromium-desktop
python3 scripts/directions/probe.py
```

The first browser command is a selective development run. The last command runs
all five pinned browser/emulated-device projects at root and `/maps-service/`,
with retries off and eight tests per project/base. Each run owns capped native
Valhalla/PostGIS containers, a sealed tiny graph, an actual runtime-created
90-case legality gate, separate-origin local HTTPS map ingress and the built
product workspace. Only the browser-fixture API port is published on loopback.
The fixture graph adds independently authored equal-choice corridors; prior
source/bundles are retained unchanged. Native integration creates only its owned
postal coverage fixture. That setup is not a rendered user journey. Browser
journeys use the rendered controls; explicit injected faults/barriers test
recovery and stale responses. Fixture-only status/delay hooks are compiled only
in the integration test, never in product commands.

Reports retain commands, input/binary/graph/browser/artifact hashes, raw engine
requests/responses, screenshots, traces, console/network evidence and first
failures. Browser certificates are trusted only in the owned fixture. Emulation
is not physical-device acceptance. This engineering slice does not prove actual
India source/rights/coverage, reviewed national route corpus, durable fractional
road binding, saved-route reload, full original scenarios, production capacity,
deployment or release admission.

Later bounded [native road-binding work](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/implementation.md)
and [saved-route persistence/reload work](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md)
have their own commands, evidence and limits. They do not extend the historical
directions proof above or establish authenticated product integration.

For the complete affected regression inventory, run
`python3 scripts/directions/validate.py`. It runs model, native/root/subpath route,
root/subpath map and postal explorer, foundation, CI/lifecycle/packaging checks
sequentially. A failed attempt stops the inventory and remains retained. Inspect
and correct its cause before a fresh acceptance run. `record.py` separately
checks all reports, preservation and current input/artifact hashes before
recording the maps slice; it preserves previous proof versions for incidental UI
input updates. Full scenario states remain unchanged.

For unchanged fixture inputs, `--reuse-graph .tools/P09/directions/<run>/g4`
reuses only a sealed owned graph after checking its exact source/profile/OSM
configuration, pinned engine identity and every manifest file. The runner copies
it into its own runtime, verifies that copy, retains the borrowed file hashes
and reruns the native legality/API/browser inventories. This does not reuse a
previous browser pass. The complete validation runner accepts the same flag.

After diagnosing a failed complete validation, `validate.py --resume <report>`
can retain passed child inventories only after checking every recorded input and
artifact hash, including nested route/postal browser reports. The resumed report
lists reused inventories separately from newly executed commands. One explicit
capture-only exception verifies the retained before snapshot and exact after hash
for final screenshot timeout changes (6000 ms default to 30000 ms); assertions,
application deadlines, retry policy and selection are unchanged. Any other input
drift fails closed. Failed attempts remain failed. `record.py` binds the resume
receipt and that exact capture delta alongside current regressions and preserved
prior proof versions. No reused inventory is labelled as freshly rerun.
