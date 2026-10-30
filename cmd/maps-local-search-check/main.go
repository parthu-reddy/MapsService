// Inspect selected local development inputs without importing or activating.
package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"mapsservice.local/maps/internal/placeindex"
	"mapsservice.local/maps/internal/postaldirectory"
	"os"
	"runtime"
	"time"
)

func main() {
	source := flag.String("directory-file", "", "selected acquired CSV")
	sha := flag.String("directory-sha256", "", "exact selected source SHA")
	places := flag.String("places", "", "existing compact point candidate")
	manifest := flag.String("places-manifest-sha256", "", "exact manifest SHA")
	corpus := flag.String("corpus", "", "original-source inventory city examples")
	flag.Parse()
	at := time.Now()
	runID := at.UTC().Format("20060102T150405.000000000Z")
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	report := map[string]any{"operation": "local_search_input_check", "run_id": runID, "production_ready": false, "activated": false}
	fail := func(stage string) {
		json.NewEncoder(os.Stdout).Encode(map[string]any{"status": "failed", "operation": "local_search_input_check", "run_id": runID, "stage": stage, "error_kind": "input_or_source_unavailable", "elapsed_seconds": time.Since(at).Seconds()})
		os.Exit(1)
	}
	if *source != "" {
		d, e := postaldirectory.Open(ctx, postaldirectory.Config{Path: *source, SHA: *sha})
		if e != nil {
			fail("selected_directory")
		}
		report["directory_rows"], report["directory_codes"], report["invalid_office_coordinates"] = d.Rows, d.Codes(), d.InvalidCoordinates
	}
	if *places != "" {
		i, e := placeindex.Open(ctx, placeindex.Config{Directory: *places, ManifestSHA: *manifest})
		if e != nil {
			fail("selected_places")
		}
		for _, q := range flag.Args() {
			p, e := i.Query(ctx, q, 10)
			if e != nil || len(p.Features) == 0 {
				fail("source_query")
			}
			report[fmt.Sprintf("query_%d_matches", len(q))] = len(p.Features)
		}
		if *corpus != "" {
			raw, e := os.ReadFile(*corpus)
			var expected struct {
				Source string             `json:"source_sha256"`
				Cases  []placeindex.Entry `json:"original_city_examples"`
			}
			if e != nil || len(raw) > 65536 || json.Unmarshal(raw, &expected) != nil || expected.Source != i.SourceSHA || len(expected.Cases) < 1 || len(expected.Cases) > 100 {
				fail("source_corpus")
			}
			for _, c := range expected.Cases {
				p, e := i.Query(ctx, c.Name, 50)
				if e != nil {
					fail("source_query")
				}
				found := false
				for _, f := range p.Features {
					var g struct {
						Coordinates []float64 `json:"coordinates"`
					}
					if f.ID == "osm:node:"+c.ID && f.Name != nil && *f.Name == c.Name && json.Unmarshal(f.Geometry, &g) == nil && len(g.Coordinates) == 2 && g.Coordinates[0] == c.Lon && g.Coordinates[1] == c.Lat {
						found = true
					}
				}
				if !found {
					fail("source_identity_or_point")
				}
			}
			report["original_source_cases"] = len(expected.Cases)
		}
	}
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	report["heap_bytes"], report["elapsed_seconds"], report["status"] = m.Alloc, time.Since(at).Seconds(), "passed"
	json.NewEncoder(os.Stdout).Encode(report)
}
