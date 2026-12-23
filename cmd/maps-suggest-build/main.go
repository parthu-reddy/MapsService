// Command maps-suggest-build writes the type-ahead index from a restored,
// read-only Nominatim database. It is run by an operator, offline.
package main

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"io/fs"
	"os"
	"os/signal"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/countrysearch"
	"mapsservice.local/maps/internal/suggest"
)

var (
	digest = regexp.MustCompile(`^[a-f0-9]{64}$`)
	// The characters keep the path from adding settings to the connection string.
	socketPath = regexp.MustCompile(`^/[A-Za-z0-9._/-]*$`)
)

func clean(path string) bool { return filepath.IsAbs(path) && filepath.Clean(path) == path }

func connect(ctx context.Context, socket string) (*pgx.Conn, error) {
	config, e := pgx.ParseConfig("host=" + socket + " port=5432 dbname=nominatim user=www-data sslmode=disable")
	if e != nil {
		return nil, e
	}
	config.ConnectTimeout = 5 * time.Second
	config.Password = ""
	// The long read must not be cut off by a server default.
	config.RuntimeParams = map[string]string{"default_transaction_read_only": "on", "statement_timeout": "0"}
	return pgx.ConnectConfig(ctx, config)
}

// begin opens a read-only snapshot and reads the database identity in it.
func begin(ctx context.Context, conn *pgx.Conn) (pgx.Tx, countrysearch.Marker, error) {
	tx, e := conn.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if e != nil {
		return nil, countrysearch.Marker{}, e
	}
	m, e := countrysearch.ReadMarker(ctx, tx)
	if e != nil {
		tx.Rollback(ctx)
		return nil, countrysearch.Marker{}, e
	}
	return tx, m, nil
}

// remove deletes the output directory this run created.
func remove(output string) {
	os.Remove(filepath.Join(output, suggest.ManifestFile))
	os.Remove(filepath.Join(output, suggest.IndexFile))
	os.Remove(output)
}

func run(ctx context.Context, args []string, out, logs io.Writer) int {
	started := time.Now()
	var id [16]byte
	rand.Read(id[:])
	runID := hex.EncodeToString(id[:])
	stage := "arguments"
	log := func(cause string) {
		_ = json.NewEncoder(logs).Encode(map[string]any{"operation": "suggest_build", "stage": stage, "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": cause})
	}
	fail := func(code string) int {
		if ctx.Err() != nil {
			code = "CANCELLED"
		}
		log(code)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "run_id": runID, "code": code})
		return 1
	}
	f := flag.NewFlagSet("maps-suggest-build", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var socket, source, recipe, output string
	f.StringVar(&socket, "socket", "", "directory of the PostgreSQL socket")
	f.StringVar(&source, "source-sha256", "", "expected source SHA256")
	f.StringVar(&recipe, "recipe-sha256", "", "expected search recipe SHA256")
	f.StringVar(&output, "output", "", "new index directory")
	if f.Parse(args) != nil || f.NArg() != 0 || !clean(socket) || !socketPath.MatchString(socket) || !digest.MatchString(source) || !digest.MatchString(recipe) || !clean(output) {
		return fail("INVALID_ARGUMENTS")
	}
	if _, e := os.Lstat(output); e == nil {
		return fail("OUTPUT_EXISTS")
	} else if !errors.Is(e, fs.ErrNotExist) {
		return fail("INVALID_ARGUMENTS")
	}

	stage = "connect"
	log("none")
	conn, e := connect(ctx, socket)
	if e != nil {
		return fail("DATABASE_UNAVAILABLE")
	}
	defer conn.Close(context.WithoutCancel(ctx))
	stage = "source_marker"
	log("none")
	tx, marker, e := begin(ctx, conn)
	if e != nil {
		return fail("DATABASE_UNAVAILABLE")
	}
	if marker.Source != source || marker.Recipe != recipe {
		return fail("SOURCE_MISMATCH")
	}

	stage = "build"
	log("none")
	if e := os.Mkdir(output, 0700); errors.Is(e, fs.ErrExist) {
		return fail("OUTPUT_EXISTS")
	} else if e != nil {
		return fail("BUILD_FAILED")
	}
	built := false
	defer func() {
		if !built {
			remove(output)
		}
	}()
	identity := suggest.Identity{Source: marker.Source, Recipe: marker.Recipe, System: marker.System}
	manifest, e := suggest.Build(ctx, output, identity, suggest.DatabaseRows(ctx, tx), suggest.Options{})
	if e != nil && !errors.Is(e, suggest.ErrInvalid) {
		return fail("DATABASE_READ_FAILED")
	} else if e != nil {
		return fail("BUILD_FAILED")
	}

	// The build's snapshot cannot show a change made while it ran.
	stage = "final_marker"
	log("none")
	if e := tx.Rollback(ctx); e != nil {
		return fail("DATABASE_UNAVAILABLE")
	}
	last, after, e := begin(ctx, conn)
	if e != nil {
		return fail("DATABASE_UNAVAILABLE")
	}
	last.Rollback(ctx)
	if after != marker {
		return fail("SOURCE_MISMATCH")
	}
	raw, e := os.ReadFile(filepath.Join(output, suggest.ManifestFile))
	if e != nil {
		return fail("BUILD_FAILED")
	}
	sum := sha256.Sum256(raw)
	if json.NewEncoder(out).Encode(map[string]any{"status": "built", "run_id": runID, "manifest": manifest, "manifest_sha256": hex.EncodeToString(sum[:])}) != nil {
		return 1
	}
	built = true
	stage = "complete"
	log("none")
	return 0
}

func main() {
	// The connection is decided by the flags alone.
	for _, entry := range os.Environ() {
		if name, _, _ := strings.Cut(entry, "="); strings.HasPrefix(name, "PG") {
			os.Unsetenv(name)
		}
	}
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	os.Exit(run(ctx, os.Args[1:], os.Stdout, os.Stderr))
}
