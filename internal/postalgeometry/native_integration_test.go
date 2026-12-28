//go:build integration

package postalgeometry

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"testing"
	"time"
)

// Actual source role: independently retained per-PIN hashes, exact original
// file/metadata, and runtime offset reads. No source or release is mutated.
func TestSelectedOriginalPostalRanges(t *testing.T) {
	if os.Getenv("MAPS_POSTAL_RANGE_FIXTURE") != "owned-readonly" {
		t.Skip("explicit owned read-only original-source fixture required")
	}
	configFile := os.Getenv("MAPS_POSTAL_RANGE_CONFIG")
	info, e := canonical(configFile)
	if e != nil || info.Size() > 65536 {
		t.Fatal("unsafe fixture configuration")
	}
	raw, e := os.ReadFile(configFile)
	if e != nil || digest.Hex(raw) != os.Getenv("MAPS_POSTAL_RANGE_CONFIG_SHA") {
		t.Fatal("fixture configuration changed")
	}
	var c Config
	if json.Unmarshal(raw, &c) != nil {
		t.Fatal("invalid fixture configuration")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	s, e := Open(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	defer s.Close()
	if s.Manifest.SourceSHA != "fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947" || len(s.Manifest.Rows) != 19312 || s.Manifest.Vertices != 3340177 {
		t.Fatal("unexpected original source")
	}
	priorFile := os.Getenv("MAPS_POSTAL_RANGE_ORACLE")
	info, e = canonical(priorFile)
	if e != nil || info.Size() > 16<<20 {
		t.Fatal("unsafe prior source oracle")
	}
	raw, e = os.ReadFile(priorFile)
	if e != nil || digest.Hex(raw) != os.Getenv("MAPS_POSTAL_RANGE_ORACLE_SHA") {
		t.Fatal("source oracle changed")
	}
	var rows []struct {
		Code     string `json:"pin"`
		Geometry string `json:"geometry_sha256"`
	}
	if json.Unmarshal(raw, &rows) != nil || len(rows) != 19312 {
		t.Fatal("prior source inventory invalid")
	}
	expected := map[string]string{}
	for _, r := range rows {
		expected[r.Code] = r.Geometry
	}
	for _, code := range []string{"110001", "560001", "400001", "737101", "175131", "744101", "682553", "194101", "585102"} {
		geometry, e := s.Read(ctx, code)
		if e != nil {
			t.Fatal(code, e)
		}
		var canonicalGeometry any
		if json.Unmarshal(geometry, &canonicalGeometry) != nil {
			t.Fatal(code, "invalid geometry")
		}
		encoded, _ := json.Marshal(canonicalGeometry)
		if digest.Hex(encoded) != expected[code] {
			t.Fatal(code, "original geometry changed")
		}
		t.Log(code, "original unsimplified geometry hash and runtime range passed")
	}
	if e = s.Check(ctx); e != nil {
		t.Fatal(e)
	}
}
