# Postal source inspector

A standard-library Go **engineering tool**, not an application service. Run via
[scripts/sources/run_postal_inspection.py](../../scripts/sources/run_postal_inspection.py)
so tests, commands, source identities, output hashes and findings are retained.
See [source engineering limits and commands](../../scripts/sources/README.md).

It inventories Polygon/MultiPolygon features, PIN values, components, holes,
coordinate positions, bounds and simple range/closure findings. It compares
canonical feature/property/geometry fingerprints while preserving the original
source SHA-256. Explicit Polygon-to-single-MultiPolygon wrapper normalization
never changes the input or substitutes for topological equality. Targeted samples
must be separately checked by the pinned PostGIS sample probe. CRS/source rights,
full validity, overlapping/gapped coverage and positional accuracy are not inferred.
