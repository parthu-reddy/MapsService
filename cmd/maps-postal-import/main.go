// maps-postal-import builds an inactive candidate from explicit source adapters.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"log/slog"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
)

func run(args []string, out io.Writer) int { return runWithLogs(args, out, os.Stderr) }
func runWithLogs(args []string, out, logs io.Writer) int {
	logger := slog.New(slog.NewJSONHandler(logs, nil))
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	runID := hex.EncodeToString(entropy[:])
	stage := "arguments"
	flags := flag.NewFlagSet("maps-postal-import", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var rootPath, release, dsn string
	var insecure, derivatives bool
	paths := map[string]*string{}
	flags.StringVar(&rootPath, "root", "", "read-only acquisition root")
	flags.StringVar(&release, "release", "", "inactive candidate UUID")
	flags.StringVar(&dsn, "dsn-file", "", "private staging DSN file")
	flags.BoolVar(&derivatives, "source-derivatives", false, "explicit adapter derivatives with checked parent objects")
	flags.BoolVar(&insecure, "local-insecure", false, "isolated local fixture only")
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		paths[role] = flags.String(role+"-manifest", "", "P01 manifest relative to root")
	}
	reply := func(counts ingestion.PostalCounts, err error) int {
		if err == nil {
			_ = json.NewEncoder(out).Encode(map[string]any{"status": "staged", "production_admitted": false, "counts": counts})
			return 0
		}
		issue := &ingestion.Issue{Status: 503, Code: "STAGING_UNAVAILABLE", Field: "worker"}
		_ = errors.As(err, &issue)
		logger.ErrorContext(context.Background(), "postal_import_failed", "operation", "postal_import", "stage", stage, "run_id", runID, "elapsed_seconds", time.Since(started).Seconds(), "error_kind", issue.Code)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "issue": issue})
		return 1
	}
	fail := func(err error) int { return reply(ingestion.PostalCounts{}, err) }
	if flags.Parse(args) != nil || flags.NArg() != 0 || rootPath == "" || dsn == "" || !ingestion.ReleaseID.MatchString(release) {
		return fail(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	stage = "source_root"
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return fail(&ingestion.Issue{Status: 400, Code: "ROOT_UNAVAILABLE", Field: "root"})
	}
	defer root.Close()
	manifests := map[string]json.RawMessage{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		f, e := root.Open(*paths[role])
		if e != nil {
			return fail(&ingestion.Issue{Status: 400, Code: "MANIFEST_UNAVAILABLE", Field: role})
		}
		info, e := f.Stat()
		if e != nil || !info.Mode().IsRegular() {
			_ = f.Close()
			return fail(&ingestion.Issue{Status: 400, Code: "INVALID_MANIFEST", Field: role})
		}
		raw, e := io.ReadAll(io.LimitReader(f, ingestion.ManifestLimit+1))
		_ = f.Close()
		if e != nil {
			return fail(e)
		}
		manifests[role] = raw
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 20*time.Second)
	defer cancel()
	stage = "source_validation"
	var candidate *ingestion.Postal
	if derivatives {
		candidate, err = ingestion.ValidatePostalDerivatives(ctx, root, manifests)
	} else {
		candidate, err = ingestion.ValidatePostal(ctx, root, manifests)
	}
	if err != nil {
		return fail(err)
	}
	stage = "database_config"
	config, err := database.ToolConfig(dsn, "maps-postal-import", insecure)
	if err != nil {
		return fail(err)
	}
	stage = "database_connect"
	conn, err := pgx.ConnectConfig(ctx, config)
	if err != nil {
		return fail(err)
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = conn.Close(c)
	}()
	stage = "inactive_staging"
	counts, err := ingestion.StagePostal(ctx, conn, release, candidate)
	return reply(counts, err)
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
