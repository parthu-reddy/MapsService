# Explicit road selection — P10-W02

The workspace road selector starts closed and sends no road request until an
explicit action. Open it, refresh the accessible road list, choose a durable road,
and load its pinned catalogue. Same-name roads retain different UUIDs; names and
map proximity never create a grouping. The list uses current routing authority
before its 20-item page limit and exposes no hidden count.

Choose an ordered section, a partial interval, one point or the whole mapped
road. Add directed intervals in traversal order, removing any unwanted interval.
Percentages permit four decimal places and become integer edge millionths without
floating-point rounding. Reverse edges run from higher to lower canonical
percentages. Point scope has zero radius. Both-direction scope applies only to
these exact physical segments, carriageway and level. Whole-road scope includes
all configured physical segments for this road; it does not discover national
road topology or fill gaps in a partial catalogue.

Preview before saving. The server checks exact graph/profile/full-catalogue pins,
current road access, edge continuity and anchors on the canonical curved shape.
The clipped orange overlay and expandable identity/scope show the chosen extent.
Review-required candidates stay visibly distinct and never become approved
matches through confidence alone. They remain private draft records.

Saving uses routing-owned `Store.CreateSection`, with current road/actor rights,
immutable revisions, audit/outbox and actor/operation-scoped retry receipts. The
UI retains an identical operation key/body after uncertain delivery; it disables
edits until a retry resolves that outcome. A later fetch rechecks current road and
section access. Cancelled/superseded responses cannot replace the draft. Denial
clears protected geometry. Closing preserves the local draft but hides its map
geometry; public view links contain no road selection or section reference.
Saved section references can be pasted into the selector to reload exact bytes.

`roads.Handler` accepts `/api/v1/roads/catalog`, `catalog/{roadID}`, `preview`,
`sections` and `sections/{sectionID}`. It requires a trusted in-process principal,
rejects caller-supplied authority, duplicate/unknown/trailing JSON, stale pins,
numeric edge IDs, unsupported encoding and malformed coordinate dimensions.
Requests use a 65,536-byte envelope; responses are bounded in the browser as they
arrive. All handler responses are private/no-store. The browser bounds each
request at six seconds and cancels stale work. The fixture HTTP server and
existing transaction timeouts bound native work independently.

This adapter remains unmounted in default product binaries. The fixture uses an
owned database, fixed verified principal, a retained hash-checked tiny native
curved catalogue and actual road domain storage. Browser actions perform real
HTTP/storage operations; they do not run a native route calculation per request.
The native bridge, matching/review tests, browser fault injections and physical
or authenticated product acceptance remain separate evidence scopes.

```sh
# All six journeys, five pinned projects and both URL bases; immutable attempts.
GOMAXPROCS=2 python3 scripts/roadselection/matrix.py \
  --native-bridge evidence/P10/native-road-runs/20261023T020329.367850Z/results

# Focused rendered retry; does not replace the full matrix.
GOMAXPROCS=2 python3 scripts/implementation/probe_roads.py \
  --native-bridge evidence/P10/native-road-runs/20261023T020329.367850Z/results \
  --browser --project chromium-desktop --grep 'lost|cancelled'

node --test tests/roads/client.test.mjs
```

The runner preserves input snapshots/hashes, pinned browser/image/binary IDs,
HTTP/console/network records, failure screenshots/traces/video, current viewport
and selected-curve images. Owned fixtures are labelled and removed separately
from retained evidence. It independently reads browser-created canonical bytes,
then checks every captured section after real database/process restart. Fault
responses are platform injections; they do not prove genuine session revocation.

General native enumeration and missing-opposite/closed-loop breadth, downstream
saved-path/enrichment/control/release composition, full original scenarios,
authenticated private integration, actual source/India coverage, physical devices,
operator deployment and production acceptance remain open. Whole-unit lessons
are due only after OG20's complete applicable acceptance finishes.
