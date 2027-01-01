# Paused work: FasterPipeline and LiquidGlassMapsUX, 23 December 2026

The user paused all sessions on 23 December 2026, near the usage limit; another agent finishes the work. This file is
the starting point. It was written while the phase sessions were still pausing, so each phase's own handover and the
actual files win over it. Read `AGENTS.md` first.

## Where the work is

| Work | Folder | State at 09:47 IST |
| --- | --- | --- |
| CI/CD phase 4 | `.claude/worktrees/faster-pipeline-phase4-aacab9` | Code on `main`; publish run 51244221163 passed; confirm its staging deploy, then final review |
| CI/CD phase 5 | `.claude/worktrees/faster-pipeline-phase5-5c4d72` | Live on staging; P5.7 needs the app-only deploy receipt, from phase 4's ship |
| CI/CD phase 6 | `.claude/worktrees/faster-pipeline-phase3-1b377f` (branch `claude/faster-pipeline-phase6-d22b10`) | Two parts built, not fully tested, not pushed |
| CI/CD phase 7 | none | Not started; needs the user's go-ahead |
| UI/UX phase 4 | `.claude/worktrees/epic-wilson-404829` | P4.1 to P4.6 and P4.10 reported done, local only; P4.8, P4.9, P4.11, P4.12 left |
| UI/UX P4.7, place card | `.claude/worktrees/liquid-glass-p47` | Written; browser tests not run |

In each folder read the `HANDOVER.md` and checklist under `docs/implementation-plan/`, and run `git status`.
Order: close CI/CD 4 and 5, then UI/UX 4, then CI/CD 6.

## Decisions and approvals

- MapsService stays public until both plans finish: the user decided this in chat on 23 December (see `AGENTS.md`).
- Ships do not start the vulnerability scan; the user answered "Yes, stop it" in the CI/CD phase 4 session. No session
  knows of a completed scan of the live images.
- Ask the user before pushing to `main`, shipping, or starting phase 7. The older UI/UX session reports that the user told
  it "ship phase 4 to staging once P4.11 passes"; P4.11 has not passed. Confirm with the user before that ship.

## Reported by the older UI/UX session

- ApiGateway PR 13 (https://github.com/parthu-reddy/ApiGateway/pull/13) was open for the Java agent's review on
  22 December; its code is reported live on staging. Do not merge it.
- Keep `.claude/worktrees/liquid-glass-phase2-6b177c`: `evidence/P03/liquid-glass-phase3/` there is not in git.
  Its branch (`56d506ba0`) is local only.
- Never run: `session_recovery.py` (needs a Keycloak image download that the user must approve) and the general specs of
  `scripts/e2e/run.py`.
- One private road-editing browser test timed out once on Chromium, then passed twice; the cause is unknown.

## Reported by the older CI/CD session

- The user approved starting CI/CD phases 3, 4, 5 and 6 on 23 December. Phase 7 is not approved.
- One no-change deploy (`20261223T033703Z`) lost its server connection near the end; the next one passed. Phase 5 put it
  down to this Mac losing its network; the older session calls the cause unknown.
- Nothing makes the repository private automatically. Do it when both plans finish, as `AGENTS.md` says.

Do not delete any worktree, and leave uncommitted files you did not create alone.
