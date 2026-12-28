package access

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"sync/atomic"
)

// Journaled is one acknowledged security-reducing mutation: a revoke or a
// withdraw. Command carries the trusted internal idempotency key, so replaying
// it through the owning domain after a restore is the same logical command.
type Journaled struct {
	Routing      bool
	ActorIssuer  string
	ActorSubject string
	Command      Mutation
	Receipt      Receipt
}

// SecurityJournal durably records acknowledged security-reducing mutations
// outside the database, so a restore that loses them can replay them before
// protected serving resumes (docs/development/RECOVERY-SECURITY-FENCE.md).
type SecurityJournal interface {
	Record(context.Context, Journaled) error
}

var journal atomic.Pointer[SecurityJournal]

// UseSecurityJournal installs the process's journal before serving starts.
// Every Store in the process then journals revokes and withdrawals, including
// the authority adapters that domain stores construct internally.
func UseSecurityJournal(j SecurityJournal) {
	if j == nil {
		journal.Store(nil)
		return
	}
	journal.Store(&j)
}

type replayingKey struct{}

// Replaying marks ctx as the recovery reconciler's replay of a journaled
// command. The command is already in the journal, so it is not recorded again;
// otherwise every restart would append another copy of every entry.
func Replaying(ctx context.Context) context.Context {
	return context.WithValue(ctx, replayingKey{}, true)
}

func securityReducing(action string) bool { return action == "revoke" || action == "withdraw" }

// record runs after the mutation committed (or replayed its stored receipt).
// A failure answers ErrUnavailable: the client retries with the same key, the
// stored receipt replays, and the journal is written then. No acknowledgement
// leaves without a durable journal entry.
func (s Store) record(ctx context.Context, p Identity, c Mutation, r Receipt) error {
	j := journal.Load()
	if j == nil || !securityReducing(c.Action) || ctx.Value(replayingKey{}) != nil {
		return nil
	}
	issuer, subject, _, _ := p.Authority()
	c.Guard, c.RequirePrivateRead = nil, false
	if err := (*j).Record(ctx, Journaled{Routing: s.routing, ActorIssuer: issuer, ActorSubject: subject, Command: c, Receipt: r}); err != nil {
		return ErrUnavailable
	}
	return nil
}

// Applied reports whether this ledger already holds the receipt of the
// actor's keyed command, by the same actor/key identity Mutate uses.
func (s Store) Applied(ctx context.Context, issuer, subject, key string) (bool, error) {
	raw, _ := json.Marshal([]string{issuer, subject})
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return false, ErrUnavailable
	}
	defer tx.Rollback(context.WithoutCancel(ctx))
	var ok bool
	if err := tx.QueryRow(ctx, s.sql(`SELECT EXISTS(SELECT FROM spatial.mutation_receipts WHERE actor_hash=$1 AND key_hash=$2)`), digest.Hex(raw), digest.Hex([]byte(key))).Scan(&ok); err != nil {
		return false, ErrUnavailable
	}
	return ok, nil
}
