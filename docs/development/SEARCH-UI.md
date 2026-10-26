# Search and route endpoint candidate

The configured public-map workspace has submit search, exact PIN/coordinate
dispatch, reverse lookup from an explicit coordinate or map click, and the
owned category subset within 1,000 metres of an explicit centre. Nothing
requests location permission automatically. The existing Locate control is
optional; manual discovery remains available after a location failure.

Suggestions appear after submit. Advanced prefix autocomplete remains
unavailable; there is no prefix endpoint or public-provider proxy. English
fixture ranking remains the explicit inactive W04 candidate. Additional
languages and actual-source corpus review remain parked.

Selecting a result resolves its typed source ID again and verifies the full
release/source/index context, geometry, label and address. Missing, changed,
unsupported and malformed details clear selection instead of substituting a
different object. Only a covered canonical Point has a place-derived route
endpoint; a PIN/polygon/line has no invented centroid. An explicitly entered
coordinate can become an endpoint after postal coverage validation.

Use as start/destination retains the selected label, typed ID, search release
and exact coordinate with that stop. Later search responses cannot replace it.
Reordering moves its identity with the stop; editing coordinates or map picking
changes it to a manual stop. Directions show requested coordinates separately
from the actual routed path's first/last coordinates. No compatibility between
search and tile release IDs is inferred: search provenance remains visible, and
the routing backend independently validates its own graph/profile/coverage.

Each operation aborts its predecessor and has an epoch guard and eight-second
deadline. Input edits, clear, cancel and unmount invalidate pending results;
late success/failure cannot restore them. Responses have a streaming 1 MiB cap,
checked typed identities and a 20,000-vertex display budget. Public discovery
fetches omit cookies, use no-store and send no referrer. Query and selected stop
state are tab memory only, absent from URL/history and persistent storage;
reload clears them. Public view links can contain bounded release-qualified
PIN, source-feature and tile references; see [MAP-WORKFLOWS.md](MAP-WORKFLOWS.md).
Search queries and route-stop inputs remain excluded from links and persistent
storage. No credentials or private payloads enter public links.
Canonical OSM source IDs remain decimal strings of at most 19 digits, matching
the discovery candidate API and Go query boundary. Native routing edge IDs have
their own independent contract.

Source strings render as React text. Confidence stays unassessed, ambiguity
unresolved and addresses unverified. Empty, unavailable, known PIN without
geometry, outside coverage, missing feature and stale source states differ.
POI results say they are an incomplete owned subset; additional matches require
narrowing the query rather than implying exhaustive discovery.

## Reusable validation

```sh
node --test tests/map/discovery.test.mjs tests/map/directions.test.mjs
python3 scripts/searchui/probe.py --project chromium-desktop
python3 scripts/searchui/probe.py
```

The selective development command is distinct from the complete five-project,
root/subpath inventory. The runner uses a tiny self-authored source extending
the W04 fixture with two same-name points on the routing canary. Its own private
Nominatim/PostGIS container imports/freezes that exact input; the W02/W03/W04
native inventories and corpus metrics rerun on this expanded fixture. A separate
owned Valhalla/PostGIS composition checks all 90 profile cases and native
directions before real browser controls select and route the second source
result. Failure evidence, input/binary/browser hashes, network/console logs,
screenshots and traces survive. Fixture controls exist only in integration
tests and never enter product binaries.

Candidate endpoints remain unmounted by default product services. These checks
cannot establish source admission/rights, actual India coverage, independent
relevance judgments, authenticated private search, physical-device behavior or
production readiness. Original full work-package/scenario gates stay open.
