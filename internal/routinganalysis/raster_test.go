package routinganalysis

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"math"
	"os"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/terrain"
)

// Distinct adapter fixture: the existing profile tests use synthetic in-memory
// grids. This verifies OG16's real binary loader without claiming source rights.
func TestRasterProfileUsesNorthFirstCellsAndFencesAdmission(t *testing.T) {
	directory := t.TempDir()
	root, err := os.OpenRoot(directory)
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	data := make([]byte, 16)
	for i, v := range []float32{0, 20, 30, float32(math.NaN())} {
		binary.LittleEndian.PutUint32(data[i*4:], math.Float32bits(v))
	}
	if err := root.WriteFile("raster.f32", data, 0600); err != nil {
		t.Fatal(err)
	}
	digest := func(raw []byte) string { s := sha256.Sum256(raw); return hex.EncodeToString(s[:]) }
	m := terrain.RasterManifest{Version: "wgs84-north-first-f32le-v1", SourceSHA: strings.Repeat("a", 64), DataSHA: digest(data), Rows: 2, Columns: 2, West: 77, North: 13, Step: .001, Metadata: terrain.Metadata{Source: "Owned loader adapter fixture; no actual admission", Date: "owned", VerticalDatum: "Owned reference", Attribution: "Owned binary grid", Model: "surface", ResolutionMetres: 30, MaxZoom: 14, Synthetic: false}}
	raw, _ := json.Marshal(m)
	r, err := terrain.OpenRaster(context.Background(), root, raw, digest(raw))
	if err != nil {
		t.Fatal(err)
	}
	defer r.Close()
	if _, err := NewRasterGrid(r, nil); !errors.Is(err, ErrDEM) {
		t.Fatal("unguarded raster", err)
	}
	allowed := false
	calls := 0
	withdrawAt := 0
	g, err := NewRasterGrid(r, func(context.Context) error {
		calls++
		if !allowed || withdrawAt == calls {
			return ErrDEM
		}
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	q := ElevationRequest{Geometry: []Position{{77, 13}, {77.001, 13}}, Spacing: 30, Unit: "m", Interpolation: "none", Graph: "owned-graph"}
	if out, err := g.Profile(context.Background(), q); !errors.Is(err, ErrDEM) || len(out.Samples) != 0 {
		t.Fatal("unadmitted raster escaped", out, err)
	}
	allowed = true
	calls = 0
	p, err := g.Profile(context.Background(), q)
	if err != nil {
		t.Fatal(err)
	}
	if len(p.Samples) != 5 || p.Samples[0].Elevation == nil || *p.Samples[0].Elevation != 0 || *p.Samples[4].Elevation != 20 || p.DEM.Synthetic || p.DEM.Release != r.Metadata().Release || calls != 2 {
		t.Fatal("native raster profile", p, calls)
	}
	q.Unit = "ft"
	feet, err := g.Profile(context.Background(), q)
	if err != nil || math.Abs(*feet.Samples[4].Elevation-20/.3048) > 1e-10 || feet.ID == p.ID {
		t.Fatal(feet, err)
	}
	q.Geometry = []Position{{77, 12.999}, {77.001, 12.999}}
	q.Unit = "m"
	void, err := g.Profile(context.Background(), q)
	if err != nil || *void.Samples[0].Elevation != 30 || void.Samples[4].Elevation != nil || void.Samples[4].Status != "no_data" || void.Ascent != nil {
		t.Fatal(void, err)
	}
	q.Geometry = []Position{{76.999, 13}, {77, 13}}
	outside, err := g.Profile(context.Background(), q)
	if err != nil || outside.Samples[0].Status != "outside_dem" || outside.Samples[0].Elevation != nil {
		t.Fatal(outside, err)
	}
	calls = 0
	withdrawAt = 2
	if out, err := g.Profile(context.Background(), q); !errors.Is(err, ErrDEM) || len(out.Samples) != 0 {
		t.Fatal("withdrawal escaped final guard", out, err)
	}
	withdrawAt = 0
	q.DEMRelease = "wrong"
	if _, err := g.Profile(context.Background(), q); !errors.Is(err, ErrInput) {
		t.Fatal("changed pin", err)
	}
}

// Explicit actual-source functional procedure; normal suites skip this bounded
// source selection. References come from the original TIFF, never this f32 file.
func TestActualRasterProfileOriginalTIFFReferences(t *testing.T) {
	directory := os.Getenv("MAPS_ACTUAL_DEM_DIRECTORY")
	if directory == "" {
		t.Skip("explicit approved actual source selection only")
	}
	var refs struct {
		Source string `json:"source_sha256"`
		Cells  []struct {
			Position Position `json:"position"`
			Height   float64  `json:"elevation_m"`
		} `json:"nearest_cells"`
	}
	raw, err := os.ReadFile(os.Getenv("MAPS_ACTUAL_DEM_REFERENCE"))
	if err != nil || len(raw) > 8<<20 || json.Unmarshal(raw, &refs) != nil || len(refs.Cells) < 4 {
		t.Fatal("original TIFF references")
	}
	root, err := os.OpenRoot(directory)
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	manifest, err := root.ReadFile("manifest.json")
	if err != nil {
		t.Fatal(err)
	}
	sum := sha256.Sum256(manifest)
	r, err := terrain.OpenRaster(context.Background(), root, manifest, hex.EncodeToString(sum[:]))
	if err != nil {
		t.Fatal(err)
	}
	defer r.Close()
	var m terrain.RasterManifest
	if json.Unmarshal(manifest, &m) != nil || m.SourceSHA != refs.Source || m.Metadata.Synthetic {
		t.Fatal("actual identity")
	}
	decision := os.Getenv("MAPS_ACTUAL_DEM_DECISION")
	want := os.Getenv("MAPS_ACTUAL_DEM_DECISION_SHA")
	guard := func(context.Context) error {
		body, e := os.ReadFile(decision)
		if e != nil || len(body) > 8192 {
			return ErrDEM
		}
		h := sha256.Sum256(body)
		if hex.EncodeToString(h[:]) != want {
			return ErrDEM
		}
		var d struct {
			Decision   string `json:"decision"`
			Source     string `json:"source_sha256"`
			Production bool   `json:"production_admitted"`
		}
		if json.Unmarshal(body, &d) != nil || d.Decision != "approved_bounded_local_use" || d.Source != refs.Source || d.Production {
			return ErrDEM
		}
		return nil
	}
	g, err := NewRasterGrid(r, guard)
	if err != nil {
		t.Fatal(err)
	}
	profiles := []ElevationProfile{}
	for _, unit := range []string{"m", "ft"} {
		for _, reverse := range []bool{false, true} {
			a, b := refs.Cells[0], refs.Cells[2]
			if reverse {
				a, b = b, a
			}
			q := ElevationRequest{Geometry: []Position{a.Position, b.Position}, Spacing: 60, Unit: unit, Interpolation: "none", Graph: os.Getenv("MAPS_ACTUAL_GRAPH_RELEASE"), DEMRelease: g.Metadata().Release}
			p, e := g.Profile(context.Background(), q)
			if e != nil {
				t.Fatal(e)
			}
			if p.Samples[0].Position != a.Position || p.Samples[len(p.Samples)-1].Position != b.Position || p.Samples[0].Chainage != 0 || p.Samples[len(p.Samples)-1].Chainage != p.Length {
				t.Fatal("chainage endpoints", p)
			}
			factor := 1.0
			if unit == "ft" {
				factor = 1 / .3048
			}
			if math.Abs(*p.Samples[0].Elevation-a.Height*factor) > 1e-8 || math.Abs(*p.Samples[len(p.Samples)-1].Elevation-b.Height*factor) > 1e-8 {
				t.Fatal("independent TIFF endpoint heights", p)
			}
			for i, s := range p.Samples {
				if i > 0 && s.Chainage <= p.Samples[i-1].Chainage {
					t.Fatal("chainage order")
				}
				if s.Status != "sampled_nearest" || s.Elevation == nil {
					t.Fatal("missing actual surface sample")
				}
			}
			if p.DEM.Synthetic || p.DEM.Source != m.Metadata.Source || p.DEM.Resolution != 30 || p.DEM.Datum != m.Metadata.VerticalDatum {
				t.Fatal("metadata", p)
			}
			profiles = append(profiles, p)
		}
	}
	// Exact independent original-grid positions verify cell orientation separately
	// from along-path spacing. These records are not surveyed-height evidence.
	for _, v := range refs.Cells {
		h, known, inside, e := r.SampleNearest(context.Background(), v.Position[0], v.Position[1])
		if e != nil || !known || !inside || h != v.Height {
			t.Fatal("original cell reference", v, h, e)
		}
	}
	if out := os.Getenv("MAPS_ACTUAL_DEM_OUTPUT"); out != "" {
		raw, _ := json.MarshalIndent(map[string]any{"status": "passed", "profiles": profiles, "reference_cells": refs.Cells, "source_sha256": refs.Source, "source_use": "user-approved bounded local only", "scope": "Actual raster original-TIFF reference values, traversal/endpoints/m-ft/immutable release metadata. No independent surveyed accuracy or road-deck inference."}, "", "  ")
		if err := os.WriteFile(out, raw, 0600); err != nil {
			t.Fatal(err)
		}
	}
}
