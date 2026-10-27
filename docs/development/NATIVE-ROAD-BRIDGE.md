# Native road catalogue and fraction bridge

`internal/roadnative` joins the trusted, immutable `routinggraph.Lease` to the
existing durable `roads.Catalog`. It is an unmounted Go engineering adapter.

An operator supplies exact forward/opposite graph edge IDs, durable road ID,
carriageway and level. Either selected direction may be omitted, but a unique
native opposite must still establish its start-node topology. Bounded native
`/locate` observations must agree on full shape, OSM way and opposite direction.
Names and proximity never establish grouping. Filtered opposite edges supply
topology only; they do not grant profile legality. Catalogue-only locate uses
`ignore_oneways=true`; all routing/path calls retain the strict profile's false
setting. A genuinely missing or ambiguous native opposite still requires review.
An omitted selected direction is never fabricated. Closed edges require equal
graph-node/coordinate endpoints, an explicit nondegenerate shape with at least
three distinct vertices and four coordinates. Open edges retain distinct nodes.
Canonical 0/1 seam fractions, full traversals and repeated occurrences remain
distinct even when their endpoint coordinates coincide.

Native shapes retain up to 256 vertices per edge and 8192 catalogue vertices.
The existing two-endpoint field and `omitempty` shape preserve legacy catalogue
bytes. Curved anchors follow cumulative geodesic segment lengths with linear
interpolation inside each source segment; nonmatching anchors retain the existing
two-metre review policy. This is not a noisy-trace auto-approval mechanism.

`Lease.InspectRoadPath` cross-checks the existing strict directed JSON edge walk
with the native protobuf walk and geometry. The pinned 3.9.1 generated bindings
and their original source/compiler/generated checksums are retained under
`internal/nativevalhalla/`; their bytes match the earlier P02 definitions.
JSON partial percentages are rounded, so only native protobuf float32 fractions
establish partial intervals. Decimal-string uint64 identities remain exact.

The bridge converts directed fractions to physical-edge millionths by nearest
rounding, preserving reverse order and repeated occurrences. Quantization is at
most half a millionth; an interval that collapses is refused rather than widened.
Graph, profile/options, catalogue, source, way, direction, continuity and endpoint
anchors must agree. This does not replace profile/source admission or a reviewed
road identity decision.

```sh
python3 scripts/roadnative/probe.py
python3 scripts/roadnative/bounds.py
python3 scripts/roadnative/validate.py
python3 scripts/implementation/probe_roads.py \
  --native-bridge evidence/P10/native-road-runs/<actual-run>/results
```

The native probe builds one capped inactive native graph from tiny self-authored
OSM with an L-shaped road, separate crossing flyover, both one-way orientations
and a closed one-way source loop. The pinned engine splits that loop into two
curved physical edges; the native test checks the actual directed node cycle.
Single closed physical edges are separately covered by independent Go fixtures.
The probe retains full source,
graph, native paths, catalogue, exact binaries and unit/native commands. The road-store probe
composes those actual native results with the existing routing-owned
PostGIS road/metadata/correction inventory, immutable selection storage, reverse
scope refusal and actual database/process restart. The breadth fixtures share
one graph/profile catalogue, preserving the existing unique registry contract.
It explicitly remaps the
configured durable road group to its owned database fixture; source topology and
native fractions stay unchanged.

This verifies the tiny authored engineering case. General graph catalogue
enumeration, all source/topology forms, product serving/mounting,
saved-route UI/native enrichment/control/release composition, original
complete scenarios, actual-source/India/device/operator/production acceptance
remain open. Preserve all earlier failures and proofs; no whole-unit closeout is
implied.

The independent bounds probe exercises valid 8191/8192/8193 total-vertex
inputs and compares a literal legacy catalogue against its exact serialized
bytes. Shape limits and malformed/opposite geometry have separate Go tests.


## Complete bounded SDK inventory — 26 October 2026

The offline `tools/native-road-inventory/main.cc` adapter uses the exact pinned
Valhalla SDK to enumerate every node/directed edge in every available tile. Its
complete output retains decimal uint64 edge/way/start/end/opposite IDs, canonical
shapes, forward/reverse access and native simple/complex/access restriction masks.
Caps are 64 tiles, 1,024 edges, 256 vertices per edge, 8,192 total vertices and
1 MiB JSON. Any incomplete topology, missing opposite, malformed shape or exceeded
budget refuses the entire output. It does not change or build graph/source data.
Application services stay Go; this is an offline native engine engineering tool.

```sh
python3 scripts/roadnative/build_inventory.py
python3 scripts/roadnative/enumerate.py \
  --graph .tools/P10/native-roads/20261023T082453.521482Z/g1 \
  --tool-receipt evidence/P10/native-sdk-build/20261026T113052.826930Z/report.json
python3 scripts/roadnative/verify_inventory.py \
  --inventory evidence/P10/native-enumeration/20261026T113237.048182Z/report.json
```

Builds pin the engine image and package versions in
`config/toolchain/native-road-sdk.json`, retain compiler/package/SDK/source/binary
and downloaded-package hashes, then remove successful disposable downloads and
the exact owned builder. Native runs have no network, a read-only graph mount,
256 MiB/one CPU, a 60-second deadline and owner-checked fixture cleanup. Failed
builds/outputs remain. A successful original SDK build required C++20; the initial
C++17 failure is retained, not worked around by replacing pinned headers.

The Go `Lease.InspectRoadInventory` accepts only trusted host-pinned build/output
receipts, verifies the existing graph/source closure and live engine, rejects
unknown/duplicate JSON and exact-dimension/uint64/topology/access/count mismatches,
and produces the same opaque catalogue evidence as the existing sample adapter.
`roadnative.ImportInventory` reuses explicit operator groups and the existing
curve/fraction/catalogue validator. It never groups roads from a name or OSM way.
`InventoryCompiler` reuses the existing routing-control compiler with conservative
native/source preference eligibility. Unsupported native/conditional/vehicle/turn
restrictions remain absent compiler evidence and a required preference refuses.
Plain numeric metre heights are supported; unknown units are not guessed. Native
forward-access and source no/private/destination restrictions remain hard guards.
Neither eligibility nor access masks establish actual travel legality or source
rights. Capability support still requires the pinned engine's separate proof.

Current tiny evidence enumerates all 24 directed edges/9 ways, verifies full
canonical curved source geometry, native one-way scope and both retained protobuf
partial-fraction oracles, and constructs the existing compiler from exact imported
source/native evidence. The generic limits/refusal tests are separate from actual
native proof. National/large-graph capacity, every source/topology form, admitted
geography, authenticated product/device/operator/production and full original
acceptance remain open. The default private handlers remain unmounted.
