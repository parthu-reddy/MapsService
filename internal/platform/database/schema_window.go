package database

import (
	"bytes"
	"context"
	"crypto/rand"
	_ "embed"
	"encoding/hex"
	"encoding/json"
	"io"
	"log/slog"
	"os"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// This is part of the compiled application, never runtime/operator/caller JSON.
// A zero minimum/consumer means the exact installed catalogue. Future migration
// identities must be reviewed and pinned before compiling a compatible old app.
//
//go:embed schema_window.json
var schemaWindowJSON []byte

type schemaIdentity struct {
	Version int    `json:"version"`
	Name    string `json:"name"`
	SHA256  string `json:"sha256"`
}
type schemaContract struct {
	Migration       int `json:"migration"`
	MinimumConsumer int `json:"minimum_consumer"`
}
type schemaWindow struct {
	Version   int              `json:"version"`
	Minimum   int              `json:"minimum"`
	Consumer  int              `json:"consumer"`
	Future    []schemaIdentity `json:"future"`
	Contracts []schemaContract `json:"contracts"`
}

// Separate two-int advisory namespace. A connection owns its shared consumer
// lock until it closes; a contract owns exclusive locks until commit/rollback.
const schemaConsumerNamespace int32 = 0x4d415043

var schemaDiagnostics = slog.New(slog.NewJSONHandler(os.Stderr, nil))

func parseWindow(raw []byte, installed []migration) (schemaWindow, []migration, error) {
	var w schemaWindow
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if len(raw) > 16384 || d.Decode(&w) != nil || d.Decode(new(any)) != io.EOF || w.Version != 1 || len(installed) == 0 || len(installed) > 4096 || len(w.Future) > 16 || len(w.Contracts) > 16 {
		return w, nil, ErrSchemaCompatibility
	}
	if w.Minimum == 0 {
		w.Minimum = len(installed)
	}
	if w.Consumer == 0 {
		w.Consumer = len(installed)
	}
	if w.Minimum < 1 || w.Minimum > len(installed) || w.Consumer < w.Minimum || w.Consumer > len(installed) {
		return w, nil, ErrSchemaCompatibility
	}
	catalogue := append([]migration{}, installed...)
	name := regexp.MustCompile(`^[0-9]{4}_[a-z0-9_]+\.sql$`)
	sum := regexp.MustCompile(`^[a-f0-9]{64}$`)
	for _, f := range w.Future {
		if f.Version != len(catalogue)+1 || f.Version > 4096 || !name.MatchString(f.Name) || f.Name[:4] != formatVersion(f.Version) || !sum.MatchString(f.SHA256) {
			return w, nil, ErrSchemaCompatibility
		}
		catalogue = append(catalogue, migration{version: f.Version, name: f.Name, checksum: f.SHA256})
	}
	prior := 0
	for _, c := range w.Contracts {
		if c.Migration <= prior || c.Migration > len(installed) || c.MinimumConsumer < 1 || c.MinimumConsumer > c.Migration {
			return w, nil, ErrSchemaCompatibility
		}
		prior = c.Migration
	}
	return w, catalogue, nil
}

func formatVersion(n int) string {
	return string([]byte{'0' + byte(n/1000), '0' + byte(n/100%10), '0' + byte(n/10%10), '0' + byte(n%10)})
}

func compiledWindow() (schemaWindow, []migration, error) {
	catalogue, err := load(files)
	if err != nil {
		return schemaWindow{}, nil, ErrSchemaCompatibility
	}
	return parseWindow(schemaWindowJSON, catalogue)
}

// ProtectPool must be installed before pool creation. Every actual SQL connection
// gets the shared lock before its catalogue check. The lock protects its own SQL
// transactions: loss kills those transactions, and reconnect must recheck. An
// unrelated heartbeat connection or TTL is deliberately not an ownership proof.
func ProtectPool(config *pgxpool.Config) {
	previous := config.AfterConnect
	config.AfterConnect = func(ctx context.Context, c *pgx.Conn) error {
		started := time.Now()
		refuse := func(stage, cause string) error {
			var id [16]byte
			_, _ = rand.Read(id[:])
			schemaDiagnostics.Error("schema_connection_refused", "operation", "application_schema", "stage", stage, "run_id", hex.EncodeToString(id[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
			return ErrSchemaCompatibility
		}
		w, _, err := compiledWindow()
		if err != nil {
			return refuse("compiled_window", "schema_unsupported")
		}
		var acquired bool
		if err = c.QueryRow(ctx, `SELECT pg_try_advisory_lock_shared($1::int,$2::int)`, schemaConsumerNamespace, w.Consumer).Scan(&acquired); err != nil || !acquired {
			return refuse("consumer_fence", "consumer_unavailable")
		}
		if _, err = CheckSchema(ctx, c); err != nil {
			return refuse("catalogue", "schema_unsupported")
		}
		if previous != nil {
			if err := previous(ctx, c); err != nil {
				return refuse("connection_hook", "hook_unavailable")
			}
		}
		return nil
	}
}

// Called inside the real migration transaction and migration serialization lock.
// Try-lock refuses immediately; no schema change precedes the consumer fence.
func fenceContract(ctx context.Context, tx pgx.Tx, minimum int) error {
	for consumer := 1; consumer < minimum; consumer++ {
		var acquired bool
		if err := tx.QueryRow(ctx, `SELECT pg_try_advisory_xact_lock($1::int,$2::int)`, schemaConsumerNamespace, consumer).Scan(&acquired); err != nil || !acquired {
			return ErrSchemaCompatibility
		}
	}
	return nil
}
