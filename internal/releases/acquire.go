package releases

import (
	"context"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
	"time"
)

// ReadContext is scoped to one initial public request. Current uses the durable
// publication revision; Selected uses the candidate admission revision.
type ReadContext struct {
	Current   Snapshot
	Selected  Snapshot
	Remaining time.Duration
}

// AcquireSnapshot composes the previous Current/Retention/Lookup preflight under
// the same fresh publication/row locks and one acknowledged read transaction.
// An active set needs one full descriptor pass here, then the unchanged final
// live Lookup at the response fence. No result survives across requests.
func (s Store) AcquireSnapshot(parent context.Context, hash string, window time.Duration) (result ReadContext, resultErr error) {
	observation := newReadObservation("release_acquire_snapshot")
	defer func() { observation.finish(parent, resultErr) }()
	if hash != "" && !hashPattern.MatchString(hash) || window < time.Second || window > 24*time.Hour {
		return ReadContext{}, ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return ReadContext{}, access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	observation.stage(1)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL synchronous_commit=off`); err != nil {
		return ReadContext{}, access.ErrUnavailable
	}
	observation.stage(2)
	var active *string
	if err = tx.QueryRow(ctx, `SELECT release_sha256,revision FROM platform.release_active WHERE singleton FOR SHARE`).Scan(&active, &result.Current.Revision); err != nil {
		return ReadContext{}, access.ErrUnavailable
	}
	var selected candidate
	if active != nil {
		v, e := load(ctx, tx, *active, false)
		if e != nil {
			return ReadContext{}, e
		}
		if v.State != "admitted" {
			return ReadContext{}, ErrGate
		}
		observation.stage(3)
		if e = s.resolve(ctx, tx, v.Manifest); e != nil {
			return ReadContext{}, e
		}
		result.Current.SHA256 = *active
		result.Current.Manifest = &v.Manifest
		result.Current.Synthetic = s.Engineering
		if hash == "" || hash == *active {
			hash = *active
			selected = v
		}
	}
	if hash != "" {
		if result.Current.SHA256 != hash {
			observation.stage(2)
			v, e := load(ctx, tx, hash, false)
			if e != nil {
				return ReadContext{}, e
			}
			if v.State != "admitted" {
				return ReadContext{}, ErrGate
			}
			observation.stage(3)
			if e = s.resolve(ctx, tx, v.Manifest); e != nil {
				return ReadContext{}, e
			}
			selected = v
		}
		result.Selected = Snapshot{SHA256: hash, Revision: selected.Revision, Manifest: &selected.Manifest, Synthetic: s.Engineering}
		observation.stage(3)
		result.Remaining, err = retentionFromJournal(ctx, tx, hash, window, active, result.Current.Revision, selected)
		if err != nil {
			return ReadContext{}, err
		}
	}
	observation.stage(4)
	if tx.Commit(ctx) != nil {
		return ReadContext{}, access.ErrUnavailable
	}
	return result, nil
}
