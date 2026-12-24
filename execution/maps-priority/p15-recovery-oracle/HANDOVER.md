# Handover: approval when the security history is lost (P15-T031 step 5)

24 December 2026, branch `claude/recovery-drills-466f27`, not pushed. **The step passed its isolated drill on two edges.** The ledger
(`CURRENT-LEDGER.json`) is unchanged: its owner decides on P15-T031 and XC-T020. Results of the other procedures: [overnight-20261224.md](overnight-20261224.md).

## State

| Part | Where | Checked how |
|---|---|---|
| Edge: signature, exact ledger, complete list, closing, journal gap | `internal/securityrecovery/reapprove.go`, `internal/securityjournal` | Unit tests, each rule's test seen failing without it. Database case in a clean run, 12 of 12; drill |
| Plan and sign | `scripts/recovery/reapprove.py` | Unit tests with throwaway keys; its SQL in the drill |
| Start with the approval | `scripts/recovery/staging_restore.py edge approved` | Stand-ins for docker and Compose; two real edges in the drill. Never on the server |
| Drill, Variant B with the approval | `scripts/recovery/isolated_drill.py` (`reapproval`) | Passed, run 20261224T030717Z |
| Recorder gate | `record.py`, `variant_b_administrator_reapproval` | Unit tests with a failing case for each condition; four planted faults caught |
| Guide, pitfall | `docs/development/RECOVERY-SECURITY-FENCE.md`, CP-158 | |

The drill now does, in this order: restore T0; no journal, everything closed; a list with one account missing, still closed; the full
list on both edges, which closes the viewer's grant and both notes and keeps the rest; a restart without the approval; T0 restored
again; then Variant A as before. The second restore is needed because the approval changes the ledgers. The measured recovery time
therefore includes the approval, so compare its 80 s with the limit (14400 s), not with the 50 s of the earlier run.

## Docker work: done

24 December, one at a time, nothing pulled: `make controls-test` (20261224T030415Z), `isolated_stack.py up`, `isolated_drill.py fence`
(20261224T030717Z) and `isolated_stack.py down`. All passed at the first attempt. The stack, its volumes and networks are removed.
Results by original assertion are in [overnight-20261224.md](overnight-20261224.md).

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
