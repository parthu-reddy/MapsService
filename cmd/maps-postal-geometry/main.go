// Read-only geometry inventory or explicitly reviewed inactive range index.
package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/postalgeometry"
	"os"
	"path/filepath"
	"runtime"
	"syscall"
	"time"
)

func main() { os.Exit(run(os.Args[1:], os.Stdout)) }

func run(args []string, out io.Writer) int {
	flags := flag.NewFlagSet("maps-postal-geometry", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	source := flags.String("source", "", "exact selected source")
	sha := flags.String("source-sha256", "", "exact selected source SHA")
	prior := flags.String("prior-index", "", "existing exact per-PIN geometry hash inventory")
	priorSHA := flags.String("prior-index-sha256", "", "exact previous inventory SHA")
	output := flags.String("output", "", "fresh inactive range metadata; requires exact review")
	review := flags.String("review", "", "exact local source/resource review")
	if flags.Parse(args) != nil || flags.NArg() != 0 {
		return 2
	}
	at := time.Now()
	run := at.UTC().Format("20060102T150405.000000000Z")
	stage := "source_inventory"
	result := map[string]any{"operation": "postal_geometry_inventory", "run_id": run, "production_ready": false, "activated": false}
	fail := func() int {
		json.NewEncoder(out).Encode(map[string]any{"status": "failed", "operation": "postal_geometry_inventory", "run_id": run, "stage": stage, "error_kind": "source_or_resource_refused", "elapsed_seconds": time.Since(at).Seconds()})
		return 1
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	m, e := postalgeometry.Inspect(ctx, *source, *sha)
	if e != nil {
		return fail()
	}
	stage = "prior_source_inventory"
	if *prior != "" {
		raw, e := os.ReadFile(*prior)
		h := sha256.Sum256(raw)
		if e != nil || len(raw) > 16<<20 || hex.EncodeToString(h[:]) != *priorSHA {
			return fail()
		}
		var rows []struct {
			PIN string `json:"pin"`
			SHA string `json:"geometry_sha256"`
		}
		if json.Unmarshal(raw, &rows) != nil || len(rows) != len(m.Rows) {
			return fail()
		}
		expected := map[string]string{}
		for _, r := range rows {
			if expected[r.PIN] != "" {
				return fail()
			}
			expected[r.PIN] = r.SHA
		}
		for _, r := range m.Rows {
			if expected[r.Code] != r.GeometrySHA {
				return fail()
			}
		}
		result["prior_pin_hashes_matched"] = len(rows)
	}
	raw, e := json.Marshal(m)
	if e != nil || len(raw) > postalgeometry.IndexLimit {
		return fail()
	}
	h := sha256.Sum256(raw)
	result["index_sha256"] = hex.EncodeToString(h[:])
	result["index_bytes"] = len(raw)
	result["features"] = len(m.Rows)
	result["coordinate_positions"] = m.Vertices
	result["source_sha256"] = m.SourceSHA
	result["source_bytes"] = m.SourceBytes
	if *output != "" || *review != "" {
		stage = "exact_review"
		decision, e := os.ReadFile(*review)
		var approval struct {
			Approved    bool   `json:"approved"`
			Source      string `json:"source_sha256"`
			Index       string `json:"index_sha256"`
			Bytes       int    `json:"maximum_index_bytes"`
			Scope       string `json:"scope"`
			Production  bool   `json:"production_admitted"`
			MinimumFree int64  `json:"minimum_free_bytes"`
		}
		if e != nil || len(decision) > 65536 || ingestion.ValidateSourceJSON(decision) != nil || decodeApproval(decision, &approval) != nil || !approval.Approved || approval.Source != m.SourceSHA || approval.Index != hex.EncodeToString(h[:]) || approval.Bytes != postalgeometry.IndexLimit || approval.MinimumFree != 8<<30 || approval.Scope != "local_original_postal_ranges_only" || approval.Production {
			return fail()
		}
		parent := filepath.Dir(*output)
		resolved, e := filepath.EvalSymlinks(parent)
		if e != nil || !filepath.IsAbs(*output) || filepath.Clean(*output) != *output || resolved != parent || parent == filepath.Dir(*source) {
			return fail()
		}
		var space syscall.Statfs_t
		if syscall.Statfs(parent, &space) != nil || uint64(space.Bavail)*uint64(space.Bsize) < uint64((8<<30)+postalgeometry.IndexLimit) {
			return fail()
		}
		stage = "fresh_inactive_index"
		if ctx.Err() != nil {
			return fail()
		}
		file, e := os.OpenFile(*output, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		if e != nil {
			return fail()
		}
		_, e = file.Write(raw)
		if e == nil {
			e = file.Sync()
		}
		ce := file.Close()
		if e != nil || ce != nil {
			return fail()
		}
		result["index_written"] = true
	}
	var mem runtime.MemStats
	runtime.ReadMemStats(&mem)
	result["heap_bytes"], result["elapsed_seconds"], result["status"] = mem.Alloc, time.Since(at).Seconds(), "passed"
	if json.NewEncoder(out).Encode(result) != nil {
		return 1
	}
	return 0
}

func decodeApproval(raw []byte, out any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	return d.Decode(out)
}
