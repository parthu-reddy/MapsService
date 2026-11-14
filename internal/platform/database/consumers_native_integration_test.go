//go:build integration

package database

import (
	"context"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

func TestNativeSchemaConsumers(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	admin, err := rollingConn(ctx, "operator")
	if err != nil {
		t.Fatal("owned operator connection")
	}
	defer admin.Close(context.Background())
	var baselineVersion int
	if err = admin.QueryRow(ctx, `SELECT max(version) FROM maps_migrations.versions`).Scan(&baselineVersion); err != nil {
		t.Fatal("owned migration identity unavailable", err)
	}
	config, err := pgxpool.ParseConfig(rollingDSN("spatial"))
	if err != nil {
		t.Fatal("pool config")
	}
	config.MaxConns = 2
	config.AfterConnect = func(ctx context.Context, c *pgx.Conn) error {
		var n int
		err := c.QueryRow(ctx, `SELECT count(*)::int FROM pg_locks WHERE pid=pg_backend_pid() AND locktype='advisory' AND mode='ShareLock' AND classid=$1 AND objid=$2 AND granted`, schemaConsumerNamespace, baselineVersion).Scan(&n)
		if err != nil || n != 1 {
			return ErrSchemaCompatibility
		}
		return nil
	}
	ProtectPool(config)
	pool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("pool create")
	}
	defer pool.Close()
	one, err := pool.Acquire(ctx)
	if err != nil {
		t.Fatal("protected connect")
	}
	two, err := pool.Acquire(ctx)
	if err != nil {
		t.Fatal("second protected connect")
	}
	defer one.Release()
	defer two.Release()
	refuse := func(want bool) {
		t.Helper()
		tx, err := admin.Begin(ctx)
		if err != nil {
			t.Fatal("fence transaction")
		}
		defer tx.Rollback(ctx)
		err = fenceContract(ctx, tx, baselineVersion+1)
		if want && err != ErrSchemaCompatibility || !want && err != nil {
			t.Fatal("wrong live-consumer fence", want, err)
		}
	}
	refuse(true)
	// Terminating one exact serving backend cannot remove the other connection's
	// lease. Its own SQL dies; the replacement is independently gated.
	var killed bool
	if err = admin.QueryRow(ctx, `SELECT pg_terminate_backend($1)`, one.Conn().PgConn().PID()).Scan(&killed); err != nil || !killed {
		t.Fatal("exact backend termination")
	}
	if err = one.Conn().Ping(ctx); err == nil {
		t.Fatal("dead SQL connection still usable")
	}
	one.Release()
	refuse(true)
	two.Release()
	pool.Close()
	refuse(false)
	// A contract holding its exclusive fence wins before a connecting old pool
	// can check the catalogue. A failed connection must not retain shared locks.
	tx, err := admin.Begin(ctx)
	if err != nil {
		t.Fatal("fence begin")
	}
	defer tx.Rollback(ctx)
	if err = fenceContract(ctx, tx, baselineVersion+1); err != nil {
		t.Fatal("exclusive fence")
	}
	blocked, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("blocked pool construction")
	}
	if err = blocked.Ping(ctx); err == nil {
		t.Fatal("old startup entered fenced schema")
	}
	blocked.Close()
	if err = tx.Rollback(ctx); err != nil {
		t.Fatal("fence abort")
	}
	restored, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("restored pool")
	}
	if err = restored.Ping(ctx); err != nil {
		t.Fatal("fence abort leaked lease")
	}
	restored.Close()
	refuse(false)
	cancelled, stop := context.WithCancel(ctx)
	stop()
	cancelledPool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("cancelled pool construction")
	}
	if err = cancelledPool.Ping(cancelled); err == nil {
		t.Fatal("cancelled startup admitted")
	}
	cancelledPool.Close()
	refuse(false)
}
