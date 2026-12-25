# Maps protected response recovery fence

`internal/recoveryfence` is an opt-in trusted Go composition boundary. It does
not validate identity, reconcile a restored database by itself, or expose a
network endpoint for reopening. Default product services do not mount it.

Create a new fence for every restored process. Its configured scopes start
closed, with a fresh process identity. Never persist/reload an open flag from
the restored data, copy a ticket to another process, or select a scope from
request headers, query strings or user content. Mount immutable public assets
through their independent verified release handler, outside this protected
wrapper. Mutable publication, private overlays, resource search/export/history,
jobs, road metadata and policy-dependent routing belong behind their owning
fixed scopes; a public URL alone does not qualify for the immutable exception.

The handler buffers a bounded response and publishes it only while the same
scope and recovery generation remain open. Closing the fence cancels protected
request contexts and increments the generation. It discards old response bodies
and private headers even if a handler ignores cancellation or a newer generation
has already reopened. An already-started final network write finishes before
`Close` returns. The owning HTTP server must impose a write deadline; this
non-streaming wrapper deliberately supplies no flush or hijack capability.
Response bytes, header bytes, active response count and aggregate retained
payload capacity are bounded. Capacity/overflow failures return typed 503
`RECOVERY_SECURITY_FENCED`, with private no-store caching. A fence does not
replace the downstream current resource/grant, publication, graph or control
checks, and an interrupted write can have an uncertain outcome requiring the
existing exact idempotent retry protocol.

Reopening has two explicit trusted paths:

1. `Reconcile` requires the owning history reconciliation callback, affected
   identity/key/cache/job invalidation callback, and effective current-state
   verification callback, in that order. Missing/failed/canceled checks leave
   the scope closed. History must be independently durable beyond the restored
   database's lost-write interval. RPO compliance or absence of a restored
   revocation cannot establish its completeness.
2. `Reapprove` requires an explicit current administrator resource/scope decision,
   invalidation and verification. It is never selected automatically after a
   failed history review. The caller must prove the decision covers every
   resource in the scope being reopened; otherwise keep that scope closed and
   leave unresolved resources inaccessible. This package supplies no substitute
   administrator or credential parser.

Callbacks must honor their bounded context and be idempotent. There is no
automatic retry. Reviews of one scope cannot overlap, including across a close/new generation
while a canceled callback is still unwinding. This prevents older callback
effects from landing after a newer scope has been verified and reopened. Repeating a successful release within the same generation is
idempotent. A close, restart, canceled review or obsolete ticket cannot release
a newer generation. Each replica needs its own current review and shared
independent security history; process-local success is not fleet reconciliation.

Structured diagnostics contain operation, fixed stage/scope, random correlation,
elapsed time and safe failure class. They omit URLs, identities, resource IDs,
geometry, payloads, credentials, SQL and exception text.

Run the bounded contracts with the pinned project Go toolchain:

```sh
go test -race -count=1 ./internal/recoveryfence
```

The existing owned saved-area runner also executes a native stale-grant
simulation through the real export/read handlers. It acknowledges a revoke,
deliberately recreates the earlier grant, witnesses its actual effect, and
proves that a closed fence blocks it until reconciliation or explicit fixture
reapproval. The fixture invalidation callback is deliberately labeled; it is
not Java session/key invalidation, a human rehearsal or a physical PITR result.

The [physical backup drill](BACKUP-RECOVERY.md) now verifies lost grants and
publication/control withdrawals from actual named PITR using independently
retained history and fixed fixture principals. Original P15-T031/XC-T020 still
need real credential invalidation, current authority on reopened resources,
admitted graph compatibility, the deployed replica/cache/job response paths
and independent administrator reapproval when history is missing.

## Review against main — 11 November 2026

CP-018 and CP-044 apply. The buffered-response regression checks synchronous
fence closure, stale-response suppression, and preservation of the inbound
request deadline and context values. The existing request context remains the
parent so downstream timeouts and request-scoped identity propagate normally.
The product saved-area handler and browser model tests separately cover the
same-read export revision, exact bytes, private headers, and denied reads.

The affected Go race packages, integration-tag compile, web build and
selected pinned Chromium projection checks passed locally. The browser runner
uses the owned mock authentication endpoint and reported 13 passing cells.
The existing real-Java P06-T027/T028/T029 and P11-T007 receipts still describe
their earlier build. All four fail exact-input audit on this branch and need
fresh product runs on the merged sources. No original acceptance credit was
added. Real restored-process mounting and Java-backed reconciliation remain
open.

## Restored edge: security journal and reconciler — 26 November 2026

P15-T012 mounts the fence on the real edge process. `cmd/maps-edge`
installs it when `MAPS_RECOVERY_MODE=fenced`. Any other non-empty value is a
startup error. Normal mode serves unfenced, but it still journals.

**Independent history.** `internal/securityjournal` is the durable record
outside the database. `access.Store.Mutate` writes every acknowledged revoke
and withdrawal there after commit, as do receipt replays. A journal failure
answers `ErrUnavailable`: the client retries with the same key, the stored
receipt replays, and the entry is written then.

- **Keys.** A keyless revoke or withdraw is refused while a journal is
  installed, because it could not be replayed under its original
  idempotency key.
- **Files.** Each start of an edge writes to a file of its own,
  `<dir>/<instance>-<random>.jsonl`, begun at its first change. The instance is
  the container hostname by default. A later start never opens it again, also not
  under the same name. Every line is HMAC-SHA256 authenticated and chained.
- **Register.** `<dir>/register.json` is one small authenticated document, shared
  by all edges and replaced as a whole. It holds the last position of each file (the
  number and code of its last line), not one entry for each change, so its size and
  the cost of a change follow the number of files. There is no limit on the number
  of changes. It also holds the files with a loss, and the approval with the scopes
  opened under it. A change is acknowledged after its line and the register are both
  on disk.
- **Lock.** Every change, every check and the hourly copy lock the journal's folder. A
  change that does not get the lock before its deadline answers `ErrUnavailable`;
  the client's retry with the same key records it.
- **Loss.** A file that does not hold the line the register names, or a register
  that is behind its files, is lost history. The next check puts it on record, and
  every scope stays closed (`journal_coverage`) until an approval stands in for it.
- **Copies.** A copy that may lack acknowledged changes never carries a register, so
  it reads as a loss, and what it does hold is still applied. See "Which copies are
  the whole history".
- **Mounts.** The key file is `MAPS_SECURITY_JOURNAL_KEY_FILE`, placed by
  `secrets-init`. The journal is the `security_journal` volume. Neither is on
  the database volume.
- **Failing load.** Any foreign file, wrong key, reordering or removed genesis
  fails the whole load. An empty directory begins a journal that covers nothing
  before that moment: it is "no proof", not "nothing to replay".
- **Unreadable journal.** An edge that cannot read its register still starts, in
  every mode, and logs `security_journal_unusable`. It serves what it serves while
  fenced (terrain, capabilities, sign-in), keeps every protected scope closed and
  acknowledges no revoke or withdrawal. It opens when the journal reads again and is
  proven. A wrong setting (no key, no folder, an unknown mode) stops the start.

**Which journal states open.** Each row holds for every kind of start: none (a
running edge checks), the same name restarted, a recreated container or new edge,
an edge that changed nothing, and two edges together. "Closed" needs an approval
made after the loss; one from before it is refused. `TestEveryStateOfTheJournalForEveryStart`
checks every pair twice, and the start with an approval for every row.

| State | Result |
|---|---|
| First start on an empty system | Opens; no file is created before the first change |
| Whole journal; a retired edge whose file stays | Opens |
| An unfinished last line, or a half-written new register, after a crash | Opens: that change was never acknowledged |
| A file one change ahead of the register, also a new file, after a crash | Opens, for the same reason; the change is applied |
| File missing, empty, recreated, or another one of the same name | Closed |
| File older than its position, or cut at or inside a line | Closed |
| File or register that fails its check, or an empty register | Closed (`journal_integrity`); no approval opens it. Set the journal aside first |
| Register missing, with files that belong to it | Closed; a new one is begun and records the loss |
| Register more than one change behind a file | Closed |
| Last copy taken aside put back, nothing recorded since | Opens |
| Any other copy put back: hourly, older, used before, or on a new host | Closed; its changes are applied once an approval is given |
| Files from before there was a register | Opens for a database newer than the register, closed for an older one |
| Register and all files gone | A new journal. Closed for any database older than it |
| Files and register rolled back together by something other than these tools, such as a volume snapshot | Cannot be seen here. Only a copy off the database host shows it |

The copy off the host is a deployment obligation (P15-T031). Since 25 December
2026 the staging server sends one to its backup bucket every hour. Putting that
copy back on a server has not been tried.

**Which copies are the whole history.** A backup's database and journal are of the
same moment. What was acknowledged after it is in neither, so nothing in them can
show that it is missing.

- `journal aside` (`journal-aside-<UTC>.tar`) is taken with the edges stopped. It
  empties the volume and leaves a marker that names the copy. `journal back` returns
  it with its register only while that marker is there and nothing was recorded
  since. It then prints `whole=yes`.
- The hourly backup (`journal-<UTC>.tar`) is taken under the journal's lock, so it is
  one moment of all files, and leaves the register out.
- `journal back` puts every other copy back without its register (`whole=no`): the
  scopes stay closed until an administrator approves. After the loss of the host this
  is always so.

**Reconciliation.** `internal/securityrecovery` supplies the fence's three
callbacks for each scope. Scopes come from the path, per
`cmd/maps-edge/recovery_paths.go`: areas, roads and controls each get their
own, and an unknown path needs all four. Identity, release capability
documents and terrain stay unfenced.

1. **History** loads the journal and refuses with `journal_coverage` when
   a loss is on record, or the register began later than the restored
   database's newest authority event. After an approved loss the second rule is
   another one: see "When the security history is lost". It then replays each entry through its owning domain with
   the original key and actor. A surviving change replays its stored receipt,
   which must equal the journaled one. A lost change is applied again.
   - Revokes replay through the authority ledger, with a kind guard.
   - Withdrawals replay through their owning domain's `ReplayWithdraw`.
   - Replays run under `access.Replaying(ctx)`, so they are not journaled
     again on every restart.
2. **Invalidate** dispatches the outbox until each reconciled resource's
   delivered watermark equals its epoch. A dead letter keeps the scope
   fenced.
3. **Verify current** requires each receipt's event. Where that event is
   still the resource's newest, it also requires that the grant is absent or
   the resource is unpublished. In the jobs scope, no completed export of a
   revoked grantee may still match the current epoch.

**Adapter coverage.** The deployed edge mounts exactly two withdraw producers:
spatial metadata and road metadata. Both have replay adapters. Area
publication (`internal/areapublication`) and routing-control decisions
(`routingcontrols.CandidateHandler`) are not mounted in any product binary.
Their `ReplayWithdraw` entry points exist, but the edge registers no adapter.
A journaled entry of an unregistered kind keeps its scope fenced
(`replay_unsupported`), so mounting either one requires registering its adapter
in `cmd/maps-edge/recovery.go`.

Every failure is logged as `recovery_reconcile_failed`, with its stage,
scope, elapsed time and a payload-free `error_kind`. Opening a scope logs
`recovery_scope_opened`. Failed scopes are retried every 5 s and never open
on a timeout.

**Evidence.**
- *Native:* `TestNativeMutationControls/SecurityJournalReplaysALostRevokeBeforeTheFenceOpens`
  checks the journaled acknowledgement, keyless refusal, lost-revoke replay,
  watermark delivery and an idempotent second restart. It also checks that a
  contradicting grant stays fenced (`state_contradiction`) and that a
  non-covering journal stays fenced (`journal_coverage`).
- *Restore drill:* `execution/maps-priority/nine-resilience/harness/restore.py`
  restores a physical database volume taken before a revoke and two
  withdrawals. With the journal removed, every protected path stays 503. With
  the journal present, the scopes open only after the reconciled state is
  served.

- *Isolated stack drills (24 December 2026):* `scripts/recovery/isolated_drill.py`
  runs the live procedure's own steps against an owned copy of the server stack
  with real Java sign-in and two edges. `fence` restores the database alone,
  `rebuild` loses the whole environment and rebuilds it from an hourly backup taken
  before three acknowledged security changes, which needs the approval.

## Sessions and worker credentials after a restore

A database dump holds every browser session (`platform.browser_identity_relays`)
and worker credential (`spatial.machine_credentials`) of its moment. Neither
kind of revocation is in the security journal. So the restore step
(`scripts/recovery/staging_restore.py restore`) deletes the sessions and revokes
the credentials straight after `pg_restore`, before any service starts, and
fails when one is left. People sign in again; the operator issues a new worker
credential. The person's session in IdentityService is not ended by this: it
stays in that service's list until it expires or is replaced. A restore made
any other way must run the same step (`INVALIDATE_SQL`).

## When the security history is lost

Decided by the user on 24 December 2026: only the user may reopen private
features when the journal is gone. Until then every protected scope stays
closed (`journal_coverage`). The approval is a list signed with the user's own
SSH key. The server holds only the public half.

1. The user puts their public key in `config/operator/recovery-approver.pub`.
   It must be `ssh-ed25519`. No tool or agent makes or holds the private key.
2. With the database restored and the edge fenced (its first start begins the new
   journal), `python3 scripts/recovery/reapprove.py plan RUN` writes a private file under
   `.tools/recovery-approval/RUN/`. It lists every publication, every grant to
   another person and every approved account. Everything is set to `close`.
3. The user changes `decision` to `keep` where they are sure, and checks the
   accounts and roles. An account with a wrong role is corrected by the operator
   first; then the plan is made again.
4. `python3 scripts/recovery/reapprove.py sign PLAN --key KEY` shows the
   decisions and signs them. The approval is good for four hours.
5. `python3 scripts/recovery/staging_restore.py edge approved variant-b RUN
   --approval FILE` places the file and starts the edge with it.

`internal/securityrecovery/reapprove.go` decides, not the tools. A bad signature
stops the edge from starting. Otherwise a scope opens only when all of this holds:

- **Age.** The list is at most a day old.
- **Database.** It is the reviewed one: the same events in both ledgers. After
  them only closures may follow, and changes made after the changed resource's
  own scope had been reopened under this approval. Any other copy is refused,
  an earlier or a later one, also after the approval has been used.
- **List.** It names every open item of the scope and every approved account.
- **Journal.** It is in the state the plan names: the same journal, with no loss
  and no other approval since. An approval is good until the next loss of history or the next
  approval, whichever comes first. After that a new plan is needed.

Then the journal is replayed as after any restore, so what was closed since the
approval is closed in this copy too. A journal that cannot be read, or a change
that cannot be applied again, keeps the scope closed. What is not kept is withdrawn or revoked by its
own domain, under an account that may do that today. If nobody may, `sign`
refuses to close it. The refusals are logged as `approval_expired`,
`approval_other_database`, `approval_incomplete` and `approval_spent`.

The register then holds the approval's checksum, the reviewed ledgers, and for each
scope that was verified the database's time. A start without the approval
opens those scopes only, and applies the same database rule. A later approval
stands in for everything before it, also for scopes an earlier one never opened.

Limits:

- If the whole journal is lost, the server cannot know what was closed under it.
  The next journal has another identity, so earlier approvals do not fit it.
- The approval's closures are newer than any copy taken aside before it. Putting such
  a copy back afterwards needs another approval.
- Work done in normal mode while a scope is still closed under an approval is not
  covered by that approval. Reopen all scopes before a normal start.
- The database and its journal must come from the same system. A backup's journal
  from before the register existed needs an approval.
- An edge without private routing never opens under an approval. A plan always
  covers both ledgers, and an edge that has only one cannot check the other
  (`approval_other_database`). Start it with private routing.

State on 24 December 2026: the rules are covered by unit tests and by the database case
`ASignedApprovalStandsInForLostHistory`. The isolated
`fence` drill (20261224T045330Z) used all of it on two edges, with a throwaway
key, and `rebuild` (20261224T050026Z) after the loss of the whole host with only an hourly backup left. It has not run on the server.

## Drill commands

```sh
python3 scripts/recovery/isolated_stack.py up       # about 2.5 minutes; nothing is downloaded
python3 scripts/recovery/isolated_drill.py fence
python3 scripts/recovery/isolated_drill.py rebuild
python3 scripts/recovery/isolated_drill.py logs
python3 scripts/recovery/isolated_drill.py certificates
python3 scripts/recovery/isolated_stack.py down
```

Run one drill at a time, and not beside `scripts/recovery/probe.py`, which fails
when any other container disappears while it runs.
