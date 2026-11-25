# Custom area maps acceptance (P08-W06)

Run `python3 scripts/areaacceptance/verify.py` for the complete saved-area
root/subpath five-project matrix, native geometry/revisions, current CI and
affected editor/public-map regressions. Use `--reuse REPORT` or `--resume REPORT`
to retain a passing report only when its inputs and artifacts still match. The
runner records which inventories ran and which exact-byte reports were reused.
Acceptance retries remain off; failures and selective reruns stay separate.

The additional rendered journeys use only visible controls. The keyboard case
reaches each operation by Tab (Option+Tab in WebKit's default macOS keyboard
preference) and activates it with Enter: import, invalid
coordinate refusal and correction, validation, save, canonical export and Escape
with focus returned to the opener. Explicit Tab/Shift+Tab wrapping keeps the modal
boundary navigable, including Firefox's final map attribution summary. The finite mobile-emulation workload contains
551 positions including closures, two polygon parts and one hole. It exercises
coordinate alternatives, 44-pixel action heights, save/load/export, style change,
modal reopen and horizontal containment. Chromium records browser heap metrics
and elapsed time as observations, without a device frame or memory budget claim.

An injected HTTP 401 verifies exact draft retention, cleared saved content,
same-key recovery and absence of browser-storage/public-URL disclosure. It does
not establish actual session expiry, reauthentication, account switching or
grant revocation. Those remain deferred with identity and private overlays.
Physical touch and assistive-technology review remain open.

`TestAreaAbuseBeforeNativeWorkOverHTTP` sends real known-length and chunked HTTP
requests to the read-only editor with no native validator. Both validation and
repair must reject raw overflow, any `Content-Encoding` (415; compressed request
bodies are unsupported), duplicate keys, invalid UTF-8, trailing JSON and
excessive vertices/parts/holes before SQL/GEOS. Valid uncompressed imports at
exactly 9,999,999 and 10,000,000 bytes prove the inclusive byte boundary. Existing native tests separately establish accepted
geometry boundaries, statement deadlines, bounded admission, cancellation,
returned pool leases, rollback and save/restart recovery.

Product writes remain unmounted. The disposable fixed-principal integration
fixture, synthetic coverage and emulated clients establish engineering behavior
only. Original scenarios, actual source/India, authenticated product journeys,
physical devices and production gates retain their existing acceptance status.

WebKit keyboard navigation follows [Apple's Safari keyboard guide](https://support.apple.com/en-ie/guide/safari/cpsh003/mac). The test sends native keys; it does not change browser preferences or inject focus.
