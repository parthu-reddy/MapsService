# Saved areas in the maps workspace (P08-W05)

The studio saves the exact draft through a bounded client port and displays one
selected canonical saved area on the main map. Loading explicitly replaces the
draft. Acknowledged saves refresh the selected overlay immediately using stable
resource identity and current revision; styles and map retry reconstruct it.
Archived areas disappear from the overlay. Restore retains their canonical data.
Unsaved edits survive lifecycle actions. No basemap archive is rebuilt.

The product edge still leaves `/api/v1/areas` unmounted. A missing adapter reports
unavailable and retains the draft. The only mutation transport in this slice is
`internal/areas/saved_maps_native_integration_test.go`, compiled with integration
tests and exposed only by the disposable owned fixture. It calls the real W04
repository using fixed A/B domain principals and separate capped authority and
validation pools. This is rendered maps engineering, not authentication, a
permission UI, a publication operation or protected-overlay acceptance. No
production service is given an anonymous private-write route.

The client port uses same-origin no-store requests. List pages contain at most
20 summaries and bounded UUID continuations; detail fetches only the selected
record. Save binds a strong resource ETag and a random idempotency key to the
exact submitted body. A committed acknowledgement includes the operation key
and committed revision. The retrieved canonical document is SHA-256 checked;
raw decimal metadata is retained for subsequent edits and export. Geometry and
metrics come from the repository's authoritative validator.

A lost, cancelled, malformed or unavailable save response retains its original
body, ETag and key in the tab. Retry sends that exact operation. A denied
post-commit read also retains that retry identity, while clearing saved detail,
comparison and overlay. No success is inferred from cancellation or connectivity.
Definite validation/precondition rejection leaves the editable draft unchanged.
Saved actions are disabled during unfinished drawing; an older save acknowledgement
cannot replace that in-progress drawing. A late acknowledgement updates the committed overlay but cannot overwrite edits
made after submission. A late reload becomes a comparison if the draft changed.
A stale write exposes Compare latest and explicit Load selected area controls;
there is no automatic overwrite or merge.

Drafts, one pending operation, one comparison and one selected canonical record
remain in tab memory only, with finite request/body/response limits. Responses
stream through the W03 byte cap, requests have a five-second deadline, and
closing cancels work without discarding the pending retry. No private IDs or
payloads enter public view links, localStorage or sessionStorage. Browser reload
requires explicit list and load from the repository. Pending unacknowledged
operations do not survive a full tab reload; there is no durable browser outbox.
Session recovery and grant-epoch revocation remain with the deferred identity
and private overlay stage. W06 retains broader abuse/device acceptance.

Reusable verification:

```sh
python3 scripts/areasaved/probe.py
python3 scripts/areasaved/probe.py --base /maps-service/
python3 scripts/areasaved/verify.py
```

The verifier runs native and root/subpath Chromium, Firefox, WebKit, Android and
iOS emulation inventories plus affected editor/map/postal/search/directions,
foundation, CI and lifecycle/packaging regressions. `--resume REPORT` reuses only
passing exact-current inputs/artifacts and retains first failures separately.
Native fixed-principal permission denials and injected browser read denials do
not prove authenticated grant revocation. Tiny synthetic coverage and local TLS
exceptions establish no source rights, actual India, devices or production gate.
