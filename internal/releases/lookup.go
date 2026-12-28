package releases

import (
	"context"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Lookup rechecks an admitted set and every artifact. Revision is the candidate
// review revision, not the active pointer revision. Pool adapters use it as an
// admission fence so rejection followed by readmission cannot revive old leases.
// It does not publish a candidate or imply that it has ever served traffic.
func (s Store) Lookup(parent context.Context, hash string) (snapshot Snapshot, resultErr error) {
	observation := newReadObservation("release_lookup")
	defer func() { observation.finish(parent, resultErr) }()
	if !hashPattern.MatchString(hash) {
		return Snapshot{}, ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	observation.stage(0)
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	observation.stage(1)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL synchronous_commit=off`); err != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	observation.stage(2)
	v, err := load(ctx, tx, hash, false)
	if err != nil {
		return Snapshot{}, err
	}
	if v.State != "admitted" {
		return Snapshot{}, ErrGate
	}
	observation.stage(3)
	if err = s.resolve(ctx, tx, v.Manifest); err != nil {
		return Snapshot{}, err
	}
	observation.stage(4)
	if err = tx.Commit(ctx); err != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	return Snapshot{SHA256: hash, Revision: v.Revision, Manifest: &v.Manifest, Synthetic: s.Engineering}, nil
}
