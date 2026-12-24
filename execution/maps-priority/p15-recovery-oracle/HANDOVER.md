# Handover: approval when the security history is lost (P15-T031 step 5)

24 December 2026, branch `claude/recovery-drills-466f27`, not pushed. **No Docker proof exists for this step yet.** P15-T031 and XC-T020
are not marked as passed and `CURRENT-LEDGER.json` is unchanged. Results of the other procedures: [overnight-20261224.md](overnight-20261224.md).

## State

| Part | Where | Checked how |
|---|---|---|
| Edge: signature, exact ledger, complete list, closing, journal gap | `internal/securityrecovery/reapprove.go`, `internal/securityjournal` | Unit tests, each rule's test seen failing without it. The database case passed on 24 December in runs that ended failed for other reasons |
| Plan and sign | `scripts/recovery/reapprove.py` | Unit tests with throwaway keys. **Its SQL has never run** |
| Start with the approval | `scripts/recovery/staging_restore.py edge approved` | The real script against stand-ins for docker and Compose |
| Drill, Variant B with the approval | `scripts/recovery/isolated_drill.py` (`reapproval`) | Only the choice of what to close is unit-tested. **Never run** |
| Recorder gate | `record.py`, `variant_b_administrator_reapproval` | Unit tests with a failing case for each condition; four planted faults caught |
| Guide, pitfall | `docs/development/RECOVERY-SECURITY-FENCE.md`, CP-158 | |

The drill now does, in this order: restore T0; no journal, everything closed; a list with one account missing, still closed; the full
list on both edges, which closes the viewer's grant and both notes and keeps the rest; a restart without the approval; T0 restored
again; then Variant A as before. The second restore is needed because the approval changes the ledgers. The measured recovery time
therefore includes the approval, so compare it with the limit (14400 s), not with the 50 s of the earlier run.

## Docker commands left

Only when the Mac's Docker is free, one at a time, with nothing else starting or stopping containers. Check `memory_pressure -Q`
(at least 35% free) and `uptime` first.

1. The database cases (expects 12). It must end `passed`:

   ```bash
   make controls-test
   ```

2. The isolated stack, about 2.5 minutes. Commit first, because the receipt names the commit:

   ```bash
   python3 scripts/recovery/isolated_stack.py up
   ```

3. The drill. Look first at `variant_b.reapproval` in its receipt under `evidence/P15/isolated-recovery/`:

   ```bash
   python3 scripts/recovery/isolated_drill.py fence
   ```

4. Always, also after a failure:

   ```bash
   python3 scripts/recovery/isolated_stack.py down
   ```

Do not repeat `rebuild`, `logs`, `certificates`, `probe.py` or the local TLS drill: they passed and this work does not change what they test.
Then write the runs, failures included, into the results file, and tell the ledger's owner.

Most likely to fail first: the plan's SQL (`failed:query`; run `reapprove.PLAN_SQL` with psql in the database container to see why), and
a longer drill meeting the per-person sign-in limits.

## What needs the user

- **Their public key** in `config/operator/recovery-approver.pub`: one `ssh-ed25519` line. Only the user makes and holds the private key.
  Nothing but a run on the live server needs it; the drill uses a throwaway key.
- **A yes for the live run.** It replaces the staging database twice and signs everybody out. The edge with this code must be shipped first.
- R5 (a publisher and a routing-control account on staging) for the full original scope on the server; R2, R3 and R10 for P15-T011.
- The origin-certificate swap (R9), the expiry alert (R8) and the retention policy (P15-T008).

## Limits to know

- An open item that no current account may close (its owner lost the role, or it is not a note) cannot be closed by the edge.
  `sign` refuses it. Correct the account, or keep the item.
- The signed file stays in the edge's settings volume after use. Only a start with `edge approved` reads it, and it expires after four hours.
