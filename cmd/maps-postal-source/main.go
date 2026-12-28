// maps-postal-source prepares bounded inactive derivatives from explicit inputs.
package main

import (
	"bytes"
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

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

func run(args []string, out, logs io.Writer) int {
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	runID := hex.EncodeToString(entropy[:])
	stage := "arguments"
	fail := func(code string) int {
		_ = json.NewEncoder(logs).Encode(map[string]any{"operation": "postal_source_adapter", "stage": stage, "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": code})
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "code": code, "run_id": runID})
		return 1
	}
	f := flag.NewFlagSet("maps-postal-source", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	directory := f.String("directory", "", "explicit acquired CSV")
	sample := f.String("sample", "", "verified selected-source sample")
	directorySHA := f.String("directory-sha256", "", "exact acquired digest")
	sampleSHA := f.String("sample-sha256", "", "exact verified sample digest")
	if f.Parse(args) != nil || f.NArg() != 0 || *directory == "" || *sample == "" || len(*directorySHA) != 64 || len(*sampleSHA) != 64 {
		return fail("INVALID_ARGUMENT")
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(ctx, 20*time.Second)
	defer cancel()
	read := func(path, expected string, limit int64) ([]byte, error) {
		file, err := os.Open(path)
		if err != nil {
			return nil, errors.New("SOURCE_UNAVAILABLE")
		}
		defer file.Close()
		info, err := file.Stat()
		if err != nil || !info.Mode().IsRegular() || info.Size() > limit {
			return nil, errors.New("SOURCE_LIMIT")
		}
		raw, err := io.ReadAll(io.LimitReader(file, limit+1))
		if err != nil || int64(len(raw)) > limit || digest.Hex(raw) != expected {
			return nil, errors.New("SOURCE_HASH_MISMATCH")
		}
		return raw, nil
	}
	stage = "hash_before_parser"
	dir, err := read(*directory, *directorySHA, 32<<20)
	if err != nil {
		return fail(err.Error()) // Only the fixed code-owned classifications above.
	}
	boundaries, err := read(*sample, *sampleSHA, ingestion.AcquiredLimit)
	if err != nil {
		return fail(err.Error())
	}
	stage = "source_mapping"
	result, err := ingestion.AdaptPostalSource(ctx, bytes.NewReader(dir), boundaries)
	if err != nil {
		var issue *ingestion.Issue
		if errors.As(err, &issue) {
			return fail(issue.Code)
		}
		return fail("SOURCE_UNAVAILABLE")
	}
	stage = "output"
	if json.NewEncoder(out).Encode(map[string]any{"status": "prepared", "production_admitted": false, "directory_sha256": *directorySHA, "sample_sha256": *sampleSHA, "adapter_version": "postal-source-v1", "candidate": result, "derived_json": map[string]string{"directory": string(result.Directory), "boundaries": string(result.Boundaries)}}) != nil {
		return fail("OUTPUT_UNAVAILABLE")
	}
	_ = json.NewEncoder(logs).Encode(map[string]any{"operation": "postal_source_adapter", "stage": stage, "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": "none"})
	return 0
}

func main() { os.Exit(run(os.Args[1:], os.Stdout, os.Stderr)) }
