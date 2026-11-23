package identity

import (
	"context"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

// The existing native relay test races requests but checks Retry-After only
// after they settle. This distinct PostgreSQL snapshot schedule forces a
// refusal against a conflicting INSERT absent from the waiter's snapshot.
func TestActorAdmissionConcurrentInsert(t *testing.T) {
	path := os.Getenv("MAPS_JAVA_RELAY_TEST_OPERATOR_DSN")
	if path == "" {
		t.Skip("requires owned disposable PostgreSQL fixture")
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal("fixture configuration unavailable")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	operator, err := pgxpool.New(ctx, strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("operator pool unavailable")
	}
	defer operator.Close()
	config, err := pgxpool.ParseConfig(strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("runtime configuration unavailable")
	}
	config.ConnConfig.RuntimeParams["role"] = "maps_relay"
	pool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("runtime pool unavailable")
	}
	defer pool.Close()
	// Keep the true remaining window below the old fallback of 60, without
	// depending on a tight minute-boundary scheduling assumption.
	var second float64
	if operator.QueryRow(ctx, `SELECT extract(second FROM clock_timestamp())`).Scan(&second) != nil {
		t.Fatal("database clock unavailable")
	}
	if second < 2 || second > 55 {
		wait := 2 - second
		if second > 55 {
			wait = 62 - second
		}
		timer := time.NewTimer(time.Duration(wait * float64(time.Second)))
		defer timer.Stop()
		select {
		case <-timer.C:
		case <-ctx.Done():
			t.Fatal("clock alignment deadline")
		}
	}
	actor := strings.Repeat("e", 64)
	if _, err := operator.Exec(ctx, `DELETE FROM platform.browser_identity_admission WHERE actor_hash=$1`, actor); err != nil {
		t.Fatal("owned quota cleanup failed")
	}
	tx, err := operator.Begin(ctx)
	if err != nil {
		t.Fatal("inserting transaction unavailable")
	}
	defer tx.Rollback(context.Background())
	var blocker int
	if tx.QueryRow(ctx, `SELECT pg_backend_pid()`).Scan(&blocker) != nil {
		t.Fatal("blocker identity unavailable")
	}
	if _, err := tx.Exec(ctx, `INSERT INTO platform.browser_identity_admission(actor_hash,operation,window_start,used)
VALUES($1,'export',date_trunc('minute',clock_timestamp()),1)`, actor); err != nil {
		t.Fatal("uncommitted quota insert failed")
	}
	type outcome struct {
		retry int
		err   error
	}
	result := make(chan outcome, 1)
	go func() {
		retry, err := (&PostgresRelayStore{pool: pool}).AdmitActor(ctx, actor, "export", 1)
		result <- outcome{retry, err}
	}()
	// Observe the actual transaction wait, rather than using a timing sleep.
	for {
		var waiting bool
		err := operator.QueryRow(ctx, `SELECT EXISTS(SELECT 1 FROM pg_stat_activity
WHERE $1=ANY(pg_blocking_pids(pid)) AND wait_event_type='Lock')`, blocker).Scan(&waiting)
		if err != nil {
			t.Fatal("conflict observation failed")
		}
		if waiting {
			break
		}
		select {
		case early := <-result:
			t.Fatalf("admission did not wait for conflicting insert: retry=%d failed=%t", early.retry, early.err != nil)
		case <-ctx.Done():
			t.Fatal("conflict wait deadline")
		case <-time.After(10 * time.Millisecond):
		}
	}
	if tx.Commit(ctx) != nil {
		t.Fatal("conflicting insert commit failed")
	}
	var got outcome
	select {
	case got = <-result:
	case <-ctx.Done():
		t.Fatal("admission completion deadline")
	}
	var expected, used int
	if operator.QueryRow(ctx, `SELECT greatest(1,least(60,ceil(extract(epoch FROM
window_start+interval '1 minute'-clock_timestamp()))::int)),used
FROM platform.browser_identity_admission WHERE actor_hash=$1 AND operation='export'`, actor).Scan(&expected, &used) != nil {
		t.Fatal("window oracle unavailable")
	}
	if got.err != nil || got.retry < expected || got.retry > expected+1 || got.retry == 60 || used != 1 {
		t.Fatalf("concurrent refusal retry=%d expected=%d used=%d failed=%t", got.retry, expected, used, got.err != nil)
	}
}
