// Package database owns bounded forward migrations and synthetic engineering
// fixtures. Nothing here activates a source, product release, or user grant.
package database

import (
	"context"
	"crypto/sha256"
	"embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"regexp"
	"strconv"
	"time"

	"github.com/jackc/pgx/v5"
)

//go:embed sql/bootstrap.sql sql/fixtures.sql sql/migrations/*.sql
var files embed.FS

// LockKey is scoped to this application's database. Bootstrap, migration and
// fixture commands share a transaction lock, automatically released on abort.
const LockKey int64 = 0x4d41505344420001

type migration struct {
	version             int
	name, sql, checksum string
}

// Result contains safe identifiers, never a DSN, password, SQL or driver error.
type Result struct {
	Action        string `json:"action"`
	Applied       []int  `json:"applied"`
	Versions      int    `json:"versions"`
	FixtureSHA256 string `json:"fixture_sha256,omitempty"`
}

func digest(raw []byte) string { sum := sha256.Sum256(raw); return hex.EncodeToString(sum[:]) }

func load(source fs.FS) ([]migration, error) {
	entries, err := fs.ReadDir(source, "sql/migrations")
	if err != nil {
		return nil, err
	}
	out := []migration{}
	pattern := regexp.MustCompile(`^([0-9]{4})_[a-z0-9_]+\.sql$`)
	for _, entry := range entries {
		match := pattern.FindStringSubmatch(entry.Name())
		if entry.IsDir() || match == nil {
			return nil, errors.New("invalid migration filename")
		}
		version, _ := strconv.Atoi(match[1])
		if version != len(out)+1 {
			return nil, errors.New("migration versions must be contiguous")
		}
		raw, err := fs.ReadFile(source, "sql/migrations/"+entry.Name())
		if err != nil || len(raw) == 0 {
			return nil, errors.New("empty or unreadable migration")
		}
		out = append(out, migration{version, entry.Name(), string(raw), digest(raw)})
	}
	if len(out) == 0 {
		return nil, errors.New("no migrations")
	}
	return out, nil
}

func transaction(ctx context.Context, conn *pgx.Conn, owner bool, work func(pgx.Tx) error) error {
	tx, err := conn.Begin(ctx)
	if err != nil {
		return err
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='20s'; SET LOCAL idle_in_transaction_session_timeout='30s'; SET LOCAL search_path=pg_catalog`); err != nil {
		return err
	}
	if owner {
		if _, err = tx.Exec(ctx, `SET LOCAL ROLE maps_migrator`); err != nil {
			return err
		}
	}
	if _, err = tx.Exec(ctx, `SELECT pg_catalog.pg_advisory_xact_lock($1)`, LockKey); err != nil {
		return err
	}
	if err = work(tx); err != nil {
		return err
	}
	return tx.Commit(ctx)
}

// Bootstrap requires a dedicated database and an operator connection. Existing
// unsafe role names/foreign schema owners abort instead of being taken over.
func Bootstrap(ctx context.Context, conn *pgx.Conn) error {
	raw, _ := files.ReadFile("sql/bootstrap.sql")
	return transaction(ctx, conn, false, func(tx pgx.Tx) error { _, err := tx.Exec(ctx, string(raw)); return err })
}

func checkHistory(ctx context.Context, tx pgx.Tx, migrations []migration) (int, error) {
	rows, err := tx.Query(ctx, `SELECT version,name,sha256 FROM maps_migrations.versions ORDER BY version`)
	if err != nil {
		return 0, err
	}
	defer rows.Close()
	count := 0
	for rows.Next() {
		var version int
		var name, checksum string
		if err = rows.Scan(&version, &name, &checksum); err != nil {
			return 0, err
		}
		if count >= len(migrations) || version != migrations[count].version || name != migrations[count].name || checksum != migrations[count].checksum {
			return 0, errors.New("migration history differs from embedded build")
		}
		count++
	}
	return count, rows.Err()
}

func apply(ctx context.Context, conn *pgx.Conn, migrations []migration) (Result, error) {
	return applyWithContracts(ctx, conn, migrations, nil)
}

func applyWithContracts(ctx context.Context, conn *pgx.Conn, migrations []migration, contracts []schemaContract) (Result, error) {
	result := Result{Action: "migrate", Applied: []int{}}
	err := transaction(ctx, conn, true, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, `CREATE TABLE IF NOT EXISTS maps_migrations.versions (version integer PRIMARY KEY CHECK(version>0), name text NOT NULL UNIQUE, sha256 text NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'), applied_at timestamptz NOT NULL DEFAULT clock_timestamp())`); err != nil {
			return err
		}
		count, err := checkHistory(ctx, tx, migrations)
		if err != nil {
			return err
		}
		for _, m := range migrations[count:] {
			for _, rule := range contracts {
				if rule.Migration == m.version {
					if err = fenceContract(ctx, tx, rule.MinimumConsumer); err != nil {
						return err
					}
				}
			}
			if _, err = tx.Exec(ctx, m.sql); err != nil {
				return fmt.Errorf("migration %04d: %w", m.version, err)
			}
			if _, err = tx.Exec(ctx, `INSERT INTO maps_migrations.versions(version,name,sha256) VALUES($1,$2,$3)`, m.version, m.name, m.checksum); err != nil {
				return err
			}
			result.Applied = append(result.Applied, m.version)
		}
		result.Versions = len(migrations)
		return nil
	})
	if err != nil {
		return Result{Action: "migrate", Applied: []int{}}, err
	}
	return result, nil
}

func Migrate(ctx context.Context, conn *pgx.Conn) (Result, error) {
	migrations, err := load(files)
	if err != nil {
		return Result{}, err
	}
	window, _, err := compiledWindow()
	if err != nil {
		return Result{}, err
	}
	// Contract rules belong to this compiled migration catalogue. The existing
	// apply helper remains usable by integration-only fixture catalogues.
	return applyWithContracts(ctx, conn, migrations, window.Contracts)
}

// The frozen fixture projection excludes unrelated rows and uses WKT solely
// for these tiny exact-integer engineering geometries. It is not a data importer.
const fixtureQuery = `SELECT id::text,source_kind,label,revision,public.ST_AsText(geom),private_value::text FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000101'
UNION ALL SELECT id::text,source_kind,label,revision,public.ST_AsText(geom),private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000201'
UNION ALL SELECT id::text,source_kind,label,revision,public.ST_AsText(geom),'' FROM tiles_public.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000301' ORDER BY 1`

func snapshot(ctx context.Context, tx pgx.Tx) (string, error) {
	rows, err := tx.Query(ctx, fixtureQuery)
	if err != nil {
		return "", err
	}
	defer rows.Close()
	records := [][]any{}
	for rows.Next() {
		var id, kind, label, wkt, private string
		var revision int
		if err = rows.Scan(&id, &kind, &label, &revision, &wkt, &private); err != nil {
			return "", err
		}
		records = append(records, []any{id, kind, label, revision, wkt, private})
	}
	if err = rows.Err(); err != nil {
		return "", err
	}
	raw, err := json.Marshal(records)
	return string(raw), err
}

const expectedFixtures = `[["00000000-0000-4000-8000-000000000101","synthetic","Synthetic private area",1,"POLYGON((1 1,2 1,2 2,1 2,1 1))","{\"fixture\": \"spatial-private\"}"],["00000000-0000-4000-8000-000000000201","synthetic","Synthetic private path",1,"LINESTRING(1 1,2 2)","{\"fixture\": \"routing-private\"}"],["00000000-0000-4000-8000-000000000301","synthetic","Synthetic public area",1,"POLYGON((1 1,2 1,2 2,1 2,1 1))",""]]`

// Fixtures requires explicit synthetic opt-in and the exact migrated build.
// Conflicting existing fixture contents cause an atomic failure, never overwrite.
func Fixtures(ctx context.Context, conn *pgx.Conn, synthetic bool) (Result, error) {
	result := Result{Action: "fixtures", Applied: []int{}}
	if !synthetic {
		return result, errors.New("synthetic fixture acknowledgement required")
	}
	migrations, err := load(files)
	if err != nil {
		return result, err
	}
	err = transaction(ctx, conn, true, func(tx pgx.Tx) error {
		count, err := checkHistory(ctx, tx, migrations)
		if err != nil {
			return err
		}
		if count != len(migrations) {
			return errors.New("pending migrations")
		}
		raw, _ := files.ReadFile("sql/fixtures.sql")
		if _, err = tx.Exec(ctx, string(raw)); err != nil {
			return err
		}
		actual, err := snapshot(ctx, tx)
		if err != nil {
			return err
		}
		if actual != expectedFixtures {
			return errors.New("existing fixture differs; preserved without overwrite")
		}
		result.Versions = count
		result.FixtureSHA256 = digest([]byte(actual))
		return nil
	})
	if err != nil {
		return Result{Action: "fixtures", Applied: []int{}}, err
	}
	return result, nil
}
