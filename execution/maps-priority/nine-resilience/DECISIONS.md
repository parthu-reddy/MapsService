# nine-resilience — decisions and engineering record

## Outbox worker — 26 November 2026

**User decision:** build the worker and assess P08-T041 and XC-T002 against the live-read design. RPO/RTO is not adopted
(P15-T031 and XC-T020 stay open).

**Code** (`main` `d80ddfb68` + working tree):

- `access.Store.Dispatch(ctx, policy, limit, sink)` was rewritten in place. All 11 callers were updated; `go vet -tags
  integration ./...` compiles every package.
  - Ready rows are `delivered_at IS NULL AND dead_lettered_at IS NULL AND next_attempt_at <= now`.
  - It takes `FOR UPDATE SKIP LOCKED`, so dispatchers on several replicas never hold the same row.
  - One call never re-attempts an event it already tried.
  - The sink runs behind a savepoint inside the dispatch transaction. Its writes commit with the delivered mark or roll
    back with the failed attempt.
  - A failure defers the row by a jittered `[d/2, d]` delay, with `d = min(base·2^(n−1), max)`. The failed row no longer
    sits at the head of the queue.
  - At `MaxAttempts` the row is dead-lettered: retained, never retried automatically.
- `Store.InvalidationSink` upserts `{schema}.resource_invalidations` only when the event's epoch is newer.
  `access.go:379` increments the epoch on every mutation of a resource, so a duplicate or older event is a no-op.
- `internal/outbox`: the `Run`/`Tick` loop. The default is a 1 s tick, batches of 50, and 8 attempts with 1 s → 60 s
  backoff. Structured logs carry operation, stage, queue, run_id, duration_seconds, counts and error_kind; there are no
  payloads.
- `cmd/maps-edge` runs the worker next to the Java reconciler for the configured spatial and routing queues.
- Migrations 0007 (spatial) and 0016 (routing) were edited in place under the no-migration rule. They add
  `next_attempt_at`, `dead_lettered_at`, a mutual-exclusion check, a pending index over the new ordering, and the
  watermark table. Grants are column-scoped; the service role cannot delete or re-key watermarks.

**Verification:**

| Check | Result | Record |
|---|---|---|
| `go test -race ./internal/outbox` (backoff bounds/jitter/growth, policy and config refusal before DB work) | pass | — |
| `probe_controls.py` (new `OutboxBackoffDeadLetterAndMonotonicWatermark`: deferral, no head-of-line block, failed-sink write rolled back, dead letter at attempt 3 and not retried, newest and oldest replay leave the watermark byte-identical, one watermark per resource, service cannot delete/re-key) | pass | `logs/controls-1.log`, `evidence/P05/controls-runs/20261126T030733.747545Z` |
| `probe_metadata.py` (`OutboxFailureDoesNotEraseAcknowledgedRecord`, `OutboxWorkerCrashReverseDeliveryAndCurrentWithdrawal`) | pass | `logs/metadata-1.log` |
| `probe_roads.py` (`RollbackCancellationOutboxAndRecovery`) | pass | `logs/roads-1.log` |
| `make permissions-test` | pass | `logs/permissions-test-1.log` |
| Mutation: watermark guard removed | killed: "replay moved the watermark" | `logs/mutations-outbox.json` |
| Mutation: failed event not deferred | killed: "failed attempt not deferred" | same |
| Mutation: dead letter disabled | killed: "attempt 3 {0 1 0}" | same |

Not yet done: the P08-T041 and XC-T002 runtime procedures on the owned Java/Go stack.

## Owned-stack acceptance run — 26 November 2026

**Closed** (original procedures, receipts under `evidence/<phase>/scenarios/<SID>/nine-resilience/`): P14-T019,
P09-T029, P08-T041, P15-T015, P12-T030. The ledger moves from 467 to 472 current passes, with 35 remaining.
Evidence run: `final-20261126T132237Z/` (`harness/final.py`; `steps.json` shows each exit, including the planted
stale watermark failing on "redelivery changed persisted state").

**Composition**: Caddy → ApiGateway `338ab26` → two edge replicas built from Maps `07f9b92b` → PostGIS, routing, four
analysis engines, Martin public snapshot; IdentityService `6079315`, Deployment `b066ead` (`runtime.json` pins every
image ID).

### Product defects found by the runs, fixed, and re-verified on the stack

| Found by | Defect | Fix | Guard (killed on its assertion) |
|---|---|---|---|
| stack-up-1 | An edge without the areas dependency never listened: `areasReadiness(nil)` always failed | `cmd/maps-edge/readiness.go` checks only configured dependencies | `identity-only-edge-checks-areas` (CP-068) |
| heavy-2/3 | Proxied route answers carried two `X-Request-ID`s | `internal/edge/heavy.go` deletes the upstream copy | `edge-copies-upstream-request-id` (CP-069) |
| nodeloss-3 | SIGKILL of the serving edge mid-request: gateway answered Spring's 500 | ApiGateway `338ab26`: 502 `UPSTREAM_UNAVAILABLE` before commit, abort after | three gateway mutants (`logs/gateway/`) |
| heavy-4 | A spent per-actor identity quota on a heavy operation answered 503 `AUTHORITY_UNAVAILABLE` | `access.ErrOverloaded`; `mapadmission` answers 429 with the identity Retry-After | `heavy-overload-as-unavailable`, `identity-hides-retry-after` |

### First failures kept (environment or harness, not product)

- outbox-1: gateway 504/408 at host load 34.7 (readiness flapping on both edges).
- heavy-5: one 502 `UPSTREAM_UNAVAILABLE` (`SslHandshakeTimeoutException`, the gateway's 500 ms edge mTLS handshake
  bound) in the 16-way isochrone burst at load ~11.6 right after a rebuild; heavy-6 at load 4.4 passed. The oracle
  was not widened. Whether 500 ms is the right bound under a cold pool is open for P15-T021's per-hop policy.
- final-attempt-1, nodeloss-1/2, restart-1..4, outbox-2/3: harness defects (byte bodies, an idle kill target, a
  fresh-phone re-login creating a new subject, a malformed probe ETag, GeoJSON overlay), each fixed in the harness.

### What each run proves, and how it is bounded

- **P15-T015**: the drain hit the serving replica; the unready replacement (identity network disconnected) logged
  "service waiting for readiness", never listened and served 0 requests while its peer served 60; the then-serving
  replica was SIGKILLed with six directions in flight: five 429 `ROUTING_BUSY` (routing ordinary capacity) and one
  gateway 502 `UPSTREAM_UNAVAILABLE`. 53 acknowledged writes are exactly the 53 stored revisions after the first, no
  key committed twice, 22 export jobs completed, 55 outbox events delivered with no dead letter, watermark at the last
  revision (54). Recorded deadlines: drain 2 s, shutdown 10 s, stop grace 25 s, readiness 1 s/1 s/3 s, listener poll
  100 ms, gateway connect 300 ms.
- **P12-T030**: outage answers per tier — API: Caddy 502; PostGIS: edge 503 (`AUTHORITY_UNAVAILABLE`,
  `ADMISSION_UNAVAILABLE`), public tiles 200 from the Martin snapshot; identity Redis: private 503, anonymous
  directions 200, sessions ended and the same subjects signed in again; engines: directions 503
  `ROUTING_UNAVAILABLE`, area reads 200 and a stale If-Match 412. Every committed read, the overlay at the committed
  revision and the persisted rows equal the baseline after each restart.
- **P14-T019/P09-T029**: six budget blocks and the redaction scan. The gateway pools to one replica, so the shared-budget
  block stops replica 1 midway; both replicas served admitted requests of one budget (4 and 56).
- **P08-T041**: unchanged from the iteration design; the planted stale watermark proves the comparison oracle.

### Receipt maintenance

`logs/rebind-1.json`: six earlier receipts (P05-T022, P10-T023, P15-T003, XC-T010, XC-T013, P15-T005) pinned inputs this
batch changed; they are bound to their recorded bytes from `d80ddfb68` and pass the audit. 55 other passed receipts
already failed the audit before this batch: their pins match older, differing revisions per file (web app, e2e
specs, release pools), which the single-revision rebind tool cannot repair. That is recorded as a follow-up, not
changed here; 67 receipts are archived outside this checkout.

### Open targets

All four were closed by the second evidence run below.

## Second evidence run — 27 November 2026

`harness/final2.py` ran once on one fresh owned stack built from Maps `8849e3d9` on a clean committed tree
(`final2-20261126T191332Z/`, `logs/stack-up-final2.log`, `logs/final2-run.log`): withdrawal.py (XC-T002), partition.py
(P15-T021), restore.py (P15-T012), then `scripts/graphupgrade/probe.py --native-graphs` (P10-T043). `harness/record2.py`
wrote the four receipts under `evidence/<phase>/scenarios/<SID>/nine-resilience/`. The first run's receipts are
unchanged.

### Product defects found by the drills, fixed, and re-verified

- **Replays re-journaled** (CP-072, `logs/controls-3-replays-rejournaled.log`): a reconciliation replay went through
  `Mutate`, which journaled it again. `access.Replaying(ctx)` marks replays; the journal hook skips them.
- **Silent routing partition never opened the breaker** (CP-070, `logs/partition-4-routing-breaker-not-opened.log`):
  every attempt ended as the caller's cancellation. `hop.Policy.Reserve` (routing 250 ms) ends the attempt first as
  `hop.ErrDeadline` (`upstream_deadline`), which counts.
- **Recovery reconciler never started** (CP-071, `logs/restore-3-reconciler-never-started.log`): it was called after
  the blocking identity reconciler loop. It now starts first.
- **Degraded capabilities misreported** (`logs/partition-1-old-image-capabilities-reason.log`, the drill's empty or
  substituted success oracle): while the routing graph could not be checked, route capabilities reported a validated
  profile as `PROFILE_NOT_VALIDATED`. `internal/routing/directions.go` and `profile_candidate.go` now report
  `GRAPH_UNAVAILABLE`.

### First failures kept (harness, not product)

`logs/final2-attempt-1-graphupgrade-output-parse-20261126T190530Z/`: the first final2 run passed withdrawal, partition
and restore, and the probe exited 0, but final2 parsed the probe log from its first JSON event line and failed. It was
kept unchanged, the parser was fixed, and final2 was rerun in full on a fresh stack. Those reports are not receipt
evidence.

`logs/controls-1-hop-transport-cast.log`, `controls-2-revoke-expected-revision.log`, `controls-4-partial-patch.log`,
`partition-2-oracle-counted-expected-404-and-busy.log`,
`partition-3-oracle-dropped-retry-after-429.log`, `restore-1-wrong-stack-module.log`,
`restore-2-variant-b-cause-unread.log`, `restore-4-oracle-read-binding-wrong-field.log`,
`restore-5-oracle-guessed-state-name.log` (CP-073). Exploratory passes on earlier builds are kept as
`logs/*-exploratory-*-runtime.json` and are not receipt evidence.

### What each receipt proves, and how it is bounded

- **XC-T002**: delayed publication events (watermark row locks, then `next_attempt_at` an hour ahead) cannot resurrect
  withdrawn road and area notes. Of the primed projections, route enrichment and the public note read carried the
  published notes. Search and area export carried neither note even while published: search returns road notes only as
  private drafts (`internal/roads/search.go`) and area notes never (`internal/areas/delivery.go`). They stay without them
  after the replay. A note export job is refused. Reads after the acknowledgement came from both replicas. History keeps
  every revision and reason, and no public response leaks them.
- **P15-T021**: partition (network disconnect) and delay (pause) of gateway→edge, edge→PostGIS, edge→routing and
  edge→Identity under load. Bounded attributed failures, no empty 200, bounded retries, breakers open and close,
  pools stay bounded, exactly-once writes, no broader authorisation. No hop retry fired on the stack (0 over 231 routing
  requests): retry selection, the bound and jitter are proved by the hop unit tests and their mutations. The policy is
  in `docs/development/HOP-POLICY.md`.
- **P15-T012**: a cold T0 volume copy predates an acknowledged revoke, two withdrawals, a draft binding edit and a new
  graph binding (S2 + N2). Edges without the journal stay fenced; with it, each scope opens only after replay. It is
  not PITR. RPO/RTO targets and their measurement belong to P15-T031, which stays open per the user ("Not now").
- **P10-T043**: in the native engine-built two-graph fixture, a G1-approved control is quarantined by the G2 upgrade,
  blocks the G2 compile rather than being dropped, and compiles on G2 only from a separately approved target revision
  resolved against G2.

### Guards proved red

17 named mutations killed (`bind-accepts-uncommitted-bytes`, `bind-skips-audit`, `control-compiles-across-graphs`, `degraded-profile-reported-unvalidated`, `fence-opens-on-any-scope`, `hop-caller-cancel-trips-breaker`, `hop-reserve-dropped`, `hop-retries-sent-request`, `invalidation-not-awaited`, `journal-coverage-unchecked`, `keyless-revoke-acknowledged`, `lost-revoke-trusted-not-replayed`, `recovery-serves-areas-unfenced`, `replays-rejournaled`, `revoke-not-journaled`, `unexportable-resource-queued`, `verify-ignores-effective-grant`). Run 1 (`logs/mutations-final2-1-reserve-and-graph-survived.json`) had two survivors: `hop-reserve-dropped` ran a test filter that missed the adopted policy, and `control-compiles-across-graphs` was masked on the probe's path by the store's own graph and catalogue-hash pins. A unit test was added for each (`TestAdoptedRoutingPolicyEndsASilentAttemptBeforeTheCaller`, `TestCompilerRefusesARuleFromAnotherGraphOrProfileRelease`), and both were killed in run 2 (`logs/mutations-final2-2.json`). Run 2 overwrote run 1's per-mutation logs for the rerun names. Each kill was read on its first failing assertion (CP-066). The reconciler
start order in `main.go` has no unit-level guard: its red observation is `logs/restore-3-reconciler-never-started.log`
on the owned stack.

### Receipt rebinding (multi-revision)

After main was fast-forwarded, 133 of the 137 passed receipts failed `audit_manifest`. Later commits had changed
pinned inputs; `internal/access/access.go` alone is pinned by 105 receipts. 68 failed only on digests. 65 also need
archived artifacts on `/Volumes/Parthu`, which is not mounted. `scripts/testing/bind_receipt_inputs.py` now finds each
changed input's recorded digest in that path's own history on HEAD and binds the receipt to those exact bytes. It ran
in the main checkout, where the receipts' untracked artifacts live:

- `logs/rebind-2.json`: 56 rebound, 12 refused ("no commit on HEAD holds ...").
- An index over every ref, the reflog and the kept snapshot files found all 146 refused digests, most of them in
  commits on HEAD. So the refusals came from a tool defect, not from missing bytes. `git log --raw` shows no diff for a
  merge commit, and history simplification hides merged side branches, so a version first written by a merge was
  invisible. The tool now uses `--full-history -m` (CP-074). The test
  `test_finds_a_version_first_written_by_a_merge` and the mutation `bind-hides-merge-versions` prove it.
- `logs/rebind-3.json`: 9 rebound, 3 refused, because `pr-5-followup/<SID>.json` receipts share one folder and collided
  on `manifest.<stamp>.previous.json` (and would have shared `inputs/`). The one receipt it rebound there, P06-T027,
  was restored from its exact previous bytes and its new files were removed. The tool now names both after the receipt
  (`<stem>.inputs/`, `<stem>.<stamp>.previous.json`). The test
  `test_receipts_sharing_a_folder_keep_their_own_snapshots_and_previous_bytes` and the mutation
  `bind-shares-folder-snapshots` prove it.
- `logs/rebind-4.json`: the four `pr-5-followup` receipts rebound.

With `/Volumes/Parthu` mounted (27 November 2026), the archived artifacts audit again, and 64 receipts still failed:

- `logs/rebind-5.json`: 46 rebound, 18 refused, for two reasons:
  - 14 receipts pin `.tools/go-cache/...-d` build-cache files that no commit holds. The cache was cleaned, but each
    run had kept a copy as its own artifact (`evidence/.../sources/.tools/go-cache/...snapshot`, same SHA-256).
  - 4 receipts list live repository files (`docs/development/BACKUP-RECOVERY.md`, `cmd/maps-graph/main.go`) as
    artifacts, and the tool rebound only inputs.
- The tool now also binds an input from the receipt's own artifact with the same digest (re-hashed first), and binds
  a changed source or document artifact from git history. Run outputs under `evidence/`, `execution/` and `.tools/`
  are never rebound. A receipt that fails its audit with nothing to rebind is reported refused, not unchanged.
  Two foundation tests cover this, and four mutations fail them (`logs/mutations-final2-6-bind.json`,
  `mutations-final2-7-bind.json`). The first version of the kept-snapshot hash check was masked by the final audit;
  the test now asserts the refusal reason.
- `logs/rebind-6.json`: the 18 rebound (2,456 inputs and 70 artifacts across both runs' manifests; 15 bound from a
  kept snapshot).

Result: all 137 passed receipts in the ledger pass `audit_manifest`.
