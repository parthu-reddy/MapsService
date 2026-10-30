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

	"mapsservice.local/maps/internal/nationaltiles"
)

func run(ctx context.Context, args []string, out, logs io.Writer) int {
	started := time.Now()
	var id [16]byte
	rand.Read(id[:])
	run := hex.EncodeToString(id[:])
	stage := "arguments"
	log := func(cause string) {
		_ = json.NewEncoder(logs).Encode(map[string]any{"operation": "local_country_search", "stage": stage, "run_id": run, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": cause})
	}
	fail := func(e error) int {
		code := nationaltiles.SafeCode(e)
		log(code)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "run_id": run, "code": code, "activated": false})
		return 1
	}
	f := flag.NewFlagSet("maps-national-search", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var c nationaltiles.Config
	var policy, approval string
	var preflight bool
	f.StringVar(&c.Source, "source", "", "canonical reviewed source file")
	f.StringVar(&c.Profile, "recipe", "", "canonical pinned native search configuration")
	f.StringVar(&c.Output, "output", "", "new inactive attempt directory")
	f.StringVar(&c.PolicySHA, "policy-sha256", "", "exact policy SHA256")
	f.StringVar(&policy, "policy", "", "reviewed policy document")
	f.StringVar(&approval, "approval", "", "explicit exact-source and resource review document")
	f.BoolVar(&preflight, "preflight", false, "read-only resource/source measurement; never authorizes or starts an import")
	if f.Parse(args) != nil || f.NArg() != 0 || policy == "" || !preflight && approval == "" || preflight && approval != "" || c.Source == "" || c.Profile == "" || c.Output == "" {
		return fail(nationaltiles.ErrPolicy)
	}
	read := func(path string) ([]byte, error) {
		file, e := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_NONBLOCK, 0)
		if e != nil {
			return nil, nationaltiles.ErrPolicy
		}
		defer file.Close()
		info, e := file.Stat()
		if e != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > nationaltiles.Limit {
			return nil, nationaltiles.ErrPolicy
		}
		b, e := io.ReadAll(io.LimitReader(file, nationaltiles.Limit+1))
		if e != nil || len(b) > nationaltiles.Limit {
			return nil, nationaltiles.ErrPolicy
		}
		return b, nil
	}
	stage = "review_documents"
	var err error
	c.Policy, err = read(policy)
	if err != nil {
		return fail(err)
	}
	if !preflight {
		c.Approval, err = read(approval)
		if err != nil {
			return fail(err)
		}
	}
	c.Notify = func(s string) { stage = s; log("none") }
	if preflight {
		stage = "read_only_preflight"
		result, err := nationaltiles.PreflightSearch(ctx, c)
		if err != nil {
			return fail(err)
		}
		log("none")
		if json.NewEncoder(out).Encode(map[string]any{"run_id": run, "preflight": result}) != nil {
			return 1
		}
		return 0
	}
	stage = "source_and_resource_admission"
	result, err := nationaltiles.RunSearch(ctx, c)
	if err != nil {
		return fail(err)
	}
	stage = "complete_pending_qa"
	log("none")
	if json.NewEncoder(out).Encode(map[string]any{"run_id": run, "result": result}) != nil {
		return 1
	}
	return 0
}

func main() {
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	os.Exit(run(ctx, os.Args[1:], os.Stdout, os.Stderr))
}
