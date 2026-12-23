// Command maps-suggest-build writes the type-ahead index of India from two
// exports: scripts/national/suggest_osm.py (OpenStreetMap) and
// scripts/national/suggest_overture.py (Overture places). It is run by an
// operator, offline, and needs no database.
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
	"syscall"
	"time"

	"mapsservice.local/maps/internal/suggest"
)

func clean(path string) bool { return filepath.IsAbs(path) && filepath.Clean(path) == path }

// sourceOf reads the hash of the file an export was made from.
func sourceOf(path string) (string, error) {
	raw, e := os.ReadFile(path)
	if e != nil {
		return "", e
	}
	var v struct {
		Source string `json:"source_sha256"`
	}
	return v.Source, json.Unmarshal(raw, &v)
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
	var osm, overture, output string
	f.StringVar(&osm, "osm", "", "directory written by suggest_osm.py")
	f.StringVar(&overture, "overture", "", "directory written by suggest_overture.py")
	f.StringVar(&output, "output", "", "new index directory")
	if f.Parse(args) != nil || f.NArg() != 0 || !clean(osm) || !clean(overture) || !clean(output) {
		return fail("INVALID_ARGUMENTS")
	}
	if _, e := os.Lstat(output); e == nil {
		return fail("OUTPUT_EXISTS")
	} else if !errors.Is(e, fs.ErrNotExist) {
		return fail("INVALID_ARGUMENTS")
	}

	stage = "sources"
	log("none")
	var identity suggest.Identity
	var e1, e2 error
	identity.Source, e1 = sourceOf(filepath.Join(osm, "osm.json"))
	identity.Overture, e2 = sourceOf(filepath.Join(overture, "overture.json"))
	if e1 != nil || e2 != nil {
		return fail("SOURCE_UNREADABLE")
	}
	m, e := newMerger(osm, overture)
	if e != nil {
		return fail("SOURCE_UNREADABLE")
	}

	stage = "build"
	log("none")
	if e := os.Mkdir(output, 0700); errors.Is(e, fs.ErrExist) {
		return fail("OUTPUT_EXISTS")
	} else if e != nil {
		return fail("BUILD_FAILED")
	}
	manifest, e := suggest.Build(ctx, output, identity, m.rows, suggest.Options{})
	if e != nil {
		remove(output)
		if !errors.Is(e, suggest.ErrInvalid) {
			return fail("SOURCE_UNREADABLE")
		}
		return fail("BUILD_FAILED")
	}
	raw, e := os.ReadFile(filepath.Join(output, suggest.ManifestFile))
	if e != nil {
		remove(output)
		return fail("BUILD_FAILED")
	}
	sum := sha256.Sum256(raw)
	merged := map[string]int64{"borders_open": m.BordersOpen, "boundaries_dropped": m.BoundariesDropped, "overture_read": m.OvertureRead, "overture_already_in_osm": m.OvertureInOSM, "overture_repeated": m.OvertureRepeated}
	if json.NewEncoder(out).Encode(map[string]any{"status": "built", "run_id": runID, "manifest": manifest, "manifest_sha256": hex.EncodeToString(sum[:]), "merge": merged}) != nil {
		remove(output)
		return 1
	}
	stage = "complete"
	log("none")
	return 0
}

func main() {
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	os.Exit(run(ctx, os.Args[1:], os.Stdout, os.Stderr))
}
