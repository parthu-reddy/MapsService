# Handover: Liquid Glass Maps, phase 3 — 22 December 2026

Phase 3 is built, tested, committed on `claude/liquid-glass-phase2-6b177c` and merged with `main` at `d267d00be`. It is **not pushed or
deployed**. The repository is private.

## State

- P3.1 to P3.8 are ticked in the [checklist](Phase3_FastStartAndServing/checklist.md). P3.9 is open: ship, deploy the gateway, measure.
- The gateway change (P3.3) is local commit `8ad37f8` on `codex/maps-production-integration` in
  `MapsDependenciesClones.nosync/ApiGateway`. It is not pushed and has no PR.
- Checked after the merge: Go vet and all Go tests; 65 Python files in `tests/foundation`, `tests/deploy` and `tests/contract` (two need
  `PYTHONPATH=tests/foundation`); 232 JavaScript tests; type check; contract check; repository guard; kit check; sign-in browser tests 25 of 25.
- Checked before the merge: the other browser suites, including the start-up page 70 of 70 in five profiles. The first failures and the
  selective reruns are in the checklist. The workflow runner reported `inputs changed during run` because a test file was edited meanwhile;
  its 13 tests passed. The merge brought the new kit pin and no other change to the app.

## Not run

- `scripts/e2e/run.py` (general specs): needs a prepared cartographic preview. It does not use `apps/web`.
- `scripts/e2e/session_recovery.py`: its pinned Keycloak image is not on this Mac. Phase 3 changed how `Account.tsx` loads the sign-in sheet.
- `maps_session.py` could not open its own tunnel (no pinned cloudflared in this worktree); its tests ran on a local HTTPS address instead.

The user was promised a question before a ship without the first two. It has not been asked yet.

## Secret scan

`history_secrets.py` on the merged history: 117 pattern matches. The matched text was looked at, cut to 34 characters: placeholders, field names,
code that generates random passwords, and two Spring Boot "generated security password" values in old local start-up logs. None looks like a
live credential. The one match in a file version phase 3 adds is a test placeholder in `tests/map/workflows.test.mjs`.

## Next steps

1. Get the user's answer on the two suites that were not run.
2. Fetch; if `main` moved, merge and rerun what that affects. Push to `main`, and update the main checkout, which holds changes of others.
3. In the main checkout: `scripts/deploy/validate_plan.py` (passed on `d267d00be`), then
   `python3 scripts/deploy/ship_public.py --user-confirmed` in the background. The user approved one public window of up to 40 minutes for these
   images on 22 December ("Yes, make it public"); it is unused. Confirm the repository is private again and record the times.
4. Record the ID of the foundation-checks run this starts. The pipeline work compares it with its 157 s baseline.
5. After Maps is live: push `8ad37f8`, open the PR with its comment, deploy the gateway. The default branch is not merged from here.
6. Measure staging with `scripts/testing/ux_baseline.mjs`, then `scripts/testing/liquid_glass_ux.py phase3 --report FILE`. Two of its six checks
   pass on a local build; the other four need this report.
7. Tick P3.9, write `Phase3_FastStartAndServing/mistakes_and_improvements.md`, update `PROGRESS.md`, and tell the CI/CD session that the slot is free.

## Left on this Mac

`.claude/worktrees/lg3-base` is a temporary copy of the old code, made for comparisons. Its `.tools`, `apps/web/.labouffe-ui` and
`tests/e2e/node_modules` contain links into this worktree and the main checkout: remove the links first, then the worktree.
