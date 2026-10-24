# OG27 — Independent public client implementation

**20 October 2026: P06-W06 public maps slice verified. Full P06-W06/OG27 and
original scenario acceptance remain in progress.** Next: P07-W01 / OG11 postal
code/directory/geometry states and country-qualified APIs. Login/session/private
overlay work stays deferred under the maps-first schedule.

The owning plan/checklist/validation, original milestone/scenario assertions,
maps-first dependency override, automation rule, public hosting/asset/view
contracts, W01–W04 evidence and OG01's actual lessons were read. OG08/OG09 remain
unfinished without whole-unit lessons. The verified W04 public slice supports
this engineering work; the original W05 dependency still gates full acceptance.

## Implemented public consumer and automation

`examples/public-map-client/` is a standalone TypeScript example importing only
the exact pinned MapLibre package, its CSS and local example CSS. It consumes
operator-supplied public style/TileJSON URLs directly. It uses no application
source, API types, sessions, app resource loader or application API. The existing
worker plugin and package installation are build dependencies only. The reusable
contract is [INDEPENDENT-PUBLIC-CLIENT.md](../../../docs/development/INDEPENDENT-PUBLIC-CLIENT.md).

The client supports streets/dark presentation, road/POI visibility that survives
style reconstruction, finite coordinates, UI zoom 0–22, effective camera values,
native detail ending at 14, navigation/scale/attribution and keyboard/resize.
An empty viewport remains usable; its rendered result and the explicit HTTP
200-empty-MVT observation are separate. Dense mode retains every style layer
and renders exactly the independently authored references `osm:way:600` through
`osm:way:727`. These are 128 coincident boundary features, not representative
urban complexity or actual administrative data.

The runner preserves the original standard/density archives and their hashes.
The density display copy adds only declarations for six empty schema layers,
retaining the original extent and every tile byte. Neither original data nor
Go server validation is relaxed. Independent TLS origins, native Go asset and
public servers, and two bounded labelled Martin fixtures exercise the real
public chain. Fixture listeners/containers are removed with exact ownership
checks; pre-existing resources and inactive releases are preserved.

All runtime map requests omit credentials. A harmless HttpOnly canary arrives
through normal HTML navigation and reaches client assets; actual HTTPS ingress
headers establish that it never accompanies public map requests. This raw
server observation is independent of browser request-header redaction. No
account, private access or authenticated-overlay assertion follows from it.

Resources have observable outage/Retry behavior. Unsupported graphics receive
accessible fallback guidance. Native `WEBGL_lose_context` faults in all five
projects recover through rendered Retry with coordinate input and view retained.
Platform faults and read-only measurements are labelled; normal journeys use
rendered controls. No app-state injection is called an end-to-end journey.

## Actual evidence

- [Canonical public-slice proof](../../../evidence/P06/P06-W06/manifest.json).
- `python3 scripts/independentmaps/probe.py`:
  [40/40 final root cells](../../../evidence/P06/independent-runs/20261020T085237.760815Z/report.json).
- `python3 scripts/independentmaps/probe.py --base /maps-service/`:
  [40/40 final subpath cells](../../../evidence/P06/independent-runs/20261020T085717.373570Z/report.json).
- [Three exact final-build visual reviews](../../../evidence/P06/independent-visual-review/20261020T085617.166741Z/report.json).
- [Acceptance receipt and prior state/documents](../../../evidence/P06/independent-acceptance/20261020T090037.610671Z/receipt.json).
- [Raw viewport observations from ten browser cells](../../../evidence/P06/independent-acceptance/20261020T090037.610671Z/viewport-observations.json).
- [Unchanged predecessor/product-CI hash verification](../../../evidence/P06/independent-acceptance/20261020T090037.610671Z/unchanged-evidence-reuse.json).

Each fresh inventory passes eight tests in Chromium/Firefox/WebKit desktop and
Android/iOS emulation, with zero retries/skips/unexpected/flaky results. Each also
passes six actual Go race regression methods, standalone strict type/build,
reproducible asset bundle checks, locked style/schema validation and 48 HTTPS
hash/MIME/CORS/conditional/denied-path/empty-MVT observations. Existing product
map/CI inputs and prior artifacts were verified unchanged; no new foundation,
identity, ingestion, database or whole-product CI execution is claimed.

Every final viewport-stress cell verifies exact dense membership after delayed
viewport work and convergence back to the standard source. Local execution ceilings of 30 s,
256 requests and 32 outstanding page requests pass. Actual cancellation counts
are retained, including zero in some cells. Raw requestAnimationFrame intervals,
initialization samples/p95 and optional JS heap values are observations rather
than GPU timings. Headless/software/emulated results vary widely and do not
establish the adopted physical mobile ≤33 ms p95 or viewport/network workload.
Missing memory APIs stay null. No physical-device performance pass is claimed.

## Failed and superseded attempts retained

Every attempt under `evidence/P06/independent-runs/` remains retained, including
first setup failures, sandbox launch failure, browser failures, selective passes
and superseded complete inventories. They are separate from the two final runs.
The raw commands, input/build/browser hashes, screenshots, traces, console and
network evidence remain available through the canonical artifact inventory.

Initial native startup rejected the one-layer density metadata against the
seven-layer public contract. An early zero-height-extent diagnosis was wrong:
inspection showed a valid stored extent. The final derivative preserves that
extent and adds only empty layer declarations. Initial TypeScript setup also
used a removed `baseUrl` option; the standalone project now uses explicit paths.

Rendered checks found a missing exact select label and a real filter-rebuild
bug: `isStyleLoaded()` was false during `style.load`, so filters were skipped.
The handler now applies filters when layers become available. The controls test
also reused the existing suite's actual compass accessible name after an
incorrect locator failed. The original failed screenshots/traces remain.

The canary experiment showed WebKit hides cookies through both basic and full
browser header APIs while still sending them to client assets. A loopback-IP
experiment alone did not resolve that instrumentation issue. The final oracle
uses raw owned ingress headers, with normal-navigation cookie receipt checked
separately. No cookie jar or application state is injected to produce the flow.

Visual inspection found mobile scale/attribution overlap. Local CSS moves the
scale above wrapped attribution; an independent box-overlap assertion and the
reviewed final mobile capture verify the fix. Superseded screenshots remain.

## Open acceptance and handoff

All original full scenarios retain their prior statuses. T031's authorised
private form/draft assertion, T033's actual mid-tier device/workload/memory
acceptance, complete participating hosting/filter/release procedures and deferred
private overlays/actors remain open. Exact device outputs and missing receipt
status are in [HumanResponsibility](HumanResponsibility/human-responsibility.md).
There is no immediate new user action request or source-follow-up activation.

The original source documents, uploaded data, active-release state, existing
previews, application/identity code, package locks, earlier proof and separate
supplemental plan are preserved. This slice establishes no actual India/source
rights/admission, national resources, production deployment/TLS or production
readiness. W06 and OG27 remain `in_progress` with a separately verified public
maps slice; no whole-unit lessons file is due.

[W06 public-client-slice final integrity checks](../../../evidence/P06/independent-final-checks/20261020T090220.989956Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.

[W06 public-client-slice final integrity checks](../../../evidence/P06/independent-final-checks/20261020T090311.618974Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.
