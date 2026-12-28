package releases

import (
	"context"
	"sort"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Fence pins an admitted candidate's review generation, not its active pointer.
type Fence struct {
	SHA256   string `json:"sha256"`
	Revision int64  `json:"revision"`
}

// Hold keeps admission and artifact row locks through a trusted bounded domain
// callback. The callback must use ctx, buffer reads and commit its own domain
// transaction before returning. It cannot publish or mutate this read transaction.
// This permits a routing-owned queue without giving routing private spatial access.
func (s Store) Hold(parent context.Context, pins []Fence, fn func(context.Context, []Snapshot) error) error {
	if len(pins) != 2 || fn == nil || pins[0].SHA256 == pins[1].SHA256 {
		return ErrInput
	}
	for _, p := range pins {
		if !hashPattern.MatchString(p.SHA256) || p.Revision < 1 {
			return ErrInput
		}
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	tx, e := s.DB.Begin(ctx)
	if e != nil {
		return access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL idle_in_transaction_session_timeout='8s'`); e != nil {
		return access.ErrUnavailable
	}
	order := []int{0, 1}
	sort.Slice(order, func(i, j int) bool { return pins[order[i]].SHA256 < pins[order[j]].SHA256 })
	out := make([]Snapshot, 2)
	for _, i := range order {
		p := pins[i]
		v, e := load(ctx, tx, p.SHA256, false)
		if e != nil {
			return e
		}
		if v.State != "admitted" || v.Revision != p.Revision {
			return ErrGate
		}
		if e = s.resolve(ctx, tx, v.Manifest); e != nil {
			return e
		}
		out[i] = Snapshot{SHA256: p.SHA256, Revision: v.Revision, Manifest: &v.Manifest, Synthetic: s.Engineering}
	}
	// No read-transaction commit follows a successful domain commit: releasing
	// the locks cannot retroactively turn a committed queue mutation into failure.
	return fn(ctx, out)
}
