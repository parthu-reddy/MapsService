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
