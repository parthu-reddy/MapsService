// maps-osm-stage streams a completed regional projection to inactive PostGIS.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/osmstaging"
)

func run(ctx context.Context, args []string, out, diagnostics io.Writer) int {
	start := time.Now()
	var id [16]byte
	_, _ = rand.Read(id[:])
	runID := hex.EncodeToString(id[:])
	stage := "arguments"
	var committed int64
	log := func(s string, n int64, cause, code string) {
		_ = json.NewEncoder(diagnostics).Encode(map[string]any{"operation": "osm_regional_staging", "stage": s, "run_id": runID, "elapsed_seconds": time.Since(start).Seconds(), "committed_features": n, "error_kind": cause, "code": code})
	}
	fail := func(err error) int {
		cause, code := osmstaging.SafeCause(err)
		log(stage, committed, cause, code)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "run_id": runID, "code": code})
		return 1
	}
	f := flag.NewFlagSet("maps-osm-stage", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var prepared, projection, budget, release, dsn string
	var chunks int
	var insecure bool
	f.StringVar(&prepared, "prepared", "", "completed regional preparation")
	f.StringVar(&projection, "projection", "", "completed regional projection")
	f.StringVar(&budget, "budget", "", "explicit database staging policy")
	f.StringVar(&release, "release", "", "inactive candidate UUID")
	f.StringVar(&dsn, "dsn-file", "", "private connection file")
	f.IntVar(&chunks, "chunks-per-run", 0, "pause after N database checkpoints")
	f.BoolVar(&insecure, "local-insecure", false, "owned local database only")
	if f.Parse(args) != nil || f.NArg() != 0 || prepared == "" || projection == "" || budget == "" || dsn == "" || !ingestion.ReleaseID.MatchString(release) || chunks < 0 {
		return fail(&ingestion.Issue{Code: "INVALID_ARGUMENT"})
	}
	stage = "input"
	bf, err := os.Open(budget)
	if err != nil {
		return fail(err)
	}
	raw, err := io.ReadAll(io.LimitReader(bf, ingestion.ManifestLimit+1))
	bf.Close()
	if err != nil {
		return fail(err)
	}
	p, err := os.OpenRoot(prepared)
	if err != nil {
		return fail(err)
	}
	defer p.Close()
	q, err := os.OpenRoot(projection)
	if err != nil {
		return fail(err)
	}
	defer q.Close()
	stage = "configuration"
	config, err := readConfig(dsn, insecure)
	if err != nil {
		return fail(err)
	}
	result, err := osmstaging.Run(ctx, osmstaging.Config{Prepared: p, Projected: q, Release: release, Budget: raw, Chunks: chunks, Connect: func(ctx context.Context) (*pgx.Conn, error) { return pgx.ConnectConfig(ctx, config) }, Notify: func(s string, n int64) { stage = s; committed = n; log(s, n, "none", "") }})
	if err != nil {
		return fail(err)
	}
	_ = json.NewEncoder(out).Encode(map[string]any{"run_id": runID, "result": result})
	return 0
}
func main() {
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	os.Exit(run(ctx, os.Args[1:], os.Stdout, os.Stderr))
}
