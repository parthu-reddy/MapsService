# Public map workspace

P06-W04 owns the product map shell. The existing unavailable-release screen stays
in use when no public map asset release is configured. To build a workspace,
set `VITE_PUBLIC_MAP_RELEASE` to an explicit W03 `release.json` URL before running
`npm --prefix apps/web run build`. `MAPS_PUBLIC_BASE` selects the deployment base.
Do not take the release URL from a view link or from user input. Current hosting
accepts bounded synthetic snapshots only; this is not a production release path.

The workspace verifies the versioned asset index and every declared asset using
the shared W03 loader, then restricts MapLibre requests to the exact public tile
and asset release prefixes. Account cookies are omitted from map fetches. Local
worker modules are bundled beside the browser code. Map and account state are
independent; public browsing does not request private resources.

Road and POI controls change public presentation. Highway classes are validated
against the published schema's supported classes, with deterministic ordering.
They are not ACLs and do not remove already downloaded public data. Immutable
tile URLs do not accept filter, SQL, role or other query parameters. State and
postal controls require their future stable ID/source contracts; private areas
require the deferred protected-overlay adapter. Their disabled controls explain
that boundary instead of implying availability.

Map clicks and the keyboard-accessible visible-feature browser inspect current
rendered MVT features. References retain `osm:node`, `osm:way` and `osm:relation`
types plus decimal string IDs, including values above JavaScript's safe integer
range. The inspector includes the pinned tile release, layer, class and unknown
attribute states. It never treats an unloaded feature as a confirmed deletion.
This slice has no canonical detail lookup; downstream owners provide those
contracts. View and filter changes clear stale selection and feature lists.

The UI supports z0–22, navigation/compass, metric scale and coordinate entry/pick.
Native detail ends at z14. Coordinate input preserves its finite longitude/
latitude precision; map display obeys the Mercator latitude limit. Public view
links contain only whitelisted view/style/public-filter state. Duplicate,
unknown, malformed, private and forged role parameters are rejected as a whole,
with a visible fallback to the default view. They never alter authority.

Location is requested once per explicit Locate action, with bounded browser and
application timeouts, cancellation generations and separate denied/unavailable/
timeout/insecure/unsupported feedback. There is no tracking or location storage.
Sharing is disabled after locating so an exact location cannot silently become a
public view link. Ordinary controls remain usable following a platform fault.

Reusable isolated checks:

```sh
node --test tests/map/model.test.mjs
python3 scripts/mapexperience/probe.py
python3 scripts/mapexperience/probe.py --base /maps-service/
python3 scripts/mapexperience/probe.py --project chromium-desktop --grep 'inspector'
```

The runner builds the real application and real Go edge/public/asset servers,
uses an owned capped Martin with the unchanged W01 archive, and retains commands,
hashes, screenshots, failed traces, console/network diagnostics, browser pins and
resource ownership. The final command is a selective run. Retries are off.
Platform-fault tests substitute only the explicitly labelled geolocation API or
asset response. Normal map actions use rendered controls, without app state
injection. Local fixture TLS uses an explicit certificate exception; physical
Android/iOS, private ACLs, canonical source detail, real administrative/postal data,
actual India coverage, data rights and production acceptance remain separate.

For a supplemental visual diagnosis while an owned probe is still running, use
`PLAYWRIGHT_BROWSERS_PATH="$PWD/.tools/playwright-browsers" node scripts/mapexperience/visual.mjs .tools/mapexperience/RUN_ID`.
It retains full-page and viewport/inspector screenshots plus before/after DOM
metrics against that exact built client. It is a selective supplemental capture,
not a new full browser inventory. Do not substitute a transient full-page image
for a verified ready-state viewport or assert a resize cause without evidence.


## Bounded regional location

The regional client checks an accepted one-shot fix against the configured map
bounds before creating its marker or moving the camera. An outside fix displays
a coverage message and leaves browsing usable; it still pauses sharing and
persistence. The check does not remove maxBounds or pretend wider tiles exist.
`python3 scripts/regional/verify_phone_preview.py --location --local` reuses the five
existing browser profiles on the same local web build with owned sensor positions, visible marker
geometry, four outside edges, manual browsing and privacy assertions.

Omit --local for the actual temporary HTTPS origin. Receipts label the hosting
path separately; local sensor/emulation proof does not certify tunnel uptime.
