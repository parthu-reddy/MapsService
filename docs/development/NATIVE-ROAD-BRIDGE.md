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
