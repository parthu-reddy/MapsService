package releases

import (
	"context"
	"encoding/json"
	"sort"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Retention returns the remaining public session window from the durable
// publication journal, using the database clock. It never publishes a candidate
// or renews an old window because a process restarted. Callers separately check
// artifact admission through Lookup before and after serving.
func (s Store) Retention(parent context.Context, hash string, window time.Duration) (time.Duration, error) {
	if !hashPattern.MatchString(hash) || window < time.Second || window > 24*time.Hour {
		return 0, ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return 0, access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL synchronous_commit=off`); err != nil {
		return 0, access.ErrUnavailable
	}
	remaining, err := s.retention(ctx, tx, hash, window)
	if err != nil {
		return 0, err
	}
	if err = tx.Commit(ctx); err != nil {
		return 0, access.ErrUnavailable
	}
	return remaining, nil
}

// WhileRetirable holds the publication singleton through a trusted local drain/
// close callback. A concurrent publisher cannot revive this set between its
// eligibility check and resource retirement. This read transaction never writes
// publication or user data; callbacks must remain bounded and must not publish.
func (s Store) WhileRetirable(parent context.Context, hash string, window time.Duration, fn func() error) error {
	if !hashPattern.MatchString(hash) || window < time.Second || window > 24*time.Hour || fn == nil {
		return ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'`); err != nil {
		return access.ErrUnavailable
	}
	remaining, err := s.retention(ctx, tx, hash, window)
	if err != nil {
		return err
	}
	var active bool
	if err = tx.QueryRow(ctx, `SELECT coalesce(release_sha256=$1,false) FROM platform.release_active WHERE singleton`, hash).Scan(&active); err != nil {
		return access.ErrUnavailable
	}
	if active || remaining > 0 {
		return ErrGate
	}
	if ctx.Err() != nil {
		return access.ErrUnavailable
	}
	return fn()
}

func (s Store) retention(ctx context.Context, tx pgx.Tx, hash string, window time.Duration) (time.Duration, error) {
	var err error
	// This is the same singleton lock order used by publication/review. One
	// connection observes the pointer, journal and current admission generation.
	var active *string
	var revision int64
	if err = tx.QueryRow(ctx, `SELECT release_sha256,revision FROM platform.release_active WHERE singleton FOR SHARE`).Scan(&active, &revision); err != nil {
		return 0, access.ErrUnavailable
	}
	v, err := load(ctx, tx, hash, false)
	if err != nil {
		return 0, err
	}
	return retentionFromJournal(ctx, tx, hash, window, active, revision, v)
}

// The caller holds the same publication and candidate shared locks. Reusing
// their already verified values inside this transaction never caches authority.
func retentionFromJournal(ctx context.Context, tx pgx.Tx, hash string, window time.Duration, active *string, revision int64, v candidate) (time.Duration, error) {
	journal, err := readPublicationJournal(ctx, tx, active, revision)
	if err != nil {
		return 0, err
	}
	selected := -1
	for i, p := range journal {
		if p.receipt.SHA256 == hash {
			selected = i
		}
	}
	var databaseNow time.Time
	if err = tx.QueryRow(ctx, `SELECT clock_timestamp()`).Scan(&databaseNow); err != nil {
		return 0, access.ErrUnavailable
	}
	remaining := time.Duration(0)
	if selected >= 0 && v.State == "admitted" && journal[selected].receipt.CandidateRevision == v.Revision {
		if active != nil && *active == hash {
			remaining = window
		} else if selected+1 < len(journal) {
			retiredAt := journal[selected+1].at
			if retiredAt.After(databaseNow) {
				return 0, access.ErrUnavailable
			}
			remaining = retiredAt.Add(window).Sub(databaseNow)
			if remaining < 0 {
				remaining = 0
			}
		}
	}
	return remaining, nil
}

// Shared durable journal parser. The caller holds release_active FOR SHARE (the
// publication lock order), so no new transition can race inventory projection.
type publication struct {
	receipt Receipt
	at      time.Time
}

func readPublicationJournal(ctx context.Context, tx pgx.Tx, active *string, revision int64) ([]publication, error) {
	var err error
	journal := []publication{}
	rows, err := tx.Query(ctx, `SELECT release_sha256,receipt,recorded_at FROM platform.release_events WHERE operation IN ('publish','revert') LIMIT 8193`)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	for rows.Next() {
		var p publication
		var raw []byte
		var hash string
		if rows.Scan(&hash, &raw, &p.at) != nil || len(raw) > 4096 || json.Unmarshal(raw, &p.receipt) != nil || p.receipt.SHA256 != hash || !hashPattern.MatchString(hash) || !hashPattern.MatchString(p.receipt.EventID) || p.receipt.ActiveRevision < 2 || p.receipt.CandidateRevision < 1 || p.at.IsZero() || len(journal) >= 8192 {
			rows.Close()
			return nil, access.ErrUnavailable
		}
		journal = append(journal, p)
	}
	err = rows.Err()
	rows.Close()
	if err != nil {
		return nil, access.ErrUnavailable
	}
	sort.Slice(journal, func(i, j int) bool { return journal[i].receipt.ActiveRevision < journal[j].receipt.ActiveRevision })
	for i, p := range journal {
		if p.receipt.ActiveRevision > revision || i > 0 && (journal[i-1].receipt.ActiveRevision == p.receipt.ActiveRevision || p.at.Before(journal[i-1].at)) {
			return nil, access.ErrUnavailable
		}
	}
	if active != nil && (len(journal) == 0 || journal[len(journal)-1].receipt.SHA256 != *active || journal[len(journal)-1].receipt.ActiveRevision != revision) {
		return nil, access.ErrUnavailable
	}

	return journal, nil
}
