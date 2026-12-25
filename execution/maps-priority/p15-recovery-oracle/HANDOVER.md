# Handover: approval when the security history is lost (P15-T031 step 5)

24 December 2026. The code is on `main` and has been live since 24 December, 14:00 IST. **The step passed its isolated drill on two edges**, last with the rules
of 24 December, 10:35 IST. XC-T020 is recorded as passed. P15-T031 stays open: it needs the live run and the user's decisions below. Results of the other procedures: [overnight-20261224.md](overnight-20261224.md).

## State

| Part | Where | Checked how |
|---|---|---|
| Edge: signature, exact ledger, complete list, closing; the journal's register, its gaps and the end of an approval | `internal/securityrecovery/reapprove.go`, `internal/securityjournal` | Unit tests, each rule's test seen failing without it. Database case in a clean run, 12 of 12; drill |
| Plan and sign | `scripts/recovery/reapprove.py` | Unit tests with throwaway keys; its SQL in the drill |
| Start with the approval | `scripts/recovery/staging_restore.py edge approved` | Stand-ins for docker and Compose; two real edges in the drill. Never on the server |
| Drill, Variant B with the approval | `scripts/recovery/isolated_drill.py` (`reapproval`) | Passed, run 20261224T045330Z |
| Recorder gate | `record.py`, `variant_b_administrator_reapproval` | Unit tests with a failing case for each condition; four planted faults caught |
| Guide, pitfall | `docs/development/RECOVERY-SECURITY-FENCE.md`, CP-158 | |

`fence` does, in this order: restore T0; no journal, everything closed; Variant A with the journal put back; T0 restored again, the file with
the changes removed and the same containers restarted, closed; a list with one account missing, still closed; the full list on both edges;
a restart without the approval; normal mode. The approval comes after Variant A because its closures are newer than the copy that
`journal back` returns. The live order in [Phase 3](Phase3_SecurityRestore/plan.md) and `record.py` follow this.

`rebuild` loses everything, with an hourly backup from before three acknowledged changes: closed, then opened by the approval.

## Docker work: done

24 December, one at a time, nothing pulled: `make controls-test` (20261224T045043Z), `fence` (20261224T045330Z) and `rebuild` (20261224T050026Z). `rebuild` needed two fixes
to the drill itself. The stack, its volumes and networks are removed. Results by original assertion are in
[overnight-20261224.md](overnight-20261224.md).

## What needs the user

- **Their public key** in `config/operator/recovery-approver.pub`: one `ssh-ed25519` line. Only the user makes and holds the private key.
  Nothing but a run on the live server needs it; the drill uses a throwaway key.
- **A yes for the live run.** It replaces the staging database twice and signs everybody out. The edge it needs is live.
- R3 (which clean server) and R10 (sign-in data) for P15-T011. R2 is settled: see "Backups off the server". R5 is no longer asked for: see DECISIONS.
- The origin-certificate swap (R9). The retention policy is adopted in full, its 14-day log job shipped with `220030833`, and P15-T008 passed on 25 December
  ([result](P15-T008.md)). The expiry alert (R8) shipped with it; its first run is on 25 December, 03:17 UTC.
- **Control withdrawal in P15-T031** is out of scope by the user's decision of 25 December 2026, as the product serves no such feature.

## Backups off the server

**Closed on 25 December 2026.** Every hour the server puts the Maps database and the security journal in a private bucket outside it, about 5 MB each time. It keeps the newest 48
and one a day for 14 days. The first one, `maps-20261225T031436Z.dump`, came back from the bucket into an empty scratch database: checksum, schema version and the row counts of 92 tables
were equal (receipt `20261225T031504Z-restore-check.json`, kept on the Mac and not in Git; recorded in the [Phase 11 checklist](../../../docs/deployment/OracleStagingDeployment/Phase11_OperateDeployAndRecover/checklist.md)). R2 is settled, and the loss limit of 3900 s is checked at each deploy (`backup_recent`).

**What that receipt does not show:**

- It ran on the same server and compared row counts, not contents. It has no times in it.
- It fetched the database only. The journal's copy is in the bucket, but putting that copy back on the server has not been tried. The isolated `rebuild` did this step with its own copies.
- No service was started on the restored data, and no journey was run.

**Still open for a full recovery on a new server (P15-T011).** It has not been done or timed, so the 4-hour limit is unproven:

1. The user chooses the server (R3) and what happens with the sign-in data (R10).
2. A new server must be let into the bucket first: `oci_backup_bucket.py --instance` ([steps](../../../docs/deployment/OracleStagingDeployment/Phase11_OperateDeployAndRecover/HumanResponsibility/human-responsibility.md)).
3. The origin certificate is not in the backup. The user issues a new one in Cloudflare, and changes DNS if the address changes.
4. The map, search and routing files are on the Mac (8.6 GB in `.tools/national`, all versions together). Bringing them to a new server has not been timed.
5. After the loss of the server the journal's copy never opens private features by itself: the user's approval is needed, so the approval key comes before this too.

The steps are in [Phase 4](Phase4_EnvironmentRestore/plan.md).

## Before the live run

- The public addresses in [bounds.json](bounds.json) must answer 200, or the recorder fails the run. The style's address changes when a ship changes the map style. It was 404 on 25 December and
  is corrected; compare it with `assets.asset_url` in `/api/v1/release/bootstrap` right before the run.

- Take T0 fresh. The live edge began the journal's register on 24 December, 08:29:59 UTC, and the journal covers changes from then on.
  Backups from before it can only be reopened with an approval.
- `python3 scripts/recovery/live_check.py` reads, and changes nothing: the edge's mode, restarts and log, whether every journal file agrees with
  the register, and `ready_for_recovery_run`. That is yes when neither permission ledger's newest change is older than the register; an empty
  ledger is fine. On the edge of `220030833`, read on 25 December, 02:00 UTC, every check passed and the answer was yes.
- Until 25 December the check read only the edge's JSON lines. Go's default logger writes the start, journal, readiness and breaker lines as plain
  text, so `journal_usable` and `no_errors_logged` could not fail on them. It now reads both formats, and `every_line_known` fails on
  a plain line it does not recognise, such as a crash. `tls_handshake_error` is a connection without a valid certificate that was refused.
- `hop_breaker` means that calls to IdentityService or the routing service kept failing; the edge's log line names which. The edge tries again every
  1 to 2 seconds and closes the breaker by itself. On 24 December it was IdentityService, from 20:26:58 to 20:27:26 UTC; the edge's log does not say why.
- `capabilities_national_status_unavailable` is no fault of the edge. A request to `/api/v1/capabilities` got no valid answer from the release service
  within 4 seconds, or its caller left. That one answer says routing, search and postal are unavailable. Nothing is kept, so the next request asks again
  (`internal/edge/national_test.go`). The map page does not call this address: it starts from `/api/v1/release/bootstrap`. Our deploy checks do call it.

## Limits to know

- An approval ends with the next loss of history or the next approval. Then plan and sign again. The plan needs one fenced start first.
- Reopen all four scopes before a normal start. Work done in a scope that is still closed is not covered by the approval.
- Files and register rolled back together by something other than these tools cannot be seen from the files. Only a copy off the host shows it.
- A loss stays on record until an approval, or until the last copy taken aside is put back with nothing recorded since (`whole=yes`).
- After the loss of the host the approval is always needed: the backup cannot hold what was acknowledged after it.
- An open item that no current account may close (its owner lost the role, or it is not a note) cannot be closed by the edge.
  `sign` refuses it. Correct the account, or keep the item.
- The signed file stays in the edge's settings volume after use. Only a start with `edge approved` reads it, and it expires after four hours.
