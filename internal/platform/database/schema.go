package database

import (
	"context"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
)

// ErrSchemaCompatibility contains no database, SQL or user-content details.
var ErrSchemaCompatibility = errors.New("application schema is unsupported")

type SchemaConnection interface {
	BeginTx(context.Context, pgx.TxOptions) (pgx.Tx, error)
}

// CheckSchema refuses unknown, pending or changed migration history before an
// application opens its domain stores. It never migrates or repairs the database.
// The compiled window defaults to the exact embedded catalogue. Explicit future
// identities permit only reviewed additive overlap; no runtime range is trusted.
func CheckSchema(ctx context.Context, conn SchemaConnection) (Result, error) {
	result := Result{Action: "schema-check", Applied: []int{}}
	window, catalogue, err := compiledWindow()
	if err != nil {
		return result, ErrSchemaCompatibility
	}
	tx, err := conn.BeginTx(ctx, pgx.TxOptions{AccessMode: pgx.ReadOnly})
	if err != nil {
		return result, ErrSchemaCompatibility
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='250ms'; SET LOCAL statement_timeout='2s'`); err != nil {
		return result, ErrSchemaCompatibility
	}
	// The view exposes only migration identity/checksums. Service roles retain no
	// rights on the ledger, migration SQL, policy writes or other service data.
	rows, err := tx.Query(ctx, `SELECT version,name,sha256 FROM platform.application_schema ORDER BY version LIMIT $1`, len(catalogue)+1)
	if err != nil {
		return result, ErrSchemaCompatibility
	}
	count := 0
	for rows.Next() {
		var version int
		var name, checksum string
		if rows.Scan(&version, &name, &checksum) != nil || count >= len(catalogue) || version != catalogue[count].version || name != catalogue[count].name || checksum != catalogue[count].checksum {
			rows.Close()
			return result, ErrSchemaCompatibility
		}
		count++
	}
	err = rows.Err()
	rows.Close()
	if err != nil || count < window.Minimum || tx.Commit(ctx) != nil {
		return result, ErrSchemaCompatibility
	}
	result.Versions = count
	return result, nil
}
