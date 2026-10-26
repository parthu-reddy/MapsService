// maps-osm-stream prepares inactive regional native build inputs on owned disk.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func run(ctx context.Context, args []string, out, diagnostics io.Writer) int {
	start := time.Now()
	var id [16]byte
	_, _ = rand.Read(id[:])
	runID := hex.EncodeToString(id[:])
	stage := "arguments"
	log := func(stage, cause, code string, blocks int64) {
		_ = json.NewEncoder(diagnostics).Encode(map[string]any{"operation": "osm_pbf_stream", "stage": stage, "run_id": runID, "elapsed_seconds": time.Since(start).Seconds(), "error_kind": cause, "code": code, "blocks": blocks})
	}
	fail := func(err error) int {
		cause, code := ingestion.SafeStreamCause(err)
		log(stage, cause, code, 0)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "run_id": runID, "code": code})
		return 1
	}
	flags := flag.NewFlagSet("maps-osm-stream", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var rootPath, manifestPath, budgetPath, outputPath, release, preparedPath, configPath string
	var resume bool
	var blocks int64
	flags.StringVar(&preparedPath, "prepared", "", "completed regional bundle for separate feature projection")
	flags.StringVar(&configPath, "config", "", "projection config under acquisition root")
	flags.StringVar(&rootPath, "root", "", "acquisition root")
	flags.StringVar(&manifestPath, "manifest", "", "source manifest under root")
	flags.StringVar(&budgetPath, "budget", "", "regional budget under root")
	flags.StringVar(&outputPath, "output-root", "", "owned inactive output root")
	flags.StringVar(&release, "release", "", "inactive candidate UUID")
	flags.BoolVar(&resume, "resume", false, "resume exact checkpoint")
	flags.Int64Var(&blocks, "blocks-per-run", 0, "pause after this many durable blocks; zero completes")
	if flags.Parse(args) != nil || flags.NArg() != 0 || rootPath == "" || (preparedPath == "" && (manifestPath == "" || budgetPath == "")) || (preparedPath != "" && (configPath == "" || manifestPath != "" || budgetPath != "")) || outputPath == "" || !ingestion.ReleaseID.MatchString(release) || blocks < 0 {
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
	if preparedPath != "" {
		stage = "projection_input"
		config, e := read(configPath)
		if e != nil {
			return fail(e)
		}
		prepared, e := os.OpenRoot(preparedPath)
		if e != nil {
			return fail(e)
		}
		defer prepared.Close()
		dest, e := os.OpenRoot(outputPath)
		if e != nil {
			return fail(e)
		}
		defer dest.Close()
		result, e := ingestion.ProjectPBFStream(ctx, prepared, dest, config, release, resume, blocks, func(s string, n int64) { stage = "projection_" + s; log(stage, "none", "", n) })
		if e != nil {
			return fail(e)
		}
		_ = json.NewEncoder(out).Encode(map[string]any{"run_id": runID, "result": result})
		return 0
	}
	manifest, err := read(manifestPath)
	if err != nil {
		return fail(err)
	}
	budget, err := read(budgetPath)
	if err != nil {
		return fail(err)
	}
	dest, err := os.OpenRoot(outputPath)
	if err != nil {
		return fail(err)
	}
	defer dest.Close()
	stage = "preparation"
	result, err := ingestion.PreparePBFStream(ctx, root, dest, manifest, budget, release, resume, blocks, func(s string, n int64) { stage = s; log(s, "none", "", n) })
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
