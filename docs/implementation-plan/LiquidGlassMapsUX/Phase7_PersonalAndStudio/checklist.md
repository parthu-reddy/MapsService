# Phase 7 checklist

Pitfalls: CP-010, CP-046, CP-054, CP-056, CP-114. Memory: acceptance-evidence review lessons (unknown-ID parity, assert
every oracle). Saved places were approved by the user on 11 December 2026 (INPUT-DECISIONS.md).

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P7.1 · Opus** (after P4.12): Saved places: schema (edit the existing migration set in place), contract, and the
      failing authority tests: owner scope, identical answers for unknown, foreign and archived IDs, revocation, session
      change, cache identity, one active Home and Work, limit of 500.
- [ ] **P7.2 · Sonnet** (after P7.1): Implement store and handlers on the `internal/savedroutes` pattern until those
      tests pass, unedited. Add the native PostGIS test and the cleanup table entry.
- [ ] **P7.3 · Sonnet** (after P7.2): Gateway policies for the new paths on `codex/maps-production-integration`, with
      tests.
- [ ] **P7.4 · Opus** (after P7.2, P7.3): Security review of P7.2 and P7.3 before any interface uses them. Open the
      gateway PR.
- [ ] **P7.5 · Sonnet** (after P7.4, P5.12): Account menu, Your places, Home and Work chips, star pins, and Save on the
      place card.
- [ ] **P7.6 · Sonnet** (after P7.5): Private overlays, private search group and areas at a point. Nothing private is
      requested while signed out. Check why national mode hides a panel before showing it.
- [ ] **P7.7 · Sonnet** (after P7.6, P6.9): Studio mode: tool rail and panels, scope gate, public view restored on exit.
      Delete the stacked panels once moved.
- [ ] **P7.8 · Sonnet** (after P7.7): Update the private and Studio specs. Write the `phase7` checks with planted
      defects. Run the suites and take the screenshots.
- [ ] **P7.9 · Opus** (after P7.8): Review diff, privacy and screenshots, commit, ship through a Sonnet agent, run the
      live journey. `PROGRESS.md` and lessons.

## P7.1 and P7.2: built early, 23 December 2026

Both are built and verified on the local branch `claude/saved-places`. They stay unticked because `liquid_glass_plan.py`
refuses a tick before P4.12: tick them once P4.12 is ticked and the branch is merged.

**Rules of the resource**

- The table is `spatial.saved_places` (migration 0035), with the ledger kind `place` (0005, edited in place). It is in the
  spatial ledger, which areas already use on the live site.
- Only the owner can use a place. The store ignores a grant, and the database refuses to store one.
- Any signed-in account may save its own places (user decision, 23 December 2026). Every other kind still needs an approved
  editor. The first successful save adds the account to the ledger as an unapproved viewer, in the same transaction. The service
  can insert only an issuer and a subject, and never changes an existing row, so a blocked account stays blocked.
- Only the present value is kept, so there is no history of where someone lives. Archived places are kept without an end date.
- The limit of 500 counts active places. A second active Home or Work answers 409 and does not replace the first.
- On an ID, an account that lost access gets the unknown-ID answer. On the collection it gets 403, never an empty list.
- `/resources`, `/search/resources`, export jobs and grants never show a place. The listing skips places: with 120 of them,
  `limit=1` answered 422 `TOO_COMPLEX` before that change.

**Verified**

- `make saved-places-test`: 14 cases on a throwaway PostGIS, including a database restart. It reports `id_parity`.
- 11 planted defects in the owner, revocation, session, archive, limit and cache rules each made the matching case fail. A
  twelfth, dropping the kind check on writes, changed nothing: the place lookup after it gives the same refusal.
- Nine more in the any-account rule, the first-save registration and the service's insert rights: all caught, two of them by the
  `internal/access` unit test only, because the store refuses the same request by itself.
- `load_users_vm.py` is the only job that deletes an owner's rows (searched all Python, shell, JavaScript, Go and SQL). It
  covers the table, and the native test runs its real SQL and compares its list with the foreign keys.
- `make database-test`, `scripts/dbupgrade/probe.py` and its `--rolling-applications` run pass with 35 migrations. They pin the
  number of migrations in integration-only files, which the ordinary Go tests do not run, so the P7.1 commit alone fails them.

**Open**

- **Three suites not run.** `make delivery-test` and `make permissions-test` need the pinned Keycloak image, which is not on this
  Mac, and nothing was downloaded. `make metadata-test` stops before its database part, because the worktree has no
  `apps/web/node_modules`. All three cover shared code this work changed: the resource listing and the access rule. Run them
  before the merge.
- **Staging database.** 0005 changed, so the migrator will refuse the present staging database ("migration history differs from
  embedded build"). It must be recreated before a deploy that contains this branch.
- **Browser types.** `apps/web/src/api-schema.d.ts` must be regenerated (`npm --prefix apps/web run contract:generate`), or the
  `api-types` CI check fails. `apps/web` was being changed by another session.
- **Gateway.** ApiGateway has no policy for these paths yet (P7.3).
- **Erasure.** No route deletes a place for good; archive only hides it. The plan asks for no more.
