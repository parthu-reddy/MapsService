# Exact postal graph engineering

Run the reusable native suite with `python3 scripts/postalgraph/probe.py`.
It builds Go race/unit checks, a Linux arm64 worker and the real operator CLI,
then exercises a uniquely owned, capped, pinned PostGIS database. Results,
raw commands, engine identifiers, fixture/input/binary/artifact SHA-256 values
and failed runs are retained under `evidence/P07/graph-runs/`.

The operator command is:

```sh
go run ./cmd/maps-postal-graph --release <snapshot-uuid> --dsn-file <private-file> --synthetic
```

The file must be regular with no group/other permission bits. Verified database
TLS is required; `--local-insecure` explicitly permits an owned local fixture.
DSNs and driver errors are never printed by the command. It requires the
operator's `maps_migrator` capability; serving/ingestion/routing/tile roles
cannot build graphs or execute the unbounded SQL relation primitive.

This implementation accepts only explicitly synthetic read snapshots. An
`admitted` label alone is insufficient and returns `SOURCE_ADMISSION_REQUIRED`.
P04-W06/source-quality/rights and compatible release publication remain separate
gates. There is no source promotion, active pointer, automatic repair or import
of the supplied India dataset.

`postal-exact-wgs84-v1` classifies whole, unsimplified canonical geometries. It
rejects wrong CRS, out-of-range coordinates, non-2D/non-polygon, empty and invalid
geometries. Identical/containment/interior-overlap findings take priority over
any common boundary. A strictly positive spheroidal common-line length is an
edge; corner contact has exactly zero shared length. No display rounding or
minimum-length threshold participates. Hole rings and multiple line components
contribute their actual common lengths once per unordered entity pair.

Positive gaps never enter adjacency. The separate proximity diagnostic is
inclusive `distance_m <= 3` using the pinned PostGIS spheroidal distance reported
to 1e-8 metres. Its conservative 3.001 m candidate search does not alter that
final threshold. Independent GeographicLib gaps at 2.999/3/3.001 m at 10° and 30°
and separately declared common-border vertices verify the metric boundary.

The builder freezes canonical input tables with SHARE locks and serialises
builders before reading. Graph/report tables use SHARE ROW EXCLUSIVE locks;
normal SELECT readers continue. These are bounded engineering locks across
these tables, with a 3-second lock timeout, 15-second statement timeout and
20-second overall context. This is not a national/background build strategy.
Maximums are 128 codes and boundaries, 20,000 total vertices and 2,048 candidate
pairs. Over-budget or interrupted work cannot commit a partial report/graph.
Candidate enumeration uses separate bbox and geography GiST paths, with
sequential scans disabled only for that transaction's candidate query. A first
OR-based plan timed out on an otherwise small 20,000-vertex input; its failed
evidence is preserved.

The report records input EWKB/source/code/release/engine/algorithm identity,
DE-9IM and full-precision lengths. Sorted JSON before assigning result hash and
adjacency ID is SHA-256 hashed; the deterministic UUID uses the custom v8/variant
bits of that digest. A retry verifies both the saved report and actual graph
rows. Changed input, graph corruption or a pre-existing hand-seeded graph is
`GRAPH_IMMUTABLE`; a new snapshot UUID is required. Concurrent builders return
one identical result. Quality defects persist an operator-only
`quality_rejected` report and no public graph. Proximity findings remain
operator-only, separate from the public edge/corner relation table.

The existing postal read model provides symmetric neighbourhood queries and
keeps directory/coverage completeness separate from the generated relationship
set. A graph covers the supplied canonical snapshot; it cannot certify that
the source itself is complete. W03 owns caching/pagination/fallback and W04
owns rendered explorer journeys. Native graph checks are integration evidence;
no new browser journey, actual India quality/coverage, source rights, physical
device, national capacity or production acceptance is implied.
