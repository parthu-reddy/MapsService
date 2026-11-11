package terrain

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"math"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func rasterFixture(t *testing.T, values []float32) (*os.Root, []byte, string) {
	t.Helper()
	data := make([]byte, len(values)*4)
	for i, value := range values {
		binary.LittleEndian.PutUint32(data[i*4:], math.Float32bits(value))
	}
	m := RasterManifest{Version: "wgs84-north-first-f32le-v1", SourceSHA: strings.Repeat("a", 64), DataSHA: sha(data), Rows: 2, Columns: 2, West: 77, North: 13, Step: .25, Metadata: fixture(0).meta}
	m.Metadata.Release = ""
	raw, _ := json.Marshal(m)
	directory := t.TempDir()
	if e := os.WriteFile(filepath.Join(directory, "raster.f32"), data, 0600); e != nil {
		t.Fatal(e)
	}
	root, e := os.OpenRoot(directory)
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { root.Close() })
	return root, raw, sha(raw)
}

func sha(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

func TestRasterIndependentPointGridAndBilinearEdges(t *testing.T) {
	root, raw, hash := rasterFixture(t, []float32{100, 200, 300, 500})
	r, e := OpenRaster(context.Background(), root, raw, hash)
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	for _, at := range [][3]float64{{77, 13, 100}, {77.25, 13, 200}, {77, 12.75, 300}, {77.25, 12.75, 500}, {77.125, 12.875, 275}, {77.0625, 12.8125, 293.75}} {
		h, known, e := r.Sample(context.Background(), at[0], at[1])
		if e != nil || !known || math.Abs(h-at[2]) > 1e-9 {
			t.Fatal("independent north-first/LE/bilinear oracle", at, h, known, e)
		}
	}
	if r.Metadata().Release != "sha256:"+hash || r.Metadata().VerticalDatum != "owned test reference" {
		t.Fatal("manifest release or datum lost")
	}
	if _, known, e := r.Sample(context.Background(), 77.3, 13); known || e != nil {
		t.Fatal("outside extrapolated")
	}
	for _, at := range [][3]float64{{77, 13, 100}, {77.25, 13, 200}, {77, 12.75, 300}, {77.25, 12.75, 500}, {77.1, 12.9, 100}, {77.15, 12.85, 500}} {
		h, known, inside, err := r.SampleNearest(context.Background(), at[0], at[1])
		if err != nil || !inside || !known || h != at[2] {
			t.Fatal("nearest cell must not use display interpolation", at, h, known, inside, err)
		}
	}
	if _, known, inside, err := r.SampleNearest(context.Background(), 77.3, 13); err != nil || known || inside {
		t.Fatal("outside nearest sample", known, inside, err)
	}
}

func TestRasterVoidsDoNotFillOrPoisonZeroWeightNeighbours(t *testing.T) {
	for _, bad := range []float32{float32(math.NaN()), float32(math.Inf(1)), -32768} {
		root, raw, hash := rasterFixture(t, []float32{0, bad, 300, 500})
		r, e := OpenRaster(context.Background(), root, raw, hash)
		if e != nil {
			t.Fatal(e)
		}
		h, known, e := r.Sample(context.Background(), 77, 13)
		if e != nil || !known || h != 0 {
			t.Fatal("valid zero replaced or neighbour leaked")
		}
		if _, known, e = r.Sample(context.Background(), 77.125, 12.875); e != nil || known {
			t.Fatal("void interpolated")
		}
		r.Close()
	}
}

func TestRasterStrictHashManifestMutationCancellationAndReplacement(t *testing.T) {
	for _, variant := range []string{"hash", "data_hash", "duplicate", "unknown", "null", "utf8", "over_budget", "symlink", "cancel"} {
		t.Run(variant, func(t *testing.T) {
			root, raw, hash := rasterFixture(t, []float32{1, 2, 3, 4})
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			switch variant {
			case "hash":
				hash = strings.Repeat("b", 64)
			case "data_hash":
				root.WriteFile("raster.f32", make([]byte, 16), 0600)
			case "duplicate":
				raw = append([]byte(`{"rows":2,`), raw[1:]...)
			case "unknown":
				raw = append([]byte(`{"extra":1,`), raw[1:]...)
			case "null":
				raw = []byte(strings.Replace(string(raw), `"metadata":{`, `"metadata":null,"ignored":{`, 1))
			case "utf8":
				raw = []byte(strings.Replace(string(raw), "independently", string([]byte{255}), 1))
			case "over_budget":
				raw = []byte(strings.Replace(string(raw), `"rows":2`, `"rows":4097`, 1))
			case "symlink":
				root.Rename("raster.f32", "other")
				root.Symlink("other", "raster.f32")
			case "cancel":
				cancel()
			}
			if variant != "hash" {
				hash = sha(raw)
			}
			if r, e := OpenRaster(ctx, root, raw, hash); e == nil {
				r.Close()
				t.Fatal("unsafe input accepted")
			}
		})
	}
	root, raw, hash := rasterFixture(t, []float32{1, 2, 3, 4})
	r, e := OpenRaster(context.Background(), root, raw, hash)
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	// Pinning a small verified grid must freeze sampled bytes, even if an
	// operator mutates the file. Readiness still withdraws that changed source.
	if err := root.WriteFile("raster.f32", make([]byte, 16), 0600); err != nil {
		t.Fatal(err)
	}
	if height, known, err := r.Sample(context.Background(), 77, 13); err != nil || !known || height != 1 {
		t.Fatal("Pinned small raster reread unverified changed file bytes", height, err)
	}
	if r.Metadata().Release != "" {
		t.Fatal("Cached raster ignored source withdrawal")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, _, e = r.Sample(ctx, 77, 13); e != ErrCancelled {
		t.Fatal("cancellation ignored")
	}
	root.Rename("raster.f32", "previous")
	root.WriteFile("raster.f32", make([]byte, 16), 0600)
	if r.Metadata().Release != "" {
		t.Fatal("replaced source retained readiness")
	}
}

func TestRasterAdvertisesCompleteTilesWithoutClippingShadingHalo(t *testing.T) {
	root, raw, hash := rasterFixture(t, []float32{100, 200, 300, 500})
	r, err := OpenRaster(context.Background(), root, raw, hash)
	if err != nil {
		t.Fatal(err)
	}
	defer r.Close()
	display, samples, err := r.CoveredTileBounds(12)
	if err != nil {
		t.Fatal(err)
	}
	if display[0] <= samples[0] || display[1] <= samples[1] || display[2] >= samples[2] || display[3] >= samples[3] {
		t.Fatal("unsafe complete-tile footprint", display, samples)
	}
	// Independent concrete XYZ tile at the top of this source footprint. Its
	// display edge is below13N, while its one-pixel halo remains inside the data.
	const z, x, y = 12, 2925, 1899
	if lon, lat, _ := PixelPosition(z, x, y, -1, -1); lon < samples[0] || lat > samples[3] {
		t.Fatal("halo outside raw footprint", lon, lat)
	}
	if _, _, err := r.CoveredTileBounds(0); !errors.Is(err, ErrUnavailable) {
		t.Fatal("unrenderable coarse coverage", err)
	}
	bounds := samples
	h, err := NewHTTP(r, HTTPConfig{PublicURL: "http://127.0.0.1/api/v1/terrain/", Bounds: display, SampleBounds: &bounds, MinZoom: 12, Check: func(context.Context) error { return nil }})
	if err != nil {
		t.Fatal(err)
	}
	w := httpRead(h, "GET", "/api/v1/terrain/"+hash+"/hillshade/12/2925/1899.png", "")
	if w.Code != 200 {
		t.Fatal("halo incorrectly clipped", w.Code, w.Body.String())
	}
	// Source footprint is captured immutably, never expanded by caller mutation.
	bounds = [4]float64{-180, -85, 180, 85}
	if h.cfg.SampleBounds[0] != samples[0] {
		t.Fatal("mutable source footprint")
	}
}

// This checks retained buffer capacity, separately from the exact pixel oracles.
func TestRasterRetainedCacheHasInclusiveFourMiBBound(t *testing.T) {
	for _, rows := range []int{1023, 1024, 1025} {
		root, raw, _ := rasterFixture(t, []float32{1, 2, 3, 4})
		var m RasterManifest
		if json.Unmarshal(raw, &m) != nil {
			t.Fatal("manifest")
		}
		m.Rows = rows
		m.Columns = 1024
		m.Step = .0001
		data := make([]byte, rows*1024*4)
		m.DataSHA = sha(data)
		raw, _ = json.Marshal(m)
		if err := root.WriteFile("raster.f32", data, 0600); err != nil {
			t.Fatal(err)
		}
		r, err := OpenRaster(context.Background(), root, raw, sha(raw))
		if err != nil {
			t.Fatal(err)
		}
		if cap(r.data) > 4<<20 || rows <= 1024 && len(r.data) != len(data) || rows > 1024 && len(r.data) != 0 {
			r.Close()
			t.Fatal("Raster cache exceeded bounded retained memory", rows, len(r.data), cap(r.data))
		}
		r.Close()
	}
}
