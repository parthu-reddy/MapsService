# Phase 3 — P15-T031 and XC-T020: the run of record

One run covers both rows. XC-T020's "public/editor/revoked access" and "acknowledged-write loss and recovery time" are
the same probes and timeline.

The original preconditions and how staging meets them:

| Original precondition | On staging |
|---|---|
| Backup/PITR point T0, acknowledged revoke and withdrawals at T1, loss at T2 | A dump at T0 (F2), an acknowledged grant revoke at T1, the declared incident at T2. Publication and routing-control withdrawals need R5 |
| Variant A: independent durable history and current identity authority | The separate journal volume (F3); identity is the live IdentityService, never restored |
| Variant B: history unavailable | The journal volume is emptied, with its tar kept aside |
| Pre-loss sessions, warm caches, queued jobs | The viewer's stored session (K1). Protected responses are `no-store` (SESSION-RECOVERY.md), so no private cache exists to warm. The outbox is checked by the reconciler's invalidation step |
| Fence for protected serving, public immutable assets available | `MAPS_RECOVERY_MODE=fenced`, four scopes; the public paths are probed in every matrix |
| Administrator reapproval defined | The user's signed list (R4), `scripts/recovery/reapprove.py`. It needs their public key in `config/operator/recovery-approver.pub`, and an edge release that has it |

R1 is adopted and R6 is built (24 Dec 2026). R4 is built and passed the isolated drill. A pass here needs an edge release with it, the user's key and R5. Running it
earlier still yields current evidence for every other gate. Whether to run before the decisions is the user's call: a
second run of record after the decisions would need a new RUN and its own justification.

## Exact live steps (Mac, repository root; one RUN, every step once)

```
set -e   # each step exits 1 on a failed check: stop there (the first rehearsal chained past a failed journal step)
export MAPS_DEPLOY_TARGET=<main checkout>/.tools/deploy/oracle-staging/target.json   # a worktree has no target
RUN=$(date -u +%Y%m%dT%H%M%SZ); S=scripts/recovery/staging_restore.py
python3 $S probe seed t0 $RUN                         # owner 489 creates the canary area, grants viewer 490; viewer reads it
sleep 2; python3 scripts/deploy/stack.py backup --local   # T0: note NAME=maps-<UTC>.dump
python3 scripts/deploy/stack.py restore-check NAME --local   # the T0 dump restores into scratch before anything is dropped
python3 $S probe revoke t1 $RUN                       # T1: acknowledged revoke, timed; viewer refused
python3 $S incident $RUN                              # T2: declared incident start
python3 $S restore NAME --confirm destroy-maps-data $RUN   # restore T0; edge left stopped
python3 $S journal aside $RUN                         # Variant B: note JTAR=journal-aside-<UTC>.tar
B=$(date -u +%s); python3 $S edge fenced variant-b $RUN
sleep 60; python3 $S probe matrix variant-b $RUN      # every protected probe 503 RECOVERY_SECURITY_FENCED, public 200
python3 $S scopes $B variant-b $RUN                   # no scope opened; journal_coverage
python3 $S edge stop variant-b $RUN
python3 $S journal back JTAR $RUN                     # must print whole=yes: nothing was recorded since it was taken aside
A=$(date -u +%s); python3 $S edge fenced variant-a $RUN
sleep 120; python3 $S scopes $A variant-a $RUN        # all four scopes opened
python3 $S probe matrix variant-a-preloss $RUN        # every old session refused, nothing private (the restore ended them)
python3 $S probe matrix variant-a-fresh $RUN --fresh  # the same with newly signed-in sessions
python3 $S events AREA once $RUN                      # AREA from the seed receipt; exactly 1 revoke event
python3 $S edge stop variant-a-repeat $RUN
R=$(date -u +%s); python3 $S edge fenced variant-a-repeat $RUN
sleep 120; python3 $S scopes $R variant-a-repeat $RUN
python3 $S events AREA repeat $RUN                    # still exactly 1
python3 $S restore NAME --confirm destroy-maps-data $RUN --again   # T0 once more
python3 $S journal aside $RUN --again                 # the approval stands in for this journal
python3 $S edge fenced variant-b-approved $RUN        # begins the journal the plan names
python3 scripts/recovery/reapprove.py plan $RUN       # P15-T031 step 5: lists what is open, everything set to close
#   the user edits the decisions in .tools/recovery-approval/$RUN/plan.json, then signs with their own key:
python3 scripts/recovery/reapprove.py sign .tools/recovery-approval/$RUN/plan.json --key KEY
P=$(date -u +%s); python3 $S edge approved variant-b $RUN --approval .tools/recovery-approval/$RUN/approval.json
sleep 120; python3 $S scopes $P variant-b-approved $RUN   # all four scopes opened, mode reapproval
python3 $S probe matrix variant-b-approved $RUN --fresh   # the viewer's grant was closed; the owner reads
python3 $S edge normal normal $RUN
python3 scripts/deploy/stack.py verify
python3 scripts/performance/load_users.py cleanup     # removes the drill's area and grants (users 489/490)
python3 execution/maps-priority/p15-recovery-oracle/record.py $RUN --check
python3 execution/maps-priority/p15-recovery-oracle/record.py $RUN
```

The drill's viewer grant must stay on `close`. The approval is good for 4 hours after signing. It comes after Variant A,
because what it records is newer than the copy `journal back` returns, so the time the user takes to decide is not in the
measured recovery time of this run.

If any step fails, stop and keep every receipt. Bring the stack back with `edge normal normal RUN` and `stack.py
verify`. The run is recorded as it stands: a retry is a new RUN.
