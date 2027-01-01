# Integrated map views (P12-W01 / OG24)

The workspace coordinates public search selections, exact PIN boundaries, tile
features, layers, areas, permitted metadata and immutable saved paths. The map
remains a renderer; each feature retains its owning parser, release identity and
current-authority transport.

`python3 scripts/workflows/probe.py` runs the owned fixture and browser suite.
Use `--base /maps-service/` for the subpath, `--project <pinned-project>` or
`--grep <title>` for explicitly selective checks. `make workflows-test` runs both base paths; `scripts/workflows/matrix.py --resume <report>` reuses only exact-current completed native/browser inventories. Every attempt keeps its source/build/browser identifiers, traces,
screenshots, network/console diagnostics and owned database cleanup.

## Public view contract

The URL accepts only longitude/latitude/zoom/bearing/pitch, streets/dark style,
road/POI visibility, highway classes and these optional groups:

- `pin`, `postal_release`, and optional `corners=1`.
- `feature`, `search_release`, `index` for an OSM search result.
- `tile`, `tile_release` for a currently rendered OSM tile feature.
- `provider` for the page of a service provider. It is the provider's id at the services
  platform and needs no release: the page asks the platform each time, and says so when
  the provider has left. A booking, a question or a search is never in a link.

Release IDs are required with selections. Query length is limited to 2,048 UTF-8
bytes. Duplicate/unknown/partial fields, malformed escapes, invalid coordinates,
zoom outside 0–22 and unsupported styles are refused. The UI recovers to a
public default and reports invalid links. URLs never supply resource endpoints.
Opening a link refetches source data and checks its ID/release before display.
A changed release, denied response or missing feature cannot silently substitute
another identity. Raw query text, labels and routing endpoints are omitted.

The current public view and approved references survive ordinary same-tab reload
in session storage. No history is appended. Public links are created explicitly.
Location lookup clears remembered public state; accepted geolocation pauses both
sharing and view persistence. No location watch or background history is added.

## Private selections

Only an area UUID or saved-route UUID can be remembered in this tab. Geometry,
names, metadata, notes, instructions and credentials never enter the remembered
reference or public view URL. Explicit public URLs suppress private restoration.
Storage denial falls back to in-memory interaction and explicit public links.

Area restoration performs a fresh authorised read and rebuilds only the committed
overlay. Loading the restored area into the editor still requires the existing
Load action, so a new/unfinished draft and pending save retain their targets.
A new unloaded draft creates a new area even while a remembered overlay is visible; only an explicit load selects an existing save target. Current denial clears the reference and committed content. Existing immutable
metadata/publication and uncertain-save workflows retain their owning contracts.

The read-only `/api/v1/saved-routes/{uuid}` adapter is unmounted in default
services. A mount requires an injected trusted identity resolver and a store
that checks current authority. Caller headers do not assign a role. Reads use a
five-second context, no public caching and a bounded selected-path projection;
the browser verifies exact path SHA-256, route context and native shape contract
before drawing. A denied, cancelled, changed or late response clears/fences the
selection. Archived paths retain details but draw no active overlay. Styles and
map retry reconstruct overlays without recalculation. Metadata inspection uses
the selected saved path revision and rechecks access separately.

Live-engine-to-durable-save creation/recalculation and road-catalog selection
remain the explicitly open P10 adapter boundaries. This work integrates existing
saved identities; it does not accept browser-authored paths or mount private
product routes while identity/session integration is deferred.

## Evidence boundaries

The workflow fixture uses current Go area/saved-route stores over actual isolated
PostGIS and fixed test principals. Public search/postal responses replay frozen,
hash-attributed prior native captures; a PIN envelope is an explicit presentation
fixture. These browser invocations prove integration and rendering, not a fresh
public native-engine calculation. Native owner suites remain separate. Synthetic
resources, fixed principals, TLS exceptions and mobile emulation do not establish
actual-source/India coverage, rights, authenticated/private product, physical
devices, terrain or production acceptance. Original scenario outcomes remain open
until their full preconditions and all variants can actually be executed.
