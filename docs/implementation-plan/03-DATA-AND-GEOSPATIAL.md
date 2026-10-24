# 03 — Data acquisition and geospatial engineering

## Source admission

Treat availability, provenance, permission and technical quality as independent gates. A public download URL does not establish completeness, currentness, redistribution permission or geographic accuracy.

The Department of Posts announced publication of national geofenced PIN boundaries and links to the OGD catalogue. This verifies the official acquisition route, not the contents or quality of a file in this workspace. [PIB announcement](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2131707&lang=2&reg=3), [official linked catalogue](https://www.data.gov.in/catalog/all-india-pincode-boundary-geo-json)

| Dataset | Intended role | Acquisition/acceptance work | Fallback while unavailable |
|---|---|---|---|
| Dated OSM regional extract | Streets, buildings, POIs, routing and local geocoding | Verify publisher, timestamp, hash, attribution and extract/reference completeness | Tiny lawful extract or clearly labelled synthetic road network |
| Official DoP postal boundaries | Canonical PIN geometry and neighbours | Obtain original current resource and metadata; inspect IDs, coverage, geometry and rights | Synthetic topology only; do not call community geometry official |
| Official postal directory | Postal-code existence and office metadata | Capture release/update date; model multiple offices and missing boundaries | Synthetic code/office fixtures |
| Approved official political/coverage data | Coverage admission and political boundaries | Record product/version/terms; align all displayed political layers | Synthetic development coverage; no production claim |
| State/district/LGD data | Filters and administrative labels | Verify codes, dates, splits/renames and independent permissions | Do not fabricate counts or equate names with stable IDs |
| Community postal sources | QA comparison or explicitly labelled alternate release | Capture provenance/licence and differences; do not silently merge official shapes | Optional development-only layer |
| Coastline/land/water/context data | Complete basemap profile | Track every auxiliary source required by the chosen tile profile | Small fixture profile for early UI |
| DEM | Terrain/hillshade; optional routing elevation | Verify coverage, vertical datum, voids, resolution, licence and derived tiles | Capability unavailable; do not label a colour theme terrain |
| User/operator metadata and optional external records | Arbitrary information on identified roads, sections, saved routes or areas | Approved-editor entry or permitted imports; explicit scope, field bounds, optional provenance and publication review | Synthetic varied metadata; missing real values remain unknown |
| Traffic, GTFS, satellite | Later separately activated products | Product-specific rights, feed/update quality, retention and cost | Explicit feature unavailable |

The Indian geospatial guidelines identify Survey of India-published political boundaries as the standard for political maps. Operator-specific obligations and product terms need review before launch. The plan makes no universal legal conclusion about residency or permissions. [Official DST guidelines](https://geospatial.dst.gov.in/Guidelines.aspx)

## Source manifest

Each acquisition creates a versioned record containing at least:

```json
{
  "source_id": "dop-postal-boundary",
  "publisher": "Department of Posts",
  "resource_id": null,
  "origin_url": "https://www.data.gov.in/catalog/all-india-pincode-boundary-geo-json",
  "resolved_download_url": null,
  "acquired_at_utc": null,
  "published_at": null,
  "source_effective_at": null,
  "sha256": null,
  "bytes": null,
  "licence_evidence_sha256": null,
  "original_object_uri": null,
  "crs_declared": null,
  "acquisition_status": "not_acquired",
  "authority_gate": "pending",
  "permission_gate": "pending",
  "technical_quality_gate": "pending"
}
```

Nulls here document missing evidence; they are not production-ready manifest values. Production promotion rejects unresolved required fields/gates. Record HTTP metadata if present, redirects, terms snapshots, tool versions and any login/access conditions. Preserve original bytes separately from decoded/normalised copies. Secrets and access tokens never appear in source URLs or committed manifests.

Use ordinary authorised acquisition. If a resource requires interactive login, CAPTCHA or terms acceptance, record the external action rather than bypassing it. A mirror may support comparison, but does not inherit official authority automatically.

## Ingestion state machine

`discovered → acquired → parsed → staged → quality_checked → admitted → built → integration_checked → publishable → active → superseded`.

At any gate, `rejected` or `quarantined` is possible with a stable reason and evidence. Retry uses the same source checksum/idempotency key and cannot duplicate features. A new download at the same `latest` URL is a different source object if its content changes.

1. Acquire original and licence evidence into immutable storage.
2. Validate file type and byte limits before parsing; inspect schema and declared CRS.
3. Parse in restricted workers with time/memory/disk limits and no arbitrary outbound URL fetch.
4. Load into release-scoped staging tables, never directly into serving tables.
5. Validate identifiers, coordinate order/range, finite values, polygon types, ring closure, emptiness and validity.
6. Compare counts and geography against the manifest and prior admitted release; explain material changes.
7. Generate quality findings and candidate repairs without altering the original.
8. Build canonical country/postal entities and display derivatives with provenance links.
9. Build adjacency/tiles/graph/search artefacts against declared compatible source releases.
10. Run geographic and service acceptance, then atomically activate the compatible release set.

Interrupted imports clean only their own inactive workspace. Disk exhaustion or parser failure cannot mutate the active dataset. Jobs checkpoint after acquisition, staged import and each expensive build. Record total and peak scratch storage so reruns do not double disk unexpectedly.

## Canonical geometry rules

Use EPSG:4326 for exchange/canonical storage. This does not make degree distances metric. Calculate geodesic area and length using appropriate geography semantics, or document and validate a suitable projected calculation for the task. EPSG:3857 is for map tiling and display, not a substitute for accurate survey measurements.

Do not round canonical coordinates to six decimals merely to reduce transport. A reduced-precision export or simplified display derivative is explicitly labelled and never becomes the input to adjacency. Geometry hashes record the normalisation algorithm and input release.

Validate Polygon/MultiPolygon, disconnected components, holes and ring orientation. Invalid user geometry returns useful diagnostics; an optional repair preview must be accepted before it changes the intended shape. Official-source repairs require an auditable derivative release. `ST_MakeValid` may change geometry structure; it is a repair tool rather than evidence of unchanged meaning. [PostGIS repair reference](https://postgis.net/docs/ST_MakeValid.html)

Do not install `postgis_topology`, `uuid-ossp` or other extensions just because the brief lists them. Ordinary polygon analysis does not require the topology extension. Enable a minimal tested extension set based on actual usage.

## Coverage admission

Maintain separate concepts: political display boundary, product-supported coverage, dataset completeness and network reachability. One polygon need not serve all four purposes. A lawful political map may include territory with no usable routing data; an admitted point may still have no connected road.

Points exactly on supported coverage boundaries are covered under the proposed contract. Use covers-style semantics and explicitly report ambiguous postal/area boundary matches. `ST_Covers` includes the boundary, unlike a strict interior-only test. [PostGIS covers reference](https://postgis.net/docs/ST_Covers.html)

For a custom area require the entire canonical geometry to be covered; never silently clip. For routing check requested inputs, snapped locations and the resulting full path. Validate the unsimplified path at a documented numerical precision. A processing buffer may preserve complete roads/relations near an extract boundary but does not expand advertised coverage. An endpoint-inside path can leave the coverage polygon and must be handled explicitly.

Decide how ferry geometry over water interacts with coverage, rather than using a land-only mask that rejects every ferry. Keep political boundaries and inland/coastal/water service-admission policy distinct. Test islands, enclaves, holes, borders and disconnected supported components.

For global expansion add antimeridian normalisation, crossing geometries, high-latitude rendering limits, postal formats and country-specific source policies. Web Mercator does not represent the poles. A country code is an identifier, not a complete internationalisation strategy.

## Postal entity and quality pipeline

The number of source polygons is not necessarily the number of PINs or offices. First report raw features, nonempty geometries, valid geometries, unique PINs, duplicate IDs, offices, missing directory codes and codes without geometry. Retain source feature identifiers when grouping multiple pieces into a postal entity.

Normalise Indian codes as six-digit text under an India-specific validator. Future countries may use letters, spaces or leading zeros. Identify retired/special-purpose codes and do not infer polygons from point locations or nearest-office tessellation.

Quality outputs include invalid rings, duplicated area, interior overlaps, disconnected components, holes, tiny gaps, suspicious cross-state associations, missing codes and changes from the prior release. Some holes or islands are legitimate; do not automatically fill or delete them.

Visual review is stratified: metro cores, peri-urban edges, rural areas, mountains, international borders, coastal zones and islands. Confirm the source actually covers each claimed stratum. UI labels expose source date and unavailable/incomplete geometry rather than inventing a boundary.

## Exact adjacency algorithm

Proposed canonical policy: two distinct postal entities are edge neighbours only if their interiors do not intersect and their common boundary has a positive-length lineal component. Corner-only contact is recorded separately. Nearby boundaries with a gap are not direct-border neighbours. PostGIS's contact predicate includes point contacts, so `ST_Touches` alone does not identify shared edges. [ST_Touches reference](https://postgis.net/docs/ST_Touches.html)

Ordered batch procedure:

1. Operate on one admitted, unsimplified boundary release.
2. Use indexed bounding boxes to find candidate pairs; evaluate each unordered pair only once (`a_id < b_id`).
3. Reject invalid/empty inputs into the release-quality workflow.
4. Detect interior intersection/overlap before declaring adjacency.
5. For touching pairs, intersect boundaries, extract lineal components, and compute geodesic length.
6. Classify `EDGE_NEIGHBOUR` for a positive common line; `POINT_CONTACT` for only zero-dimensional contact; `OVERLAP_DEFECT` for overlapping interiors.
7. Store pair, relation, measured length, DE-9IM, boundary release and algorithm version in staging.
8. Verify symmetry through the query view, no self-pairs, no duplicates and no negative lengths.
9. Compare reviewed fixtures and sampled real pairs; publish the adjacency release with its boundary release.

Do not round lengths before testing positive length, impose a hidden minimum business-length threshold, or use simplified MVT polygons for computation. Persist full calculation precision and round only for display. If numerical instability is detected, quarantine the pair/release decision and record a documented precision model.

The proposed 3 m analysis remains a **separate proximity diagnostic** using metre-based distance. It can locate suspect slivers for human/source review, but it cannot be mixed into the direct-neighbour response. The original brief's degree-valued fallback would change the definition and produce false adjacency for overlaps and gaps.

For efficient rebuilds measure candidate-pair growth and geometry vertex counts, not only feature count. Bulk compute on inactive partitions with bounded memory and statement time. If subdividing polygons to find candidates, deduplicate to whole-entity pairs and calculate the final canonical relation on the proper whole geometry.

## Basemap and tile pipeline

Martin is the serving layer. Tile generation needs a chosen layer schema and a matching style. Planetiler can generate PMTiles from OSM using a defined profile. [Planetiler maintainer repository](https://github.com/onthegomap/planetiler)

1. Freeze layer names, property types, IDs, min/max zoom and generalisation rules.
2. Admit the OSM snapshot and every profile dependency, including coastline/context data.
3. Build a small regional archive; decode representative tiles and render each style.
4. Include land, water, roads, buildings, boundaries, labels and agreed POI classes with explicit zoom behaviour.
5. Produce self-hosted style JSON, sprites and glyph ranges with licences/attribution. Test Indian scripts and fallback glyphs.
6. Benchmark country build time, peak RAM, scratch disk, archive size and decoded tile sizes.
7. Publish immutable tiles/style assets and an activation manifest; verify no runtime vendor tile/font dependency.

Propose native vector data through z14 initially, with overzoom to the agreed UI zoom limit, then test whether selected high-detail layers need z15/z16. Changing this is a measured product-quality decision. The original requested UI zoom range through z22 does not require generating every possible tile at z22; high zoom must still show adequate actual detail rather than suggest nonexistent accuracy.

For dynamic MVT use indexed display derivatives, filter whitelists and a query envelope expanded consistently with the clipping buffer/extent. Test tile seams, duplicate feature IDs and very dense urban tiles. SQL functions reading tables use valid volatility declarations and trusted database roles. Avoid arbitrary SQL, arbitrary source enumeration and client-supplied ACL values.

An empty valid tile is a normal state. Agree 200-empty versus 204 behaviour with the renderer and test it; decoding is more useful than a minimum byte-size assertion. Feature caps must produce documented generalisation/zoom behaviour rather than silently omit important postal/custom polygons.

Select one HTTP delivery mode per artefact. A PMTiles range server must return correct 206/content-range/CORS/ETag behaviour; never transparently recompress archive bytes in a way that breaks byte offsets. Individual MVT responses negotiate their own encoding and `Vary` behaviour without double compression.

Terrain requires an admitted DEM and the renderer's expected raster-dem encoding, zooms, attribution and no-data handling. Hillshade, elevation tint and 3D terrain are distinct features. Do not auto-activate unvalidated files placed in a mounted directory.

## Routing graph pipeline

Do not snap arbitrary OSM nodes within 0.5–2 m as suggested by the source narrative. OSM node identity, access tags and turn relations define topology; indiscriminate snapping can connect flyovers, divided roads or private accesses incorrectly.

Use a dated OSM extract with reference-complete ways and relations appropriate to the selected tool/strategy. Maintain a processing buffer where needed. Preserve configuration/profile/timezone/administrative/elevation inputs and record their hashes. Each graph release includes engine version, graph format, source timestamp, build parameters and readiness probes.

Build new tiles/extracts outside the serving graph directory. Run graph status and route corpus tests, start a separate pool on the candidate release, warm representative queries, and only then change routing traffic. In-flight route and trace requests remain pinned to the same graph release.

A route-to-edge binding must preserve direction, edge order, entry/exit fractions and continuity. HMM matching of a rendered route can choose a different parallel road; test exact edge walking or compatible upstream options before using noisy-trace matching as a shortcut. [Valhalla matching reference](https://valhalla.github.io/valhalla/api/map-matching/)

Graph IDs are implementation identifiers, not durable business IDs. Store the graph release with every edge reference, test the identifier representation's range, and rebind carefully on graph upgrades. OSM way IDs are useful evidence but cannot by themselves distinguish directed, split or merged road segments.

## Release compatibility and update policy

An active release set contains explicit references to coverage, postal boundaries, adjacency, tile schema/archive, styles/glyphs, graph/profile, road-section metadata bindings, approved routing controls and search/POI data. Not every dataset needs identical timestamps, but every allowed skew is recorded and visible.

Proposed starting cadences: inspect upstream OSM daily; build validated routing/basemap updates weekly while costs and duration are measured; check official postal/administrative sources monthly or when a publisher update is announced. These are scheduling proposals, not freshness guarantees. Display source timestamp, acquisition timestamp and active-release timestamp separately.

Before activation verify compatible schemas/formats and ensure road-section and saved-route bindings are rebuilt or marked review-required. An atomic manifest change controls a coordinated rollout; clients receive pinned release URLs and in-flight APIs retain their release context. Keep old assets long enough for existing sessions and rollback.

Rollback switches to a compatible previous manifest and graph pool. User-created content is not rolled back with an OSM dataset. Database migrations use expand/migrate/contract with application compatibility windows; a destructive down migration is not the default recovery tool.
