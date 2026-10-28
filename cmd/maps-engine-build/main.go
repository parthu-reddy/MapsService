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

	"mapsservice.local/maps/internal/enginejobs"
)

func run(ctx context.Context, args []string, out, logs io.Writer) int {
	started := time.Now()
	var random [16]byte
	_, _ = rand.Read(random[:])
	id := hex.EncodeToString(random[:])
	operation := "native_engine_build"
	stage := "arguments"
	attempt := 0
	log := func(cause, code string) {
		_ = json.NewEncoder(logs).Encode(map[string]any{"operation": operation, "stage": stage, "run_id": id, "elapsed_seconds": time.Since(started).Seconds(), "attempt": attempt, "error_kind": cause, "code": code})
	}
	fail := func(e error) int {
		cause, code := enginejobs.SafeCause(e)
		log(cause, code)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "run_id": id, "code": code})
		return 1
	}
	f := flag.NewFlagSet("maps-engine-build", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var c enginejobs.Config
	var policy, inspectSHA string
	f.StringVar(&c.Prepared, "prepared", "", "verified regional build-input folder")
	f.StringVar(&c.Output, "output-root", "", "private inactive engine workspace")
	f.StringVar(&c.Release, "release", "", "same prepared candidate UUID")
	f.StringVar(&c.EngineRoot, "engine-root", "", "read-only pinned Planetiler profile resources")
	f.StringVar(&c.RuntimeRoot, "native-root", "", "separate private Nominatim database workspace")
	f.StringVar(&policy, "policy", "", "reviewed engine policy file")
	f.BoolVar(&c.Resume, "resume", false, "resume exact job pins")
	f.BoolVar(&c.PauseAfterBuild, "pause-after-build", false, "pause after durable native build")
	f.StringVar(&inspectSHA, "inspect-completed", "", "inspect an exact completed manifest SHA256 without native execution or source parsing")
	parseErr := f.Parse(args)
	inspectMode := false
	f.Visit(func(flag *flag.Flag) {
		if flag.Name == "inspect-completed" {
			inspectMode = true
		}
	})
	if inspectMode {
		operation = "native_completed_inspection"
	}
	if parseErr != nil || f.NArg() != 0 || policy == "" || c.Prepared == "" && !inspectMode || c.Output == "" {
		return fail(os.ErrInvalid)
	}
	stage = "policy"
	file, e := os.Open(policy)
	if e != nil {
		return fail(e)
	}
	info, e := file.Stat()
	if e != nil || !info.Mode().IsRegular() {
		file.Close()
		return fail(os.ErrInvalid)
	}
	c.Policy, e = io.ReadAll(io.LimitReader(file, 65537))
	file.Close()
	if e != nil {
		return fail(e)
	}
	c.Notify = func(s string, n int) { stage = s; attempt = n; log("none", "") }
	if inspectMode {
		operation = "native_completed_inspection"
		stage = "completed_inspection"
		result, e := enginejobs.InspectCompleted(ctx, c, inspectSHA)
		if e != nil {
			return fail(e)
		}
		if json.NewEncoder(out).Encode(map[string]any{"run_id": id, "result": result}) != nil {
			return 1
		}
		return 0
	}
	result, e := enginejobs.Run(ctx, c)
	if e != nil {
		return fail(e)
	}
	_ = json.NewEncoder(out).Encode(map[string]any{"run_id": id, "result": result})
	return 0
}
func main() {
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	os.Exit(run(ctx, os.Args[1:], os.Stdout, os.Stderr))
}
