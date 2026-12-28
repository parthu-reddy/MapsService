package ingestion

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const point = `{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"name":"private fixture"},"geometry":{"type":"Point","coordinates":[1,1]}}]}`

func fixture(t *testing.T, raw []byte, crs string) (*os.Root, []byte) {
	t.Helper()
	path := t.TempDir()
	h := digest.Hex(raw)
	uri := "data/originals/sha256/" + h[:2] + "/" + h + "/original"
	if err := os.MkdirAll(filepath.Dir(filepath.Join(path, uri)), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(path, uri), raw, 0444); err != nil {
		t.Fatal(err)
	}
	m := Manifest{1, "fixture", "original", h, int64(len(raw)), uri, crs, true, "acquired", "passed"}
	manifest, _ := json.Marshal(m)
	r, err := os.OpenRoot(path)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = r.Close() })
	return r, manifest
}
func zipped(t *testing.T, raw []byte) []byte {
	t.Helper()
	var b bytes.Buffer
	w := gzip.NewWriter(&b)
	_, _ = w.Write(raw)
	if err := w.Close(); err != nil {
		t.Fatal(err)
	}
	return b.Bytes()
}

// Stored gzip blocks let the acquired (compressed) budget be tested exactly,
// independently from the expanded budget. Every other constraint stays valid.
func sizedGzip(t *testing.T, target int) []byte {
	t.Helper()
	padding := target - len(point) - 128
	for attempt := 0; attempt < 5; attempt++ {
		var b bytes.Buffer
		w, err := gzip.NewWriterLevel(&b, gzip.NoCompression)
		if err != nil {
			t.Fatal(err)
		}
		_, _ = w.Write([]byte(point + strings.Repeat(" ", padding)))
		_ = w.Close()
		if b.Len() == target {
			return b.Bytes()
		}
		padding += target - b.Len()
	}
	t.Fatal("cannot construct exact compressed boundary")
	return nil
}
func TestAcquiredValidation(t *testing.T) {
	for _, c := range []struct {
		name, raw, crs, format, compression, code string
		status                                    int
	}{
		{"valid", point, "EPSG:4326", "geojson", "none", "", 0},
		{"html", "<html>source unavailable</html>", "EPSG:4326", "geojson", "none", "MALFORMED_JSON", 400},
		{"truncated", point[:len(point)-4], "EPSG:4326", "geojson", "none", "MALFORMED_JSON", 400},
		{"archive", "../outside", "EPSG:4326", "zip", "none", "FORMAT_DISABLED", 400},
		{"reference", `{"$ref":"http://127.0.0.1:9/private"}`, "EPSG:4326", "geojson", "none", "EXTERNAL_REFERENCE_DISABLED", 400},
		{"duplicate", `{"type":"FeatureCollection","type":"Point"}`, "EPSG:4326", "geojson", "none", "DUPLICATE_KEY", 400},
		{"unknownCRS", point, "EPSG:32643", "geojson", "none", "CRS_UNRESOLVED", 422},
		{"missingCRS", point, "", "geojson", "none", "CRS_UNRESOLVED", 422},
		{"mixed", strings.Replace(point, `"type":"Feature","properties"`, `"type":"Feature","crs":{"name":"EPSG:3857"},"properties"`, 1), "EPSG:4326", "geojson", "none", "CRS_UNRESOLVED", 422},
		{"lon", strings.Replace(point, "[1,1]", "[180.000001,1]", 1), "EPSG:4326", "geojson", "none", "INVALID_COORDINATE", 422},
		{"lat", strings.Replace(point, "[1,1]", "[1,90.000001]", 1), "EPSG:4326", "geojson", "none", "INVALID_COORDINATE", 422},
		{"overflow", strings.Replace(point, "[1,1]", "[1e999,1]", 1), "EPSG:4326", "geojson", "none", "INVALID_COORDINATE", 422},
		{"NaN", strings.Replace(point, "[1,1]", "[NaN,1]", 1), "EPSG:4326", "geojson", "none", "MALFORMED_JSON", 400},
		{"Infinity", strings.Replace(point, "[1,1]", "[Infinity,1]", 1), "EPSG:4326", "geojson", "none", "MALFORMED_JSON", 400},
		{"noSwap", strings.Replace(point, "[1,1]", "[13,120]", 1), "EPSG:4326", "geojson", "none", "INVALID_COORDINATE", 422},
		{"collection", `{"type":"FeatureCollection","features":[]}`, "EPSG:4326", "geojson", "none", "MALFORMED_GEOJSON", 400},
		{"depth", strings.Repeat("[", 66) + "0" + strings.Repeat("]", 66), "EPSG:4326", "geojson", "none", "TOO_COMPLEX", 422},
	} {
		t.Run(c.name, func(t *testing.T) {
			r, m := fixture(t, []byte(c.raw), c.crs)
			o := Observation{}
			_, err := Validate(context.Background(), r, m, c.format, c.compression, &o)
			if c.code == "" {
				if err != nil {
					t.Fatal(err)
				}
				return
			}
			var i *Issue
			if !errors.As(err, &i) || i.Code != c.code || i.Status != c.status {
				t.Fatalf("expected %s/%d got %v", c.code, c.status, err)
			}
		})
	}
}
func TestByteBoundariesAndHashBeforeParser(t *testing.T) {
	for _, compression := range []string{"none", "gzip"} {
		for _, delta := range []int{-1, 0, 1} {
			limit := AcquiredLimit
			if compression == "gzip" {
				limit = ExpandedLimit
			}
			raw := append([]byte(point), bytes.Repeat([]byte(" "), limit+delta-len(point))...)
			if compression == "gzip" {
				raw = zipped(t, raw)
			}
			r, m := fixture(t, raw, "EPSG:4326")
			o := Observation{}
			_, err := Validate(context.Background(), r, m, "geojson", compression, &o)
			if delta <= 0 && err != nil {
				t.Fatalf("%s/%d: %v", compression, delta, err)
			}
			if delta > 0 {
				var i *Issue
				if !errors.As(err, &i) || i.Status != 413 {
					t.Fatalf("limit bypass %s: %v", compression, err)
				}
			}
		}
	}
	for _, delta := range []int{-1, 0, 1} {
		r, m := fixture(t, sizedGzip(t, AcquiredLimit+delta), "EPSG:4326")
		o := Observation{}
		_, err := Validate(context.Background(), r, m, "geojson", "gzip", &o)
		if (err == nil) != (delta <= 0) {
			t.Fatalf("compressed acquisition boundary %d: %v", delta, err)
		}
	}
	r, m := fixture(t, []byte("<html>bad</html>"), "EPSG:4326")
	var a Manifest
	_ = json.Unmarshal(m, &a)
	// Mutate the object after acquisition, retaining the manifest and CAS path.
	if err := os.Chmod(filepath.Join(r.Name(), a.OriginalURI), 0600); err != nil {
		t.Fatal(err)
	}
	f, err := r.OpenFile(a.OriginalURI, os.O_WRONLY|os.O_TRUNC, 0600)
	if err != nil {
		t.Fatal(err)
	}
	_, _ = f.Write([]byte(point))
	_ = f.Close()
	o := Observation{}
	_, err = Validate(context.Background(), r, m, "geojson", "none", &o)
	var i *Issue
	if !errors.As(err, &i) || i.Code != "HASH_MISMATCH" || len(o.Stages) != 0 {
		t.Fatalf("parser invoked on mismatched hash: %v %v", err, o)
	}
}

func TestManifestDepthAndRecordShape(t *testing.T) {
	_, m := fixture(t, []byte(point), "EPSG:4326")
	for _, delta := range []int{-1, 0, 1} {
		raw := append(append([]byte{}, m...), bytes.Repeat([]byte(" "), ManifestLimit+delta-len(m))...)
		_, err := LoadManifest(raw)
		if (err == nil) != (delta <= 0) {
			t.Fatalf("manifest boundary %d: %v", delta, err)
		}
	}
	for _, depth := range []int{63, 64, 65} {
		raw := []byte(strings.Repeat("[", depth) + "0" + strings.Repeat("]", depth))
		err := strict(raw)
		if (err == nil) != (depth <= 64) {
			t.Fatalf("nesting boundary %d: %v", depth, err)
		}
	}
}
func TestRootEscapeAndGzipIntegrity(t *testing.T) {
	r, m := fixture(t, []byte(point), "EPSG:4326")
	var a Manifest
	_ = json.Unmarshal(m, &a)
	outside := filepath.Join(t.TempDir(), "source")
	_ = os.WriteFile(outside, []byte(point), 0600)
	_ = r.Remove(a.OriginalURI)
	if err := os.Symlink(outside, filepath.Join(r.Name(), a.OriginalURI)); err != nil {
		t.Fatal(err)
	}
	o := Observation{}
	if _, err := Validate(context.Background(), r, m, "geojson", "none", &o); err == nil {
		t.Fatal("symlink escape accepted")
	}
	z := zipped(t, []byte(point))
	z[len(z)-5] ^= 1
	r, m = fixture(t, z, "EPSG:4326")
	if _, err := Validate(context.Background(), r, m, "geojson", "gzip", &o); err == nil {
		t.Fatal("gzip corruption accepted")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	r, m = fixture(t, []byte(point), "EPSG:4326")
	if _, err := Validate(ctx, r, m, "geojson", "none", &o); err == nil {
		t.Fatal("cancel ignored")
	}
}

func TestFeatureAndVertexBoundaries(t *testing.T) {
	for _, n := range []int{999, 1000, 1001} {
		feature := `{"type":"Feature","properties":{},"geometry":{"type":"Point","coordinates":[1,1]}}`
		raw := []byte(`{"type":"FeatureCollection","features":[` + strings.TrimSuffix(strings.Repeat(feature+",", n), ",") + `]}`)
		r, m := fixture(t, raw, "EPSG:4326")
		o := Observation{}
		_, err := Validate(context.Background(), r, m, "geojson", "none", &o)
		if (err == nil) != (n <= 1000) {
			t.Fatalf("feature boundary %d: %v", n, err)
		}
	}
	for _, n := range []int{9999, 10000, 10001} {
		raw := []byte(`{"type":"FeatureCollection","features":[{"type":"Feature","properties":{},"geometry":{"type":"MultiPoint","coordinates":[` + strings.TrimSuffix(strings.Repeat("[1,1],", n), ",") + `]}}]}`)
		r, m := fixture(t, raw, "EPSG:4326")
		o := Observation{}
		_, err := Validate(context.Background(), r, m, "geojson", "none", &o)
		if (err == nil) != (n <= 10000) {
			t.Fatalf("vertex boundary %d: %v", n, err)
		}
	}
}
