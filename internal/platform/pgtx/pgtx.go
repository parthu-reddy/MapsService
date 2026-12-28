// Package pgtx ends database transactions.
package pgtx

import (
	"context"
	"time"

	"github.com/jackc/pgx/v5"
)

// Rollback ends tx within a second, also after the request that began it was cancelled. After a commit it does nothing.
func Rollback(tx pgx.Tx) {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	_ = tx.Rollback(ctx)
}
