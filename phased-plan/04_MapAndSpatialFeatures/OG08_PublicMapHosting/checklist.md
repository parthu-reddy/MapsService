# OG08 — Implementation checklist

**Priority — 20 October 2026:** this is the active maps-first work. P06-W01/W02/W03 are locally verified on tiny owned fixtures. Continue with
OG09 P06-W04. Public maps work does not
wait for new login/session development. Follow [the maps-first schedule](../../../docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md);
private overlay/identity integration stays at the end. No new application result
is claimed by this scheduling amendment.


**State:** P06-W01/W02/W03 locally verified in synthetic engineering scope; whole-unit acceptance remains open. See [implementation.md](implementation.md).

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [x] Resolve prerequisite contracts/environment and independent tiny synthetic fixtures for W01. Actual-source/hosting/full scenario gates remain open.

## Work packages

- [x] **P06-W01 — Implement tile schema/profile and reproducible regional archive build**
  - [x] Acceptance: Representative tiles contain expected layers, IDs and geometry on the declared synthetic schema.
  - [x] Retain actual invocation, versions, observed results and evidence: [canonical proof](../../../evidence/P06/P06-W01/manifest.json).
- [x] **P06-W02 — Configure Martin public sources, versioned hosting URLs, ingress, TileJSON, encoding, CORS and cache headers**
  - [x] Acceptance in scoped native engineering: read-only role, public schema/TileJSON agreement, correct 200/206/304 and no private catalogue leakage. Final style/client agreement follows W03/OG27.
  - [x] Retain actual invocation, versions, observed results and [canonical proof](../../../evidence/P06/P06-W02/manifest.json).
- [x] **P06-W03 — Bundle streets/dark styles, fonts, glyphs, sprites and attribution**
  - [x] Scoped acceptance: no runtime third-party map/font fetch; reviewed Hindi/Kannada/Latin glyph fixtures render in five pinned browser projects at root/subpath.
  - [x] Retain actual invocation, versions, observed results and [canonical W03 proof](../../../evidence/P06/P06-W03/manifest.json).

## Primary scenario execution

- [ ] `P06-T001` — Each agreed basemap layer has decoded fixture content; execute all variants.
- [ ] `P06-T002` — Archive build repeat records reproducible input lineage; execute all variants.
- [ ] `P06-T003` — Tile buffer preserves seam-crossing geometry and labels; execute all variants.
- [ ] `P06-T004` — Valid empty tile is renderable rather than mistaken for corruption; execute all variants.
- [ ] `P06-T005` — Dense tile preserves mandatory boundaries under declared limits; execute all variants.
- [ ] `P06-T006` — Dynamic SQL uses current committed data under prepared plans; execute all variants.
- [ ] `P06-T007` — XYZ and TMS addressing cannot invert the map; execute all variants.
- [ ] `P06-T008` — PMTiles byte ranges retain exact immutable offsets; execute all variants.
- [ ] `P06-T009` — Unsatisfiable and malformed ranges follow declared contract; execute all variants.
- [ ] `P06-T010` — MVT encoding negotiation does not double compress; execute all variants.
- [ ] `P06-T011` — Conditional asset request returns correct 304 identity; execute all variants.
- [ ] `P06-T012` — Independent second-origin client loads complete asset chain; execute all variants.
- [ ] `P06-T013` — Unapproved origin cannot receive private credentialed overlays; execute all variants.
- [ ] `P06-T014` — Public Martin catalogue exposes no private sources or credentials; execute all variants.
- [ ] `P06-T015` — Styles and required Indian scripts render from local assets; execute all variants.
- [ ] `P06-T016` — Missing glyph or sprite shows explicit recoverable failure; execute all variants.
- [ ] `P06-T017` — Terrain and imagery capability state is truthful; execute all variants.
- [ ] `P06-T020` — Equivalent filter order produces equivalent cache identity; execute all variants.
- [ ] `P06-T032` — Archive outage and corrupt candidate do not mutate active bytes; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

## Maps-first scheduling amendment — 20 October 2026

Priority: P06-W01 → P06-W02/P06-W03 → P06-W04.
Remaining login/session development and product integration are deferred to the end.
- [ ] Implement and verify the maps work above; planning checks are not application acceptance.

Eight native archive inventories, ten public-hosting inventories, forty fresh asset browser cells and four asset native Go methods pass. Full primary scenario checkboxes remain pending their integrated preconditions. Next: OG09 P06-W04.
