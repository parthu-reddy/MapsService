# P15-T005 derivative matrix — 26 November 2026

Baseline MapsService `main` `2d45345`. Built from that source with IdentityService `6079315` and ApiGateway `c2cbdb1`
(the branch tip `33ef230` adds one gateway test only). No Maps or Java source change was needed.

## Result

| Target | Outcome |
|---|---|
| **P15-T005** | **Passed** on a fresh owned stack ([receipt](../../../evidence/P15/scenarios/P15-T005/p15-t005-derivatives/manifest.json)) |

- **Ledger:** 466 → **467/507** scoped, 127 → **128/168** delivery, 41 → **40** open.
- Target choice and the reasons the other open rows are not ready: [PREFLIGHT.md](PREFLIGHT.md).
- Every receipt keeps `production_ready=false`.

## What the procedure exercised

`harness/derivatives.py`, reusing the previous batch's `runtime.py` unchanged for its client, actors, SQL, grant and
credential helpers.

- **Actors (8):** anonymous, viewer, editors A and B, publisher (password factor), revoked session, expired credential,
  machine client.
- **Fixtures:** A's private area at a polygon no other fixture uses (two revisions), its metadata record, a saved route,
  an executed export job; a second area of A granted to the viewer (read, export) with the viewer's own executed job;
  the publisher's published-then-withdrawn note; B's own area and record.
- **Derivatives:** resource and area direct, history and export; resource tile; area overlay tile; area inspection;
  area-metadata list; metadata direct, revision and history; saved route, revision and inspection; job enqueue, status,
  execute and download; withdrawn public projection; search; resource and job lists; rebinding (metadata subject on
  create and on replace, spatial-relation candidate); machine worker execution.
- **Oracles:**
  - each refusal equals the same actor's answer for an unknown ID (status and normalized body), carries no private
    value, and leaves persisted state unchanged;
  - every ID-addressed request is sent with two organisation header values and must be byte-identical;
  - unrelated actors' resource lists, job lists and searches, followed through every cursor page, are identical before
    and after A's private records exist; searching for any private term equals a search that matches nothing;
  - the overlay tile over the private polygon is unchanged for everyone but A, and A's control changes;
  - public TileJSON, basemap tile (including the one over the private polygon), style and capabilities are
    byte-identical before and after;
  - the withdrawn note's public projection equals the unknown-ID answer on two consecutive reads;
  - revoking the viewer's grant makes every derivative of that area, and the viewer's own job result, equal absence;
  - a machine worker executes A's job without receiving its result, and only A can download it;
  - every private 200 says `no-store`; nothing protected says `public` or `max-age`.

## Guard proofs

Each planted defect, on the iteration stack, turned the run red at the intended oracle (`mutation-*.log`):

| Planted defect (`P15_T005_MUTATION`) | Failed at |
|---|---|
| stray B read grant on A's private area, before the list snapshots | unrelated-actor list/search comparison |
| the same grant, before the matrix | first B matrix cell (`direct/resource`, 200 instead of absence) |
| the same grant, before the overlay comparison | B's overlay tile changed |
| the withdrawn note re-published through the product | withdrawn projection read (200, not the unknown-ID 404) |

A raw database flip of the note to published was refused by the deferred `spatial.guard_metadata_head` trigger, so
that defect cannot exist; its log is kept as `mutation-after-withdraw-refused-by-db-trigger.log`.

## Oracle corrections (retained first failures)

All were the harness's errors, each read in source or on the wire before changing:

- `runtime-1.log`: the saved-route create answers an `access.Receipt` (`resource_id`), not `id`.
- `runtime-2.log`: list and search bodies differed between identical calls. Every page carries a `next_cursor` sealed
  with a fresh nonce, even on a one-item page. The digest now blanks cursor values, and the snapshot follows every
  cursor and compares the items themselves.
- `runtime-3.log`: area inspection serves the current revision only (`metadata.EnrichPrivateArea`); A's area was at
  revision 2.
- `runtime-4.log`, `-5.log`: inspection reports a per-request `effective_at`; the digest blanks it.
- `runtime-5.log`/`-6.log`: the owner's own enqueue is a real mutation (a new job each call), so owner mutations are
  covered by the fixture controls (202/200) instead of an invariance cell.
- `runtime-6.log`, `-8.log`: history bodies carry only ids and hashes; the canary set gained the remaining fixture ids,
  and metadata history (revision rows only) is not required to carry one.
- `runtime-7.log`: the fixed publisher phone hit IdentityService's per-phone OTP window (`RATELIMIT:INITIATE:<phone>`).
  During iteration only, that one counter in the owned Redis was cleared before each further run
  ([fixture-reset-1.txt](fixture-reset-1.txt)). The evidence run used a freshly built stack with no reset, and no
  product limit was raised (CP-056).

## Evidence run

One run on a freshly built stack: see `final-*/` (report, exact image ids in `runtime.json`, log) and the cleanup
receipt [cleanup.json](cleanup.json). The iteration stack's receipts are `runtime-iteration.json` and
`cleanup-iteration.json`.

## Gates

- No product source changed, so no Go, Java or web suite was affected.
- `make contracts-test` and `make contracts-check` passed once after the evidence run
  ([test](contracts-test-1.log), [check](contracts-check-1.log)).
- `acceptance_batch.py --finish`: exit 0, batch complete, 1 audited pass ([finish-1.json](finish-1.json)). Appending one
  byte to the receipt's observations turned it to exit 1; restoring the bytes returned exit 0.
- Evidence run `20261126T013122Z`–`013429Z`, 267 matrix cells and 7 rebinding cases in 186.5 s; the stack was then
  removed with nothing left ([cleanup.json](cleanup.json)). The shared `maps-local-identity` stack kept its 11 healthy
  containers.

## Applicable pitfalls

CP-037, CP-046, CP-047, CP-048, CP-049, CP-050, CP-053, CP-056, CP-058, CP-061, CP-062, CP-063. New: CP-065
(nonce-sealed cursors and per-request instants in representation comparisons).
