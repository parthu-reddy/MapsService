# Phase 12 validation

Programmatic only. `scripts/deploy/national_services_check.py` (to be written first, then run before and after every
change; it must fail against the site as it is on 3 Dec 2026). Each check is a named boolean in a receipt under
`evidence/deploy/oracle-staging/national/`; exit 0 only when all pass.

Through the public hostname (production chain, CP-077):
- `bootstrap`: `GET /api/v1/release/bootstrap` → 200 JSON, `version: 1`, `base` equal to the path `/api/v1/release/` (the browser resolves it against its own origin; corrected 3 Dec 2026, the release bootstrap contract is a path, never an absolute URL).
- `pin_lookup`: for a stratified sample of 36 PINs from `postal-geometry/.../index.json` (one per state/UT where
  present, chosen by a fixed seed, plus 560016), the postal endpoint returns that PIN and a geometry whose position
  count and bounding box equal the index row (independent of the server code: computed from the index file).
- `pin_neighbours` and `pin_at_point`: for the same sample, neighbours are a superset-consistent set computed from the
  index's shared edges; the PIN's interior point resolves back to it.
- `place_search`: 30 settlements drawn from `compact-places/places.ndjson` by fixed seed are found by name, with the
  returned point within 1 m of the file's point.
- `route_interstate`: Delhi→Bengaluru car route length within 0.5 % of the recorded 2,172,322 m; three more pinned
  pairs from the 29 Oct samples match their recorded lengths within 0.5 %.
- `release_headers`: every answer carries `X-Maps-Release` equal to the bootstrap pin (the browser refuses otherwise).
- `capabilities`: postal, routing and search `available: true`; editing/terrain unchanged.
- `attribution`: ODbL notice for routing/places; the postal source's licence notice.
- `limits`: an over-limit route (vertices/time) is refused with the documented code, not a 5xx.

On the VM (`remote.run`, no values printed):
- `artifacts`: SHA-256 of every shipped file equals its manifest.
- `memory`: each new container's peak RSS under its limit after the sample run; host free memory ≥ 4 GiB.
- `restarts`: release and valhalla at 0 restarts.

Guard proofs (each seen red, then reverted, CP-066): a postal manifest with a non-admitted source hash is refused by
`national_services.py prepare`; a tampered graph file fails `artifacts`; removing the gateway policy fails `bootstrap`.
Unit tests: `go test ./internal/releasestartup ./internal/edge`, `python3 -m unittest discover -s tests/deploy`.
No end-to-end browser suite (user rule).
