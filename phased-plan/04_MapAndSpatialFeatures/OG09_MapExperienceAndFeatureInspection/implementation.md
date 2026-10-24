# OG09 — Public map experience implementation

**20 October 2026: P06-W04 public maps implementation slice verified. Full
P06-W04/OG09 acceptance remains in progress.** Next maps work is the independent
public-client slice of P06-W06 / OG27. Login/sessions and P06-W05 stay deferred.

The owning plan/checklist/validation, exact W02/W03 prerequisites and evidence,
maps-first schedule, shared architecture/tile/filter/view/location contracts and
automation rule were inspected. OG01's observed lessons were read. OG08 is not
closed and has no completed-unit lessons file. Current original sources, uploaded
data, earlier previews, inactive releases and scenario statuses are preserved.

## Implemented public slice

`apps/web/src/map/Workspace.tsx` is the actual React product workspace. An
operator-configured `VITE_PUBLIC_MAP_RELEASE` selects a versioned W03 asset index;
without it the existing unavailable-release screen remains in use. The shared
loader verifies the local assets before rendering. MapLibre requests are bounded
to the configured public asset/tile prefixes and omit account cookies. Worker
modules are bundled locally by the existing W03 helper. No Go service or identity
implementation changed. Current hosting still accepts bounded synthetic inputs.

Streets/Dark controls, road/POI visibility and whitelisted highway classes operate
on public presentation. Filter order is canonical, while immutable public tile
routes reject query/SQL/role/state/filter parameters. These controls are not ACLs.
State, PIN and private-area controls explain their unavailable prerequisites.
The map supports ordinary renderer navigation/compass/metric-scale controls,
finite longitude/latitude entry and picking, effective-view readout and UI z0–22.
Native detail ends at z14; viewport constraints can raise the requested z0 minimum.
Input precision is retained, including explicit handling of Mercator latitude limits.

Map clicks and a keyboard-accessible visible-feature list inspect actual rendered
MVT properties. Type-qualified string references distinguish node/way/relation
IDs, preserve large IDs and include the pinned public tile release. Missing
attributes stay unknown; unloaded features are not called deleted. View/filter
changes clear selection and lists, and inspection waits for the current idle
frame. Request generations reject superseded resource successes and failures.

Safe public view links include only validated centre/zoom/bearing/pitch/style and
public presentation filters. Unknown, duplicate, private and forged-role values
produce visible default-view feedback. Location is requested only through the
Locate button, uses bounded browser/application timers, has explicit adverse
states and stores no history. Sharing is paused after locating. Permission and
location faults leave manual browsing/coordinates usable.

## Current evidence

- [Canonical public-slice proof](../../../evidence/P06/P06-W04/manifest.json).
- [Fresh root inventory, 60/60](../../../evidence/P06/map-runs/20261020T081134.594333Z/report.json).
- [Fresh subpath inventory, 60/60](../../../evidence/P06/map-runs/20261020T081613.618109Z/report.json).
- [Foundation regression, 70/70](../../../evidence/P03/foundation-e2e/20261020T082037.137577Z/report.json).
- [Current CI](../../../evidence/P03/ci-runs/20261020T081018.956805Z/report.json).
- [Reviewed desktop/mobile images and limitations](../../../evidence/P06/map-visual-review/20261020T081903.767751Z/report.json).
- [Acceptance receipt and previous state](../../../evidence/P06/map-acceptance/20261020T082228.134518Z/receipt.json).

The two fresh public inventories each cover all twelve tests across Chromium,
Firefox, WebKit and Android/iOS emulation. Retries are off; failed and selective
runs remain separate. Each also passes six Go asset/public-hosting race methods,
five pure public-state methods, reproducible asset builds, locked style checks
and 47 retained HTTPS observations. Four explicit public query/role/injection
requests deny with HTTP 404. The real application uses actual Go edge, asset and
public servers plus an owned capped Martin and unchanged W01 archive. Platform
faults are labelled; the normal journeys use rendered controls without app state
injection. Local fixture TLS uses an explicit certificate exception.

CI validates the current first-party build/type/HTTP/module/race/contracts
boundary; its source inventory now hashes nested browser modules. The existing
foundation suite verifies that the unavailable-release, keyboard/retry and
account-outage paths still work at root and subpath. Sixty-four affected earlier
canonical proofs were versioned before narrowly refreshing their incidental
shared-client/CI inputs. Their unchanged Go/data/identity/native scope is reused,
not counted as new execution. Exact prior shared source bytes were recovered and
verified against pre-work accepted hashes. Original scenario outcomes did not change.

## Retained failed attempts and visual observation

The first builds exposed the locked renderer's missing ambient GeoJSON namespace
and its narrow Fetch credential declaration. Existing installed GeoJSON types
and an explicit compatibility adapter fixed compilation without changing locks.
Build diagnostic transcriptions are retained separately from raw browser runs.
The first browser attempt was sandbox-blocked before a test ran; the owned local
browser inventory subsequently ran with the required process access.

Early click inspection selected the previous view's bench immediately after a
coordinate jump. The map now clears stale selection, reports its updating state
and waits for idle before hit inspection. Current full inspector journeys pass.
Intermediate point-hitbox experiments, the incorrect compass accessible-name
assumption and the silent-timeout assertion that originally waited only seven
seconds are retained in `evidence/P06/map-runs/`; they are not fresh full passes.

One original Android full-page screenshot showed an updating map and cleared
selection after its assertions. It is retained, not used as ready-state visual
proof. The [supplemental same-build capture](../../../evidence/P06/map-visual-capture/20261020T081758.283Z/report.json)
used normal rendered actions, retained viewport/inspector images and recorded
before/after capture metrics with the ready status and selected lake preserved.
The transient did not reproduce; its cause remains unconfirmed. No extra full
inventory or physical-device result is inferred from that capture.

## Open acceptance and handoff

All nine complete OG09 scenarios retain their original pending status. Private
actors/ACLs, protected overlays, private-resource view links and complete
tile/feature/release races require later integration. Stable administrative/PIN
data and canonical detail/deletion APIs remain with their source/feature owners.
Gesture/browser matrix completion and the independent minimal client continue
under OG27; physical touch and broad accessibility remain under OG03/OG25.

No actual India coverage, data rights/admission, DEM/imagery, national capacity,
publication, deployment or production readiness is claimed. Existing source
follow-up remains parked; no new human request is introduced. The package and
owner remain `in_progress`, with a separately recorded verified public maps
slice. No whole-unit `mistakes_and_improvements.md` is due. See
[MAP-EXPERIENCE.md](../../../docs/development/MAP-EXPERIENCE.md) for reusable commands
and operator configuration.

[W04 maps-slice final integrity checks](../../../evidence/P06/map-final-checks/20261020T082445.782556Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.

[W04 maps-slice final integrity checks](../../../evidence/P06/map-final-checks/20261020T082532.831146Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.
