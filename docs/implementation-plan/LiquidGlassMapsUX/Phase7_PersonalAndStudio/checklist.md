# Phase 7 checklist

Pitfalls: CP-010, CP-046, CP-054, CP-056, CP-114. Memory: acceptance-evidence review lessons (unknown-ID parity, assert
every oracle). Saved places were approved by the user on 11 December 2026 (INPUT-DECISIONS.md).

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P7.1 · Opus** (after P4.12): Saved places: schema (edit the existing migration set in place), contract, and the
      failing authority tests: owner scope, identical answers for unknown, foreign and archived IDs, revocation, session
      change, cache identity, one active Home and Work, limit of 500.
- [x] **P7.2 · Sonnet** (after P7.1): Implement store and handlers on the `internal/savedroutes` pattern until those
      tests pass, unedited. Add the native PostGIS test and the cleanup table entry.
- [x] **P7.3 · Sonnet** (after P7.2): Gateway policies for the new paths on `codex/maps-production-integration`, with
      tests.
      Built 23 December 2026: ApiGateway `af88da5`, merged in pull request 13.
- [x] **P7.4 · Opus** (after P7.2, P7.3): Security review of P7.2 and P7.3 before any interface uses them. Open the
      gateway PR.
      Reviewed 23 December 2026: owner-only access, first save, blocked accounts, unknown-ID answers, limits, body sizes, caching and logs.
      No code change needed. Both access suites passed the same day, first time, one after the other: `make permissions-test` 10 of 10
      (`evidence/P05/permission-runs/20261223T115228.446418Z`) and `make delivery-test` 18 of 18
      (`evidence/P05/delivery-runs/20261223T115438.120884Z`). They cover the general access rules with migration 0036 in place; the places'
      own rules are tested in `internal/savedplaces`. Gateway pull request 13 is merged and live. Two facts for P7.5: removing a place only hides it, so
      the page says "Removed from your places", never "Deleted"; and hidden places do not count towards 500 and are never cleared.
- [ ] **P7.5 · Sonnet** (after P7.4, P5.12): Account menu, Your places, Home and Work chips, star pins, and Save on the
      place card.
- [ ] **P7.6 · Sonnet** (after P7.5): Private overlays, private search group and areas at a point. Nothing private is
      requested while signed out. Check why national mode hides a panel before showing it.
- [ ] **P7.7 · Sonnet** (after P7.6, P6.9): Studio mode: tool rail and panels, scope gate, public view restored on exit.
      Delete the stacked panels once moved.
- [ ] **P7.8 · Sonnet** (after P7.7): Update the sign-in, saved-place and Studio specs for the main checks in `validation.md`, run them once and take the pictures. List the rest as not tested.
- [ ] **P7.9 · Opus** (after P7.8): Review diff, privacy and pictures, commit, ship through a Sonnet agent, one staging check. `PROGRESS.md` and lessons.
      Shipped 23 December 2026 at `ba347ff28`, after the gateway on its own at `98cabc14b`. The live main checks passed 20 of 20, once:
      the sign-in form opens, and saved places answer 401 when signed out. The user then signed in on the live site, saved Home and removed it: "It worked"
      (23 December 2026, by the user's report). Not tested by anyone: Studio and private search with a real account.
      P7.5 to P7.9 are done but unticked: P7.5 follows P5.12, which waits for U3 (P5.7).

## P7.1 and P7.2: built early, 23 December 2026

Both are on staging since `6cd5e1888`. Nothing reaches them yet: the gateway has no policy (P7.3) and the page no control (P7.5).

**Rules of the resource**

- The table is `spatial.saved_places` (migration 0035), which also adds the ledger kind `place`. It is in the
  spatial ledger, which areas already use on the live site.
- Only the owner can use a place. The store ignores a grant, and the database refuses to store one.
- Any signed-in account may save its own places (user decision, 23 December 2026; migration 0036). Every other kind still needs an
  approved editor. The first successful save adds the account to the ledger as an unapproved viewer, in the same transaction. The
  service can insert only an issuer and a subject, and never changes an existing row, so a blocked account stays blocked.
- Only the present value is kept, so there is no history of where someone lives. Archived places are kept without an end date.
- The limit of 500 counts active places. A second active Home or Work answers 409 and does not replace the first.
- On an ID, an account that lost access gets the unknown-ID answer. On the collection it gets 403, never an empty list.
- `/resources`, `/search/resources`, export jobs and grants never show a place. The listing skips places: with 120 of them,
  `limit=1` answered 422 `TOO_COMPLEX` before that change.

**Verified**

- `make saved-places-test`: 14 cases on a throwaway PostGIS, including a database restart. It reports `id_parity`.
- 11 planted defects in the owner, revocation, session, archive, limit and cache rules each made the matching case fail. A
  twelfth, dropping the kind check on writes, changed nothing: the place lookup after it gives the same refusal.
- `load_users_vm.py` is the only job that deletes an owner's rows (searched all Python, shell, JavaScript, Go and SQL). It
  covers the table, and the native test runs its real SQL and compares its list with the foreign keys.
- `make database-test`, `scripts/dbupgrade/probe.py` and its `--rolling-applications` run pass with 35 migrations. They pin the
  number of migrations in integration-only files, which the ordinary Go tests do not run, so the P7.1 commit alone fails them.

**Open**

- **Two suites not run.** `make delivery-test` and `make permissions-test` need the pinned Keycloak image, which is not on this
  Mac, and nothing was downloaded. Both cover shared code: P7.2 changed the resource listing. They were not run before the ship either: run them before P7.4.
- **Staging database.** Nothing is recreated: 0005 is unchanged, 0035 replaces its kind check and 0036 adds the first-save rule (changed at the merges, 23 December).
- **Gateway.** The policies are ApiGateway `af88da5`, merged in pull request 13 (P7.3).
- **Erasure.** No route deletes a place for good; archive only hides it. The plan asks for no more.

## Why the live site hides three panels (read for P6.7 and P7.6, 23 December 2026)

Read in the source, not tried on the live site. `Levels.tsx` hides all three behind `!release`.

- **Saved routes: a server part is missing, so they stay hidden there.** Saving needs the ticket `save_selection`, which `internal/savedroutes` checks against
  `runtime.Selections`. Only `internal/routing/directions.go` issues it. The live site's directions come from `internal/nationalrelease`, which has no such
  field. A Save action on the live route card needs a server change first.
- **Analyses: the same.** They are served by `internal/routing`; `internal/nationalrelease` has no analysis route.
- **Relations: the service is mounted** in `internal/edge/areas.go` for a signed-in caller. The plan keeps it where its scopes allow, in Studio.

## P7.5 record, 23 December 2026

Built and reviewed. Its line stays open because it waits for P7.4 and the shared ship (P5.12); the plan check refuses an earlier tick.

- Unit tests, build and type check pass. **Not seen in a browser, and not tried against the real service:** that is P7.8.
- **Signing out also takes a saved place out of the directions, the place card and the dropped pin.** A tab that is only hidden keeps
  them, so that a phone put away does not lose the way home. Tested with the
  real session controller for signing out, a session ended elsewhere and another account (`session-controller.test.mjs`); an ordinary place stays.
  With the clearing skipped, 4 of the tests failed. What the tests do not cover is the few lines in `Levels` and `DirectionsLevel` that call it.
- Opening a saved place without a map feature drops a pin there, so its position goes to the address and PIN lookups, as for any pin.
- The account name is not shown: the browser session carries only the account's ID.

## P7.6 record, 23 December 2026

Built and reviewed; its line stays open because it waits for P7.5. Unit tests, build and type check pass. The card, the shape on the map
and the "Check access" toast were not seen in a browser, and the real service was not tried.

- **"Your stuff" is last in the suggestions,** so a late private answer never moves a public one. A PIN or a coordinate is never sent to it.
- **Private search needs public search:** where place search is off, there is no field to type in.
- **For P7.8:** `tests/e2e/private-projections*` and `maps-live/{lifecycle,hostile-content,boundaries,p05-authorization}` still use the old panels.

## P7.7 record, 23 December 2026

Built and reviewed; its line stays open because it waits for P7.6 and P6.9. Unit tests, build and type check pass. The layout, the rail's
focus and the drawing colours were not seen in a browser.

- **Studio is open to every signed-in account.** The browser session carries no role, so the page cannot tell an editor from anyone else. The
  server still refuses a write without permission. An editor-only entry needs the server to say who is one.
- **The area studio keeps its own full-screen dialog and map.** The plan wanted drawing on the main map; moving it would risk its tested
  limits, so it was only restyled.
- Leaving Studio restores the public view only when the private focus began there. A signed-out visitor can no longer draft an area.
- Compare now also shows on the live site, where its service is mounted. Analyses stay hidden there.
- `panels_rehoused` in `liquid_glass_ux.py` names the new panels.

## Main checks for P7.8, 23 December 2026

Its line stays open because it waits for P7.7.

- **Pass (Chromium):** save Home, see it as a shortcut after a reload, directions home, open and close Studio, sign out and find Home gone from the
  directions, remove Home. Signed out, the page asks for nothing private.
- **The account and the places came from a stand-in in the test browser.** The real service, the gateway and real permissions were not tried:
  `make permissions-test` and `make delivery-test` wait for the Keycloak image.
- **Found and fixed:** the Save control was drawn once more at every redraw of a place card, because it shared its key with "About this data"; the
  first hint lay on the "Directions home" shortcut and took its clicks.
- The older browser specs still name controls that are gone; they were not updated and not run, and are listed in `HANDOVER.md`.
