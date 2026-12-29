package ingestion

import (
	"context"
	"encoding/json"
	"fmt"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func osmFixture(t testing.TB, raw string) (*os.Root, []byte, []byte) {
	t.Helper()
	dir := t.TempDir()
	sha := digest.Hex([]byte(raw))
	uri := "data/originals/sha256/" + sha[:2] + "/" + sha + "/original"
	if err := os.MkdirAll(filepath.Dir(filepath.Join(dir, uri)), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, uri), []byte(raw), 0o400); err != nil {
		t.Fatal(err)
	}
	manifest, _ := json.Marshal(Manifest{SchemaVersion: 1, SourceID: "synthetic-osm", RecordKind: "original", SHA256: sha, Bytes: int64(len(raw)), OriginalURI: uri, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"})
	root, err := os.OpenRoot(dir)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { root.Close() })
	config, err := os.ReadFile("../../tests/fixtures/osm/config.json")
	if err != nil {
		t.Fatal(err)
	}
	return root, manifest, config
}
func TestOSMStrictAdapterAndBudgets(t *testing.T) {
	raw, err := os.ReadFile("../../tests/fixtures/osm/complete.osm")
	if err != nil {
		t.Fatal(err)
	}
	root, m, cfg := osmFixture(t, string(raw))
	result, err := ValidateOSM(context.Background(), root, m, cfg)
	if err != nil || result.Elements != 13 || result.References != 15 || len(result.Public) != 8 {
		t.Fatalf("complete fixture %v %+v", err, result)
	}
	for _, test := range []struct{ name, raw, code string }{
		{"hash-before-parser", "<not xml", "HASH_MISMATCH"},
		{"empty", "<osm version=\"0.6\"/>", "EMPTY_OSM"},
		{"dtd", "<!DOCTYPE osm><osm version=\"0.6\"/>", "OSM_DIRECTIVE_DISABLED"},
		{"duplicate attr", "<osm version=\"0.6\" version=\"0.6\"/>", "INVALID_OSM"},
		{"missing node", strings.Replace(string(raw), `<nd ref="1"/>`, `<nd ref="88"/>`, 1), "OSM_MISSING_REFERENCE"},
		{"nonfinite", strings.Replace(string(raw), `lat="12"`, `lat="NaN"`, 1), "INVALID_COORDINATE"},
		{"no coordinate", strings.Replace(string(raw), `lat="12"`, "", 1), "INVALID_COORDINATE"},
		{"out of range", strings.Replace(string(raw), `lat="12"`, `lat="91"`, 1), "INVALID_COORDINATE"},
		{"other version", strings.Replace(string(raw), `version="0.6"`, `version="0.7"`, 1), "INVALID_OSM"},
		{"second root", string(raw) + `<osm version="0.6"/>`, "INVALID_OSM"},
		{"way of one node", `<osm version="0.6"><node id="1" lat="1" lon="1"/><way id="1"><nd ref="1"/></way></osm>`, "INVALID_OSM_ELEMENT"},
		{"way with a position", `<osm version="0.6"><node id="1" lat="1" lon="1"/><way id="1" lat="1"><nd ref="1"/><nd ref="1"/></way></osm>`, "INVALID_OSM_ELEMENT"},
		{"relation with a position", `<osm version="0.6"><node id="1" lat="1" lon="1"/><relation id="1" lon="1"><member type="node" ref="1" role=""/></relation></osm>`, "INVALID_OSM_ELEMENT"},
		{"node with nodes", `<osm version="0.6"><node id="1" lat="1" lon="1"><nd ref="1"/></node></osm>`, "INVALID_OSM_ELEMENT"},
		{"unknown root", "<osmChange version=\"0.6\"/>", "INVALID_OSM"},
		{"unknown child", strings.Replace(string(raw), "<node id=", "<unknown/><node id=", 1), "INVALID_OSM"},
		{"duplicate node", strings.Replace(string(raw), "</osm>", `<node id="1" lat="1" lon="1"/></osm>`, 1), "DUPLICATE_SOURCE_ID"},
		{"missing relation", strings.Replace(string(raw), `type="relation" ref="1"`, `type="relation" ref="99"`, 1), "OSM_MISSING_REFERENCE"},
	} {
		t.Run(test.name, func(t *testing.T) {
			r, m, c := osmFixture(t, test.raw)
			if test.code == "HASH_MISMATCH" {
				var manifest Manifest
				_ = json.Unmarshal(m, &manifest)
				manifest.SHA256 = strings.Repeat("a", 64)
				manifest.OriginalURI = "data/originals/sha256/aa/" + manifest.SHA256 + "/original"
				_ = r.MkdirAll(filepath.Dir(manifest.OriginalURI), 0o700)
				_ = r.WriteFile(manifest.OriginalURI, []byte(test.raw), 0o400)
				m, _ = json.Marshal(manifest)
			}
			_, err := ValidateOSM(context.Background(), r, m, c)
			i, ok := err.(*Issue)
			if !ok || i.Code != test.code {
				t.Fatalf("wanted %s got %v", test.code, err)
			}
		})
	}
	for _, n := range []int{999, 1000, 1001} {
		t.Run(fmt.Sprint("elements-", n), func(t *testing.T) {
			s := `<osm version="0.6">`
			for j := 1; j <= n; j++ {
				s += fmt.Sprintf(`<node id="%d" lat="12" lon="77"/>`, j)
			}
			s += "</osm>"
			r, m, c := osmFixture(t, s)
			_, err := ValidateOSM(context.Background(), r, m, c)
			if (err == nil) != (n <= 1000) {
				t.Fatalf("boundary %d %v", n, err)
			}
		})
	}
	for _, n := range []int{128, 129} {
		t.Run(fmt.Sprint("tags-", n), func(t *testing.T) {
			s := `<osm version="0.6"><node id="1" lat="12" lon="77">`
			for j := range n {
				s += fmt.Sprintf(`<tag k="k%d" v="v"/>`, j)
			}
			r, m, c := osmFixture(t, s+`</node></osm>`)
			_, err := ValidateOSM(context.Background(), r, m, c)
			if (err == nil) != (n <= 128) {
				t.Fatalf("boundary %d %v", n, err)
			}
		})
	}
	for _, n := range []int{9999, 10000, 10001} {
		t.Run(fmt.Sprint("references-", n), func(t *testing.T) {
			s := `<osm version="0.6"><node id="1" lat="12" lon="77"/><way id="1">` + strings.Repeat(`<nd ref="1"/>`, n) + `</way></osm>`
			r, m, c := osmFixture(t, s)
			_, err := ValidateOSM(context.Background(), r, m, c)
			if (err == nil) != (n <= 10000) {
				t.Fatalf("boundary %d %v", n, err)
			}
		})
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err = ValidateOSM(ctx, root, m, cfg); err == nil {
		t.Fatal("cancelled input accepted")
	}
}
func TestOSMConfigAndBundleIsolation(t *testing.T) {
	raw, _ := os.ReadFile("../../tests/fixtures/osm/complete.osm")
	root, m, cfg := osmFixture(t, string(raw))
	for _, c := range []string{`{}`, `{"version":"osm-preserve-v1","category_keys":["shop","shop"]}`, `{"version":"osm-preserve-v1","category_keys":["shop"],"snap_metres":2}`} {
		if _, err := ValidateOSM(context.Background(), root, m, []byte(c)); err == nil {
			t.Fatal("unsafe config accepted")
		}
	}
	input, err := ValidateOSM(context.Background(), root, m, cfg)
	if err != nil {
		t.Fatal(err)
	}
	output, e := os.OpenRoot(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	defer output.Close()
	release := "00000000-0000-4000-8000-000000000404"
	if _, err = WriteOSMBundle(output, release, input); err != nil {
		t.Fatal(err)
	}
	before, _ := output.ReadFile(release + "/source.osm")
	if string(before) != string(raw) {
		t.Fatal("topology was rewritten")
	}
	if _, err = WriteOSMBundle(output, release, input); err == nil {
		t.Fatal("overwrote export")
	}
	if _, err = WriteOSMBundle(output, "../escape", input); err == nil {
		t.Fatal("path escaped")
	}
}
