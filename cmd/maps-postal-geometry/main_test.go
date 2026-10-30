package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func hash(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }
func TestReadOnlyInventoryExactReviewNoClobberAndSafeFailures(t *testing.T) {
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	inputs := filepath.Join(dir, "input")
	outputs := filepath.Join(dir, "output")
	os.Mkdir(inputs, 0700)
	os.Mkdir(outputs, 0700)
	raw := []byte(`{"type":"FeatureCollection","crs":{"type":"name","properties":{"name":"urn:ogc:def:crs:OGC:1.3:CRS84"}},"features":[{"type":"Feature","properties":{"Pincode":"012345"},"geometry":{"type":"Polygon","coordinates":[[[77,12],[78,12],[78,13],[77,12]]]}}]}`)
	source := filepath.Join(inputs, "source.geojson")
	os.WriteFile(source, raw, 0600)
	args := []string{"--source", source, "--source-sha256", hash(raw)}
	var out bytes.Buffer
	if code := run(args, &out); code != 0 {
		t.Fatal(code, out.String())
	}
	var inventory map[string]any
	json.Unmarshal(out.Bytes(), &inventory)
	if inventory["features"] != float64(1) || inventory["activated"] != false || inventory["run_id"] == "" {
		t.Fatal(inventory)
	}
	files, _ := os.ReadDir(outputs)
	if len(files) != 0 {
		t.Fatal("inventory wrote output")
	}
	review := filepath.Join(inputs, "review.json")
	approval := map[string]any{"approved": true, "source_sha256": hash(raw), "index_sha256": inventory["index_sha256"], "maximum_index_bytes": 16 << 20, "minimum_free_bytes": 8 << 30, "scope": "local_original_postal_ranges_only", "production_admitted": false}
	encoded, _ := json.Marshal(approval)
	os.WriteFile(review, encoded, 0600)
	target := filepath.Join(outputs, "index.json")
	write := append(append([]string{}, args...), "--output", target, "--review", review)
	out.Reset()
	if code := run(write, &out); code != 0 {
		t.Fatal(code, out.String())
	}
	before, _ := os.ReadFile(target)
	if hash(before) != inventory["index_sha256"] {
		t.Fatal("reviewed range output drift")
	}
	out.Reset()
	if code := run(write, &out); code == 0 {
		t.Fatal("occupied output overwritten")
	}
	after, _ := os.ReadFile(target)
	if !bytes.Equal(before, after) {
		t.Fatal("occupied output changed")
	}
	for _, change := range []map[string]any{{"approved": false}, {"maximum_index_bytes": 17 << 20}, {"minimum_free_bytes": 0}, {"production_admitted": true}, {"index_sha256": strings.Repeat("0", 64)}, {"unexpected": "field"}} {
		copy := map[string]any{}
		for k, v := range approval {
			copy[k] = v
		}
		for k, v := range change {
			copy[k] = v
		}
		encoded, _ = json.Marshal(copy)
		os.WriteFile(review, encoded, 0600)
		out.Reset()
		if code := run(append(append([]string{}, args...), "--output", filepath.Join(outputs, "fresh.json"), "--review", review), &out); code == 0 {
			t.Fatal("unsafe review accepted", change)
		}
		var failure map[string]any
		json.Unmarshal(out.Bytes(), &failure)
		if failure["run_id"] == "" || failure["stage"] != "exact_review" || strings.Contains(out.String(), source) {
			t.Fatal("unsafe failure diagnostic", out.String())
		}
	}
	if _, e = os.Stat(filepath.Join(outputs, "fresh.json")); !os.IsNotExist(e) {
		t.Fatal("failed review created output")
	}
}
