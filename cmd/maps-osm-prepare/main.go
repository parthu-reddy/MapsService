// maps-osm-prepare validates acquired bounded OSM XML and stages inactive inputs.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"github.com/jackc/pgx/v5"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func run(args []string, out io.Writer) int {
	return runWithDiagnostics(args, out, os.Stderr)
}

func runWithDiagnostics(args []string, out, diagnostics io.Writer) int {
	started := time.Now()
	var correlation [16]byte
	_, _ = rand.Read(correlation[:])
	runID := hex.EncodeToString(correlation[:])
	stage := "arguments"
	flags := flag.NewFlagSet("maps-osm-prepare", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var rootPath, manifestPath, configPath, release, dsn, output, format string
	var insecure bool
	flags.StringVar(&rootPath, "root", "", "acquisition root")
	flags.StringVar(&manifestPath, "manifest", "", "P01 manifest under root")
	flags.StringVar(&configPath, "config", "", "transform config under root")
	flags.StringVar(&release, "release", "", "inactive candidate UUID")
	flags.StringVar(&dsn, "dsn-file", "", "private ingestion DSN file")
	flags.StringVar(&output, "output-root", "", "owned bundle output directory")
	flags.StringVar(&format, "format", "osm-xml", "osm-xml or osm-pbf")
	flags.BoolVar(&insecure, "local-insecure", false, "local fixture only")
	fail := func(err error) int {
		i := &ingestion.Issue{Status: 503, Code: "STAGING_UNAVAILABLE", Field: "worker"}
		_ = errors.As(err, &i)
		reply := map[string]any{"status": "rejected", "issue": i}
		if format == "osm-pbf" {
			cause := "dependency_unavailable"
			switch i.Status {
			case 400, 422:
				cause = "invalid_input"
			case 413:
				cause = "byte_budget"
			case 408:
				cause = "canceled"
			case 409:
				cause = "conflict"
			}
			_ = json.NewEncoder(diagnostics).Encode(map[string]any{"operation": "osm_pbf_prepare", "stage": stage, "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": cause, "code": i.Code})
			reply["run_id"] = runID
		}
		_ = json.NewEncoder(out).Encode(reply)
		return 1
	}
	if flags.Parse(args) != nil || flags.NArg() != 0 || rootPath == "" || output == "" || dsn == "" || (format != "osm-xml" && format != "osm-pbf") || !ingestion.ReleaseID.MatchString(release) {
		return fail(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	stage = "acquisition"
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return fail(err)
	}
	defer root.Close()
	read := func(path string) ([]byte, error) {
		f, e := root.Open(path)
		if e != nil {
			return nil, e
		}
		defer f.Close()
		info, e := f.Stat()
		if e != nil || !info.Mode().IsRegular() {
			return nil, os.ErrInvalid
		}
		return io.ReadAll(io.LimitReader(f, ingestion.ManifestLimit+1))
	}
	manifest, err := read(manifestPath)
	if err != nil {
		return fail(err)
	}
	config, err := read(configPath)
	if err != nil {
		return fail(err)
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 20*time.Second)
	defer cancel()
	stage = "validation"
	var input *ingestion.OSM
	if format == "osm-pbf" {
		input, err = ingestion.ValidateOSMPBF(ctx, root, manifest, config)
	} else {
		input, err = ingestion.ValidateOSM(ctx, root, manifest, config)
	}
	if err != nil {
		return fail(err)
	}
	stage = "database"
	dbcfg, err := database.ToolConfig(dsn, "maps-osm-prepare", insecure)
	if err != nil {
		return fail(err)
	}
	conn, err := pgx.ConnectConfig(ctx, dbcfg)
	if err != nil {
		return fail(err)
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = conn.Close(c)
	}()
	// A validated export is still inactive. If staging fails, retain the bundle as
	// evidence; W05 owns job/checkpoint/orphan cleanup, not this preparation step.
	dest, err := os.OpenRoot(output)
	if err != nil {
		return fail(err)
	}
	defer dest.Close()
	stage = "bundle"
	bundle, err := ingestion.WriteOSMBundle(dest, release, input)
	if err != nil {
		return fail(err)
	}
	stage = "staging"
	if err = ingestion.StageOSM(ctx, conn, release, input); err != nil {
		return fail(err)
	}
	reply := input.Summary(release, bundle)
	if format == "osm-pbf" {
		reply["run_id"] = runID
		reply["source_format"] = "osm-pbf"
		_ = json.NewEncoder(diagnostics).Encode(map[string]any{"operation": "osm_pbf_prepare", "stage": "completed", "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": "none"})
	}
	_ = json.NewEncoder(out).Encode(reply)
	return 0
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
