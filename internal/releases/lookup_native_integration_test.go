//go:build integration

package releases

import (
	"context"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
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
	pool, err := pgxpool.New(ctx, dsn(t, "spatial"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	s := Store{DB: pool, Engineering: true}
	cur, err := s.Current(ctx)
	if err != nil {
		t.Fatal(err)
	}
	got, err := s.Lookup(ctx, cur.SHA256)
	if err != nil || got.Manifest == nil || got.SHA256 != cur.SHA256 {
		t.Fatal("lookup", err)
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
	if _, err = admin.Exec(ctx, `UPDATE platform.release_sets SET state='admitted',revision=revision+1 WHERE sha256=$1`, cur.SHA256); err != nil {
		t.Fatal(err)
	}
	readmitted, err := s.Lookup(ctx, cur.SHA256)
	if err != nil || readmitted.Revision != revision+2 {
		t.Fatal("readmission fence", err)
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
	if _, err = admin.Exec(ctx, `UPDATE platform.release_artifacts SET payload=$2,payload_sha256=encode(sha256($2),'hex') WHERE sha256=$1`, ref, payload); err != nil {
		t.Fatal(err)
	}
	stopped, stop := context.WithCancel(ctx)
	stop()
	if _, err = s.Lookup(stopped, cur.SHA256); err == nil {
		t.Fatal("cancelled lookup")
	}
	if _, err = s.Lookup(ctx, cur.SHA256); err != nil || pool.Stat().AcquiredConns() != 0 {
		t.Fatal("capacity recovery", err)
	}
}
