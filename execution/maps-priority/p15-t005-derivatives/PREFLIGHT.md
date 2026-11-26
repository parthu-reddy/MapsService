# P15-T005 derivative matrix — delivery preflight (26 November 2026)

Baseline: MapsService `main` `2d45345`. Frozen ledger 466/507 scoped, 127/168 delivery, 41 open. No production
readiness, data-rights or publication-retention admission is claimed.

## Target choice

The 41 open rows were read against their original procedures and the mounted source (`internal/edge/*.go`).

| Scenario | Decision | Evidence read |
|---|---|---|
| **P15-T005** | **Selected.** Every derivative it names is mounted on the combined Java/Go path. | `internal/edge/areas.go` (areas, overlay, metadata, resources, tiles, search, history, export, jobs, relations, inspection); `internal/edge/routing.go` (saved routes) |
| P15-T024 | Not ready. Its step renders a second-origin client, and its machine credentials have no issue/rotate/revoke interface: rows are written by operators only (`0006_delivery_jobs_and_machines.sql` grants `maps_spatial` SELECT). MC-01 decision D08 is open. | `internal/delivery/jobs.go:277`, MC-01 README |
| P08-T041, XC-T002 | Not ready. Both need an outbox consumer. `access.Store.Dispatch` has no product caller, only tests. | `internal/access/mutation.go:114`, structural search for `.Dispatch(` |
| P09-T029 | Not ready. Editor route calculation is not mounted on the edge; only public routing exists. | `internal/edge/routing.go` |
| P14-*, P15-T011/12/20/30/31, XC-T020 | Need an admitted deployed or measured environment. | ledger `blocked_by` |
| P13-T025/T028, P15-T007 | Blocked as before (admitted-source QA chain; staging). | previous batch blockers |

## Procedure (verbatim original)

- Precondition: the actor × operation × visibility matrix covers direct/list/tile/search/export/history/route/rebinding/jobs.
- Step: enumerate IDs and change tenant/resource context for all actor types.
- Expected 0: resource grants govern every derivative, not just the frontend or the resource detail page.
- Expected 1: no private attribute, geometry, existence count, job result or withdrawn note leaks in public responses or cache.

## Oracles

- **Refusal equals absence (CP-049).** For each actor and each ID-addressed derivative, the answer for the real private
  ID must equal, in status and normalized body, the same actor's answer for a random unknown ID. Canaries (attributes,
  names, IDs, a unique polygon's coordinates) must be absent from every refused body.
- **Existence count.** Search for a private canary must give the same bytes as a search for a term that matches nothing.
  Lists must not contain the private IDs.
- **Tiles.** The overlay tile over the private polygon must be byte-identical for every non-authorised actor to their
  answer before the polygon existed. The public basemap tile there must be unchanged.
- **Jobs.** Enqueue, status, execute and download of another actor's job equal the unknown-job answer; a viewer's own
  job result is refused after its grant is revoked (resource context change).
- **Rebinding.** A metadata subject or relation candidate naming another actor's private area equals naming an unknown
  area, and changes no persisted state.
- **Withdrawn note.** After withdrawal, the public projection equals the unknown-ID answer and nothing names it.
- **Tenant context.** Every ID-addressed read is repeated with two organisation header values and must not change.
- **Cache.** Every 200 that carries private data says `no-store`; nothing protected says `public` or `max-age`.
- Persisted-state deltas are counted for every refused mutation.

## Runtime and reuse

- Owned Compose project `maps-review-javacombined` (no containers present at start), fresh volumes and OTP identities,
  `heavy_concurrency=1`.
- `harness/stack.py` is the previous batch's stack with only its evidence paths moved here; the previous batch's
  receipts pin its `stack.py`, `runtime.py` and `runtime.json`, so none of those are edited (CP-048).
- `runtime.py` from the previous batch is imported unchanged for its client, actors, SQL, grant and credential helpers.
- Sources: Maps `2d45345` (plus any change this batch needs), IdentityService `6079315`, ApiGateway `c2cbdb1`. The
  ApiGateway branch tip `33ef230` adds one test only, so the built gateway is the same code.
- Expected runtime: about 10–15 minutes for builds and stack start, then 2–4 minutes for the matrix.

Applicable pitfalls: CP-037, CP-046, CP-048, CP-049, CP-050, CP-053, CP-058, CP-061, CP-062, CP-063.
