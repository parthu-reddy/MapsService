package access

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"regexp"

	"github.com/jackc/pgx/v5"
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

func hash(v []byte) string { h := sha256.Sum256(v); return hex.EncodeToString(h[:]) }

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
	m := &mutation{keyHash: hash([]byte(key)), requestHash: hash(raw), guard: c.Guard, requirePrivateRead: c.RequirePrivateRead}
	if c.Action == "create" {
		err = s.create(ctx, p, c.ID, c.Kind, effect, m)
	} else {
		err = s.apply(ctx, p, c.Action, c.ID, c.Expected, c.GranteeIssuer, c.GranteeSubject, c.Permissions, effect, m)
	}
	if err != nil {
		return Receipt{}, err
	}
	return m.receipt, nil
}
func (m *mutation) lock(ctx context.Context, tx pgx.Tx, a actor) error {
	if a.subject == "" {
		return ErrUnauthenticated
	}
	raw, _ := json.Marshal([]string{a.issuer, a.subject})
	m.actorHash = hash(raw)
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

// Dispatch delivers a bounded batch under row locks. A sink must deduplicate
// EventID: a process/commit failure after delivery can redeliver that same ID.
// No network destination is derived from a request. Failed sinks retain rows.
func (s Store) Dispatch(ctx context.Context, limit int, sink func(context.Context, Receipt) error) (int, error) {
	if limit < 1 || limit > 100 || sink == nil {
		return 0, ErrDenied
	}
	sent := 0
	for ; sent < limit; sent++ {
		err := s.dispatchOne(ctx, sink)
		if errors.Is(err, pgx.ErrNoRows) {
			return sent, nil
		}
		if err != nil {
			return sent, err
		}
	}
	return sent, nil
}
func (s Store) dispatchOne(ctx context.Context, sink func(context.Context, Receipt) error) error {
	tx, _, err := s.begin(ctx, nil)
	if err != nil {
		return err
	}
	defer rollback(tx)
	r := Receipt{}
	err = tx.QueryRow(ctx, s.sql(`SELECT event_id::text,resource_id::text,revision,epoch FROM spatial.mutation_outbox WHERE delivered_at IS NULL ORDER BY recorded_at,event_id LIMIT 1 FOR UPDATE SKIP LOCKED`)).Scan(&r.EventID, &r.ResourceID, &r.Revision, &r.Epoch)
	if errors.Is(err, pgx.ErrNoRows) {
		return err
	}
	if err != nil {
		return ErrUnavailable
	}
	delivered := sink(ctx, r) == nil
	if _, err = tx.Exec(ctx, s.sql(`UPDATE spatial.mutation_outbox SET attempts=attempts+1,delivered_at=CASE WHEN $2 THEN clock_timestamp() ELSE NULL END WHERE event_id=$1`), r.EventID, delivered); err != nil {
		return ErrUnavailable
	}
	if err = commit(ctx, tx, actor{}); err != nil {
		return err
	}
	if !delivered {
		return ErrUnavailable
	}
	return nil
}
