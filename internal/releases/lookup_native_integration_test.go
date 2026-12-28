//go:build integration

package releases

import (
	"context"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Runs after TestNativeReleases in the same owned disposable database. The
// operator faults only admission/bytes; production service credentials stay read-only.
func TestNativeReleaseLookup(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	admin, err := pgx.Connect(ctx, dsn(t, "operator"))
	if err != nil {
		t.Fatal(err)
	}
	defer admin.Close(context.Background())
	poolConfig, err := pgxpool.ParseConfig(dsn(t, "spatial"))
	if err != nil {
		t.Fatal("native pool configuration invalid")
	}
	poolConfig.MaxConns = 1
	pool, err := pgxpool.NewWithConfig(ctx, poolConfig)
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	observed := &readCommitDB{pool: pool}
	s := Store{DB: observed, Engineering: true}
	cur, err := s.Current(ctx)
	if err != nil {
		t.Fatal(err)
	}
	got, err := s.Lookup(ctx, cur.SHA256)
	if err != nil || got.Manifest == nil || got.SHA256 != cur.SHA256 {
		t.Fatal("lookup", err)
	}
	// Serving locks must not force synchronous WAL commits for a transaction
	// that has no application writes. Publication keeps its configured durability.
	if _, err = s.Retention(ctx, cur.SHA256, time.Hour); err != nil {
		t.Fatal("read retention", err)
	}
	if len(observed.modes) != 3 {
		t.Fatal("read commit observations", observed.modes)
	}
	for _, mode := range observed.modes {
		if mode != "off" {
			t.Fatal("serving read forced WAL durability", observed.modes)
		}
	}
	tx, actor, err := access.BeginStaff(ctx, s.DB, principal{"publisher", time.Now().Add(time.Hour), true}, true)
	if err != nil {
		t.Fatal("normal publisher begin", err)
	}
	defer pgtx.Rollback(tx)
	if err = actor.Commit(ctx, tx); err != nil || observed.modes[3] != "on" {
		t.Fatal("read setting changed publisher durability", err, observed.modes)
	}
	var inherited string
	if err = pool.QueryRow(ctx, `SHOW synchronous_commit`).Scan(&inherited); err != nil || inherited != "on" {
		t.Fatal("read setting leaked to pooled connection", err, inherited)
	}
	observed.failCommit = true
	failed, err := s.Lookup(ctx, cur.SHA256)
	if err != access.ErrUnavailable || failed.Manifest != nil {
		t.Fatal("failed read commit released a result", err)
	}
	observed.failCommit = false
	if _, err = s.Lookup(ctx, cur.SHA256); err != nil || pool.Stat().AcquiredConns() != 0 {
		t.Fatal("read commit failure leaked capacity", err)
	}
	t.Logf("actual_transaction_commit_modes=%v default_publisher_durability=%s no_application_writes_in_read_transactions=true", observed.modes, inherited)
	// One real connection, one transaction and one21-query descriptor batch
	// replace three initial reads; public CAS and candidate revisions stay distinct.
	for _, requested := range []string{"", cur.SHA256} {
		begins, batches := observed.begins, observed.batches
		initial, e := s.AcquireSnapshot(ctx, requested, time.Hour)
		if e != nil || initial.Current.SHA256 != cur.SHA256 || initial.Current.Revision != cur.Revision || initial.Selected.SHA256 != got.SHA256 || initial.Selected.Revision != got.Revision || initial.Remaining != time.Hour || observed.begins != begins+1 || observed.batches != batches+1 || pool.Stat().AcquiredConns() != 0 {
			t.Fatal("atomic current admission", e, initial, observed.begins-begins, observed.batches-batches)
		}
	}
	var old string
	if e := admin.QueryRow(ctx, `SELECT sha256 FROM platform.release_sets s WHERE state='admitted' AND sha256<>$1 AND NOT EXISTS(SELECT 1 FROM platform.release_native_retirements n WHERE n.release_sha256=s.sha256) ORDER BY sha256 LIMIT 1`, cur.SHA256).Scan(&old); e != nil {
		t.Fatal("distinct admitted seed", e)
	}
	oldLookup, e := s.Lookup(ctx, old)
	if e != nil {
		t.Fatal(e)
	}
	oldRetention, e := s.Retention(ctx, old, time.Hour)
	if e != nil {
		t.Fatal(e)
	}
	begins, batches := observed.begins, observed.batches
	oldInitial, e := s.AcquireSnapshot(ctx, old, time.Hour)
	if e != nil || oldInitial.Current.SHA256 != cur.SHA256 || oldInitial.Selected.SHA256 != oldLookup.SHA256 || oldInitial.Selected.Revision != oldLookup.Revision || oldInitial.Remaining > oldRetention || oldRetention-oldInitial.Remaining > time.Second || observed.begins != begins+1 || observed.batches != batches+2 {
		t.Fatal("atomic retained set", e, oldInitial.Remaining, oldRetention)
	}
	observed.failCommit = true
	invalid, e := s.AcquireSnapshot(ctx, "", time.Hour)
	if e != access.ErrUnavailable || invalid.Current.Manifest != nil || invalid.Selected.Manifest != nil {
		t.Fatal("atomic failed commit exposed results", e)
	}
	observed.failCommit = false
	if _, e = (Store{DB: pool}).AcquireSnapshot(ctx, "", time.Hour); e != ErrGate {
		t.Fatal("atomic synthetic fence", e)
	}
	if _, err = (Store{DB: pool}).Lookup(ctx, cur.SHA256); err != ErrGate {
		t.Fatal("synthetic fence", err)
	}
	var revision int64
	if err = admin.QueryRow(ctx, `SELECT revision FROM platform.release_sets WHERE sha256=$1`, cur.SHA256).Scan(&revision); err != nil {
		t.Fatal(err)
	}
	if got.Revision != revision {
		t.Fatal("lookup uses pointer revision")
	}
	if _, err = admin.Exec(ctx, `UPDATE platform.release_sets SET state='rejected',revision=revision+1 WHERE sha256=$1`, cur.SHA256); err != nil {
		t.Fatal(err)
	}
	if _, err = s.Lookup(ctx, cur.SHA256); err != ErrGate {
		t.Fatal("rejection", err)
	}
	if _, err = s.AcquireSnapshot(ctx, "", time.Hour); err != ErrGate {
		t.Fatal("atomic rejection", err)
	}
	if _, err = admin.Exec(ctx, `UPDATE platform.release_sets SET state='admitted',revision=revision+1 WHERE sha256=$1`, cur.SHA256); err != nil {
		t.Fatal(err)
	}
	readmitted, err := s.Lookup(ctx, cur.SHA256)
	if err != nil || readmitted.Revision != revision+2 {
		t.Fatal("readmission fence", err)
	}
	atomicReadmitted, err := s.AcquireSnapshot(ctx, "", time.Hour)
	if err != nil || atomicReadmitted.Selected.Revision != revision+2 || atomicReadmitted.Remaining != 0 {
		t.Fatal("atomic readmission renewed publication", err)
	}
	// Restore the isolated prior seed exactly so the separate restart oracle
	// remains unchanged. These are labelled operator fault injections.
	if _, err = admin.Exec(ctx, `UPDATE platform.release_sets SET revision=$2 WHERE sha256=$1`, cur.SHA256, revision); err != nil {
		t.Fatal(err)
	}
	ref := got.Manifest.Components["graph"].SHA256
	var payload []byte
	if err = admin.QueryRow(ctx, `SELECT payload FROM platform.release_artifacts WHERE sha256=$1`, ref).Scan(&payload); err != nil {
		t.Fatal(err)
	}
	if _, err = admin.Exec(ctx, `UPDATE platform.release_artifacts SET payload=$2,payload_sha256=encode(sha256($2),'hex') WHERE sha256=$1`, ref, []byte("corrupted fixture")); err != nil {
		t.Fatal(err)
	}
	if _, err = s.Lookup(ctx, cur.SHA256); err != ErrCompatibility {
		t.Fatal("payload integrity", err)
	}
	if _, err = s.AcquireSnapshot(ctx, "", time.Hour); err != ErrCompatibility {
		t.Fatal("atomic payload integrity", err)
	}
	if _, err = admin.Exec(ctx, `UPDATE platform.release_artifacts SET payload=$2,payload_sha256=encode(sha256($2),'hex') WHERE sha256=$1`, ref, payload); err != nil {
		t.Fatal(err)
	}
	stopped, stop := context.WithCancel(ctx)
	stop()
	if _, err = s.Lookup(stopped, cur.SHA256); err == nil {
		t.Fatal("cancelled lookup")
	}
	if _, err = s.AcquireSnapshot(stopped, "", time.Hour); err == nil {
		t.Fatal("cancelled atomic read")
	}
	if _, err = s.Lookup(ctx, cur.SHA256); err != nil || pool.Stat().AcquiredConns() != 0 {
		t.Fatal("capacity recovery", err)
	}
}

// Observe the actual transaction-local server setting at commit, not the SQL
// string. This seam never changes a setting or the owning application state.
type readCommitDB struct {
	pool            *pgxpool.Pool
	modes           []string
	failCommit      bool
	begins, batches int
}

func (d *readCommitDB) Begin(ctx context.Context) (pgx.Tx, error) {
	tx, err := d.pool.Begin(ctx)
	if err != nil {
		return nil, err
	}
	d.begins++
	return &readCommitTx{Tx: tx, owner: d}, nil
}

type readCommitTx struct {
	pgx.Tx
	owner *readCommitDB
}

func (t *readCommitTx) Commit(ctx context.Context) error {
	var mode string
	if err := t.Tx.QueryRow(ctx, `SHOW synchronous_commit`).Scan(&mode); err != nil {
		return err
	}
	t.owner.modes = append(t.owner.modes, mode)
	if t.owner.failCommit {
		_ = t.Tx.Rollback(ctx)
		return access.ErrUnavailable
	}
	return t.Tx.Commit(ctx)
}

func (t *readCommitTx) SendBatch(ctx context.Context, b *pgx.Batch) pgx.BatchResults {
	t.owner.batches++
	return t.Tx.SendBatch(ctx, b)
}
