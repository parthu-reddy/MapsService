// maps-postal-graph builds an explicit bounded synthetic snapshot, never an
// active release. Actual source admission requires the separate release gate.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/postalgraph"
)

func run(args []string, out io.Writer) int {
	started := time.Now()
	var correlation [16]byte
	if _, err := rand.Read(correlation[:]); err != nil {
		return 1
	}
	runID := hex.EncodeToString(correlation[:])
	stage := "arguments"
	f := flag.NewFlagSet("maps-postal-graph", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var release, dsn, acceptanceFile string
	var synthetic, insecure bool
	f.StringVar(&release, "release", "", "explicit inactive synthetic read snapshot UUID")
	f.StringVar(&dsn, "dsn-file", "", "private operator DSN file")
	f.StringVar(&acceptanceFile, "source-acceptance-file", "", "explicit release-bound source decision and role hashes")
	f.BoolVar(&synthetic, "synthetic", false, "acknowledge engineering fixture scope")
	f.BoolVar(&insecure, "local-insecure", false, "owned local fixture only")
	fail := func(err error) int {
		code := "GRAPH_BUILD_UNAVAILABLE"
		var issue postalgraph.Issue
		if errors.As(err, &issue) {
			code = string(issue)
		}
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "failed", "code": code, "error_kind": code, "operation": "postal_graph_build", "stage": stage, "run_id": runID, "elapsed_ms": time.Since(started).Seconds() * 1000, "production_admitted": false})
		return 1
	}
	if f.Parse(args) != nil || f.NArg() != 0 || !postalgraph.ValidRelease(release) || dsn == "" || synthetic == (acceptanceFile != "") {
		return fail(postalgraph.Issue("INVALID_ARGUMENT"))
	}
	var acceptance postalgraph.SourceAcceptance
	if acceptanceFile != "" {
		stage = "source_acceptance"
		var err error
		acceptance, err = postalgraph.ReadAcceptance(acceptanceFile, release)
		if err != nil {
			return fail(err)
		}
	}
	stage = "connection"
	cfg, err := readConfig(dsn, insecure)
	if err != nil {
		return fail(err)
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 25*time.Second)
	defer cancel()
	conn, err := pgx.ConnectConfig(ctx, cfg)
	if err != nil {
		return fail(err)
	}
	defer func() {
		c, stop := context.WithTimeout(context.Background(), time.Second)
		defer stop()
		_ = conn.Close(c)
	}()
	var r postalgraph.Report
	stage = "build"
	if acceptanceFile != "" {
		r, err = postalgraph.BuildAccepted(ctx, conn, release, acceptance)
	} else {
		r, err = postalgraph.Build(ctx, conn, release)
	}
	if err != nil {
		return fail(err)
	}
	encoded, _ := json.Marshal(r)
	var result map[string]any
	_ = json.Unmarshal(encoded, &result)
	result["operation"], result["stage"], result["run_id"], result["elapsed_ms"], result["error_kind"] = "postal_graph_build", "complete", runID, time.Since(started).Seconds()*1000, "none"
	_ = json.NewEncoder(out).Encode(result)
	if r.Status != "built" {
		return 1
	}
	return 0
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
