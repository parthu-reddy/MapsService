# 08 — Primary map-hosting feature coverage audit

**Revision:** 1.1, 19 October 2026. **Scope:** completeness of the implementation plan, not proof of implemented features.

The original plan covered the requested tile/routing/postal/editor/metadata architecture. That was not sufficient grounds for an unconditional statement that every primary feature of a complete maps service was in the first release. In particular, broad place/address search had been optional, and several hosting/client/administrative behaviours were implicit.

This audit makes basic search/geocoding a **recommended core capability**, adds R33–R36, and expands acceptance criteria within existing work packages. This is an engineering recommendation in response to the completeness review, not a claim that the user separately confirmed each addition. The confirmed choices remain public map + approved editors and arbitrary custom metadata.

## Feature matrix

“Covered” below means specified and assigned, not built or verified. Actual source coverage, permissions, feature quality and capacity remain implementation gates.

| Primary capability | Before this audit | Revised requirement and work ownership | Required demonstration |
|---|---|---|---|
| Acquire and process owned map data | Covered | R01–R03; P01/P04 | Reproduce a map release from recorded originals/configuration |
| Serve static vector tiles and dynamic spatial overlays | Covered | R04; P06 | Decode expected features; correct public/private separation |
| Serve style JSON, glyphs, fonts and sprites | Covered | R01/R04/R33; P06-W02/W03 | Independent client renders using operator assets only |
| Stable TileJSON and versioned asset URLs | Present but scattered | R33; P06-W02/W06, P13-W01/W03 | Bounds, zooms, attribution, tile schema, coordinate convention and immutable URLs agree |
| Cache, encoding, conditional/range requests and CORS | Covered; independent-client acceptance missing | R04/R33; P06-W02/W06 | 200/206/304 as appropriate; valid byte ranges; no double compression/cache contamination |
| Streets, dark and terrain views | Covered | R05; P06/P12 | Real datasets/styles render; terrain uses actual DEM |
| Zoom, pan, rotate, compass reset and scale | Implicit in map shell | R34; P06-W04, P12-W05 | Mouse/touch/keyboard controls work; scale/units match view |
| Locate me and coordinate picking | Not explicit | R34; P06-W04, P12-W05 | Permission-granted, denied, timeout and outside-coverage states; no default location-history storage |
| Share/reopen a map view | Deep links mentioned; scope under-specified | R34; P12-W01 | View/zoom/style/public selection round-trips; no private payload or credentials in URL |
| Place/address search | Optional | R28; core P11 | Submit query, rank results, select a location and use it as a route endpoint |
| Forward/reverse geocoding | Optional | R28; core P11 | Address→coordinate and coordinate→nearby mapped address/place, with source/confidence/coverage states |
| Basic PIN/coordinate/authorised-content suggestions | Covered in parts | R07/R28; P07/P11 | Correct exact PIN/coordinate dispatch; no private search leakage |
| General typo-tolerant prefix autocomplete | Engine/quality unresolved | Optional enhancement inside P11 | Suitable local index and prefix/relevance/load corpus before activation |
| Display/filter POIs | Covered | R06; P06 | Whitelisted POI classes follow zoom/layer controls |
| Click a road/POI and inspect details | Metadata inspector present; base-feature detail contract missing | R35; P06-W04, P11-W02 | Stable feature reference; whitelisted names/category/address/source details; missing fields remain unknown |
| Discover POIs by category in a bounded area | Not explicit | R35; P04-W04, P11-W02/W04 | Owned indexed POI subset; bounded bbox/radius and pagination; no public Overpass/Nominatim bulk dependency |
| PIN boundaries and exact border neighbours | Covered | R07–R10; P07 | Exact topology plus real-source review, not a fabricated fixed neighbour list |
| Driving/truck/walking/cycling routes and directions | Covered | R16; P09 | Profile restrictions, waypoint/alternative correctness and coverage pass |
| Save selected routes and revision-bound annotations | Covered | R17/R18; P10 | Different paths with same endpoints remain distinct |
| Arbitrary metadata on roads/sections/routes/areas | Covered after user clarification | R19/R20; P08/P10 | Template-free unrelated fields and scoped history; construction only an example |
| Explicit original routing customisation | Prior draft excluded engine extensions too broadly | R37; P02-W08, P10-W07 | Approved typed controls tested before pathfinding; unsupported required controls stay open |
| Draw/edit custom areas with address and attributes | Covered | R11–R15; P08 | Holes/parts/revisions/ACLs preserve canonical shape |
| Public viewers, approved editors and publisher permissions | Covered | R14/R29; P05 | Owner/other editor/public/revoked matrix across every data path |
| Hosting-client access and abuse controls | General API rate limits present; integration contract missing | R23/R33; P05-W03/W04, P06-W06 | Public browser reads and scoped machine calls work as documented; quotas/revocation tested |
| Source/layer/style administration | Jobs/capabilities present; workflow incomplete | R36; P12-W04, P13 | Inspect source health/rights/version; preview candidate; publish or rollback accepted layer/style |
| Data refresh, compatibility and stale-data visibility | Covered | R03/R32; P04/P13 | Failed candidate cannot replace active map; source/release dates distinguishable |
| DNS, TLS renewal, redirects and origin configuration | Deployment implied; explicit drills missing | R23; P03-W03, P15-W03/W06 | Certificate renewal/expiry alert; correct external URLs behind proxy; no mixed content or redirect loop |
| Supported browsers, mobile, DPR and WebGL failure | Mobile/accessibility covered; compatibility matrix incomplete | R22/R30/R34; P12-W05, P14-W05 | Agreed Chromium/Firefox/WebKit + real mobile matrix; high-DPR/resize/context-loss states |
| Monitoring, capacity, backups and restore | Covered | R22–R24; P14/P15 | Measured rated load and actual restore, including identity/keys/grants |
| Country expansion | Covered as future activation | R02/R26; P16 | Country-specific source/postal/coverage contracts, not a bbox-only switch |
| Satellite/hybrid imagery | Covered as future activation | R05/R27; P17 | Selected lawful dataset, ingestion, styles, attribution and performance |

## Concrete additions to the recommended core

1. **Basic location search:** place/address submit search, forward/reverse geocoding, exact PIN/coordinate parsing and result selection. Advanced prefix/autocomplete quality remains separately gated; basic search cannot silently disappear because an advanced index is deferred.
2. **Feature exploration:** road/POI click details and bounded category discovery using owned data. Nominatim relevance search must not be mistaken for an exhaustive nearby-POI inventory.
3. **Normal map controls:** navigation, scale, coordinate pick, permission-based current location and safe map-view links.
4. **Hosting contract:** documented public tile/TileJSON/style/glyph/sprite URLs, independent-client sample, headers/CORS, schema/zoom/bounds, scoped machine authentication when required, quotas and rotation. A browser API key is a client identifier, not a secret or proof of private-content access.
5. **Operational administration:** source/layer/style inventory, release preview, admission/publication and rollback; explicit domain/TLS/proxy and browser compatibility drills.

## Hosting-service acceptance

The platform is accepted as a hosting service only when an independent minimal MapLibre client, without the main application's private implementation state, can obtain the published metadata/style/assets and render the intended map. The sample must work from an authorised second origin and demonstrate the documented public or authenticated access mode. It must fail safely when a protected resource, disabled source, revoked machine credential or invalid tile coordinate is requested.

The acceptance set includes valid/invalid z/x/y coordinates; XYZ versus MBTiles internal TMS handling; source-layer/schema agreement; out-of-coverage and empty tile behaviour; min/max zoom and overzoom; ETag/If-None-Match; content types and compression; PMTiles range integrity; font/sprite loading; proxy host/base-path correctness; and redaction of internal database URLs/source catalogues.

TileJSON describes a tileset's URLs and metadata; it is not a style document, an access-control mechanism or proof of an available layer. Publish a validated style with compatible tileset layers and locally served resources. [TileJSON specification](https://github.com/mapbox/tilejson-spec), [Martin documentation](https://maplibre.org/martin/)

Normal browser map controls can be built through the renderer's documented controls rather than a new navigation engine. Location permission and coordinate privacy remain application concerns. [MapLibre control API](https://maplibre.org/maplibre-gl-js/docs/API/)

## Explicit extensions and limits

The revised core is a vector-first web map/routing/spatial-data service. The following are separate product capabilities; the plan must not imply them merely by saying “maps”:

| Extension | Current position |
|---|---|
| Live traffic, live closures and calibrated traffic ETA | Separate lawful feed and quality/cost gate |
| Transit timetables/routing | Feed-by-feed GTFS/data-rights and route-quality gate |
| Street-view panoramas and photorealistic 3D buildings | No baseline imagery/product implementation |
| Offline downloadable country/region packs | Separate packaging/licensing/storage/update/security design |
| On-demand PNG raster tiles/static-map images/PDF printing | Separate renderer/output contract; vector/terrain/satellite serving does not automatically provide these outputs |
| OGC WMS/WFS/WMTS/OGC API integrations | Add only for identified GIS-client interoperability needs; not guaranteed by a TileJSON API |
| Native Android/iOS SDK and background navigation/voice guidance | Web/mobile-browser baseline; separate native runtime and navigation product |
| Commercial API billing/developer self-service portal | Quotas and credential operations in core as needed; monetisation/customer portal separately scoped |
| Public reviews, business claims and community editing | Approved-editor map/metadata model; no implicit public contribution system |
| Exact/minute-current house addresses and complete POI inventory | Source-dependent coverage; unavailable/unknown states must be visible |

## Audit conclusion and remaining uncertainty

After the additions, each identified primary capability for the recommended India-first web map-hosting product has an explicit requirement/work-package home and an acceptance path. This is scoped coverage, not a guarantee that every feature offered by a large commercial maps platform is included. No map data, software implementation, compatibility test or benchmark has passed by virtue of this audit.

The previous 19 structural checks established internal consistency of the draft. They did not establish feature completeness. The refreshed validation checks the revised requirement set, U01–U52 source checklist, per-phase files and hosting acceptance mapping as well as links/dependencies/estimates. The original source documents remain unchanged.
