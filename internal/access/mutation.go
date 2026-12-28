package access

import (
	"context"
	"encoding/json"
	"errors"
	"math/rand/v2"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Mutation is a trusted adapter's complete operation. Body is the exact bounded
// domain input, hashed but never persisted here. Keys are actor-scoped across
// routes; changing any command/body field conflicts. Retain receipts durably.
type Mutation struct {
	Key, Action, ID, Kind         string
	Expected                      int64
	GranteeIssuer, GranteeSubject string
	Permissions                   []string
	Body                          []byte
	// Guard validates/locks related current authority before both receipt replay
	// and a new effect. It must perform no domain writes and is not request data.
	Guard Effect `json:"-"`
	// RequirePrivateRead is for mutations whose success includes a private view.
	// This trusted policy does not change the identity of existing receipts.
	RequirePrivateRead bool `json:"-"`
}

// Receipt deliberately contains no cached domain payload. Authorize current
// access before replaying it; callers must also reauthorize any later fetch.
type Receipt struct {
	EventID    string `json:"event_id"`
	ResourceID string `json:"resource_id"`
	Revision   int64  `json:"revision"`
	Epoch      int64  `json:"epoch"`
}
type mutation struct {
	keyHash, actorHash, requestHash string
	receipt                         Receipt
	guard                           Effect
	requirePrivateRead              bool
}

var keyPattern = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)

func (s Store) Mutate(ctx context.Context, p Identity, c Mutation, effect Effect) (Receipt, error) {
	if !keyPattern.MatchString(c.Key) || !known(c.Action) || c.Action == "read" || c.Action == "history" || c.Action == "export" || len(c.Body) > 10000000 {
		return Receipt{}, ErrDenied
	}
	if c.Action == "grant" {
		seen := map[string]bool{}
		if c.GranteeIssuer == "" || c.GranteeSubject == "" || len(c.Permissions) == 0 || len(c.Permissions) > 4 {
			return Receipt{}, ErrDenied
		}
		for _, v := range c.Permissions {
			if seen[v] || !(v == "read" || v == "edit" || v == "export" || v == "publish") {
				return Receipt{}, ErrDenied
			}
			seen[v] = true
		}
	}
	key := c.Key
	c.Key = ""
	raw, err := json.Marshal(c)
	if err != nil {
		return Receipt{}, ErrDenied
	}
	m := &mutation{keyHash: digest.Hex([]byte(key)), requestHash: digest.Hex(raw), guard: c.Guard, requirePrivateRead: c.RequirePrivateRead}
	if c.Action == "create" {
		err = s.create(ctx, p, c.ID, c.Kind, effect, m)
	} else {
		err = s.apply(ctx, p, c.Action, c.ID, c.Expected, c.GranteeIssuer, c.GranteeSubject, c.Permissions, effect, m)
	}
	if err != nil {
		return Receipt{}, err
	}
	c.Key = key
	if err = s.record(ctx, p, c, m.receipt); err != nil {
		return Receipt{}, err
	}
	return m.receipt, nil
}
func (m *mutation) lock(ctx context.Context, tx pgx.Tx, a actor) error {
	if a.subject == "" {
		return ErrUnauthenticated
	}
	raw, _ := json.Marshal([]string{a.issuer, a.subject})
	m.actorHash = digest.Hex(raw)
	// Same actor/key serializes even across resources and concurrent connections.
	// Hash collisions can only serialize unrelated work, never alias receipts.
	_, err := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(hashtextextended($1,51204))`, m.actorHash+m.keyHash)
	if err != nil {
		return ErrUnavailable
	}
	return nil
}
func (m *mutation) load(ctx context.Context, tx pgx.Tx, s Store) (bool, error) {
	var requestHash string
	err := tx.QueryRow(ctx, s.sql(`SELECT m.request_hash,e.id::text,e.resource_id::text,e.revision,e.epoch FROM spatial.mutation_receipts m JOIN spatial.permission_events e ON e.id=m.event_id WHERE m.actor_hash=$1 AND m.key_hash=$2`), m.actorHash, m.keyHash).Scan(&requestHash, &m.receipt.EventID, &m.receipt.ResourceID, &m.receipt.Revision, &m.receipt.Epoch)
	if errors.Is(err, pgx.ErrNoRows) {
		return false, nil
	}
	if err != nil {
		return false, ErrUnavailable
	}
	if requestHash != m.requestHash {
		return false, ErrIdempotencyConflict
	}
	return true, nil
}

// Sink applies one outbox event inside the dispatch transaction, behind a
// savepoint: its writes commit atomically with the delivered mark, or are rolled
// back with the failed attempt. Delivery is at least once (an operator reset or
// a lost acknowledgement can redeliver an EventID), so a sink must be idempotent.
type Sink func(context.Context, pgx.Tx, Receipt) error

// DispatchPolicy bounds retries. A failed attempt n waits a jittered delay in
// [d/2, d] with d = min(BaseDelay*2^(n-1), MaxDelay); attempt MaxAttempts that
// fails dead-letters the row, which is retained and never retried automatically.
type DispatchPolicy struct {
	MaxAttempts         int
	BaseDelay, MaxDelay time.Duration
	// Jitter returns a value in [0,1); nil uses math/rand/v2.
	Jitter func() float64
}

// Dispatched counts one Dispatch call's outcomes.
type Dispatched struct{ Delivered, Failed, DeadLettered int }

func (p DispatchPolicy) valid() bool {
	return p.MaxAttempts >= 1 && p.MaxAttempts <= 100 && p.BaseDelay >= 0 && p.MaxDelay >= p.BaseDelay && p.MaxDelay <= time.Hour
}

// Backoff is the delay before attempt failed+1, after `failed` failed attempts.
func (p DispatchPolicy) Backoff(failed int) time.Duration {
	if failed < 1 || p.BaseDelay == 0 {
		return 0
	}
	d := p.MaxDelay
	if failed <= 31 {
		if scaled := p.BaseDelay << (failed - 1); scaled > 0 && scaled < d {
			d = scaled
		}
	}
	jitter := p.Jitter
	if jitter == nil {
		jitter = rand.Float64
	}
	return d/2 + time.Duration(float64(d/2)*min(max(jitter(), 0), 1))
}

// Dispatch delivers up to limit ready events under row locks (SKIP LOCKED, so
// concurrent dispatchers on several replicas never hold the same row). A failed
// event is deferred, not left at the head of the queue, so it cannot block
// later events. No network destination is derived from a request.
func (s Store) Dispatch(ctx context.Context, policy DispatchPolicy, limit int, sink Sink) (Dispatched, error) {
	var out Dispatched
	if limit < 1 || limit > 100 || sink == nil || !policy.valid() {
		return out, ErrDenied
	}
	// One call attempts each event at most once, even with zero backoff.
	attempted := make([]string, 0, limit)
	for range limit {
		outcome, id, err := s.dispatchOne(ctx, policy, sink, attempted)
		if errors.Is(err, pgx.ErrNoRows) {
			return out, nil
		}
		if err != nil {
			return out, err
		}
		attempted = append(attempted, id)
		switch outcome {
		case delivered:
			out.Delivered++
		case failed:
			out.Failed++
		case deadLettered:
			out.DeadLettered++
		}
	}
	return out, nil
}

type dispatchOutcome uint8

const (
	delivered dispatchOutcome = iota + 1
	failed
	deadLettered
)

func (s Store) dispatchOne(ctx context.Context, policy DispatchPolicy, sink Sink, attempted []string) (dispatchOutcome, string, error) {
	tx, _, err := s.begin(ctx, nil)
	if err != nil {
		return 0, "", err
	}
	defer pgtx.Rollback(tx)
	r := Receipt{}
	var attempts int
	err = tx.QueryRow(ctx, s.sql(`SELECT event_id::text,resource_id::text,revision,epoch,attempts FROM spatial.mutation_outbox WHERE delivered_at IS NULL AND dead_lettered_at IS NULL AND next_attempt_at<=clock_timestamp() AND NOT event_id=ANY($1::uuid[]) ORDER BY next_attempt_at,recorded_at,event_id LIMIT 1 FOR UPDATE SKIP LOCKED`), attempted).Scan(&r.EventID, &r.ResourceID, &r.Revision, &r.Epoch, &attempts)
	if errors.Is(err, pgx.ErrNoRows) {
		return 0, "", err
	}
	if err != nil {
		return 0, "", ErrUnavailable
	}
	savepoint, err := tx.Begin(ctx)
	if err != nil {
		return 0, "", ErrUnavailable
	}
	outcome := delivered
	if err = sink(ctx, savepoint, r); err == nil {
		err = savepoint.Commit(ctx)
	}
	if err != nil {
		if savepoint.Rollback(ctx) != nil || ctx.Err() != nil {
			return 0, "", ErrUnavailable
		}
		outcome = failed
		if attempts+1 >= policy.MaxAttempts {
			outcome = deadLettered
		}
	}
	update := `UPDATE spatial.mutation_outbox SET attempts=attempts+1,delivered_at=clock_timestamp() WHERE event_id=$1`
	args := []any{r.EventID}
	switch outcome {
	case failed:
		update = `UPDATE spatial.mutation_outbox SET attempts=attempts+1,next_attempt_at=clock_timestamp()+$2::bigint*interval '1 microsecond' WHERE event_id=$1`
		args = append(args, policy.Backoff(attempts+1).Microseconds())
	case deadLettered:
		update = `UPDATE spatial.mutation_outbox SET attempts=attempts+1,dead_lettered_at=clock_timestamp() WHERE event_id=$1`
	}
	if _, err = tx.Exec(ctx, s.sql(update), args...); err != nil {
		return 0, "", ErrUnavailable
	}
	if err = commit(ctx, tx, actor{}); err != nil {
		return 0, "", err
	}
	return outcome, r.EventID, nil
}

// InvalidationSink advances the per-resource delivered-invalidation watermark.
// Epoch increases on every mutation of a resource, so the conditional upsert
// makes a duplicate a no-op and an older (reordered or replayed) event unable to
// move the watermark back: a stale publication event cannot resurrect anything.
func (s Store) InvalidationSink() Sink {
	return func(ctx context.Context, tx pgx.Tx, r Receipt) error {
		_, err := tx.Exec(ctx, s.sql(`INSERT INTO spatial.resource_invalidations(resource_id,epoch,revision,event_id,applied_at) VALUES($1,$2,$3,$4,clock_timestamp()) ON CONFLICT(resource_id) DO UPDATE SET epoch=EXCLUDED.epoch,revision=EXCLUDED.revision,event_id=EXCLUDED.event_id,applied_at=EXCLUDED.applied_at WHERE spatial.resource_invalidations.epoch<EXCLUDED.epoch`), r.ResourceID, r.Epoch, r.Revision, r.EventID)
		return err
	}
}
