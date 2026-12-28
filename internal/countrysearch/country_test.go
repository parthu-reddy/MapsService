package countrysearch

import (
	"bytes"
	"context"
	"encoding/json"
	"log/slog"
	"mapsservice.local/maps/internal/platform/digest"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
)

func fixture(t *testing.T, mode *atomic.Int32) (Config, func()) {
	t.Helper()
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	data := filepath.Join(dir, "data")
	if e = os.Mkdir(data, 0700); e != nil {
		t.Fatal(e)
	}
	put := func(path string, v any) string {
		raw, e := json.Marshal(v)
		if e != nil {
			t.Fatal(e)
		}
		if e = os.WriteFile(path, raw, 0600); e != nil {
			t.Fatal(e)
		}
		return digest.Hex(raw)
	}
	recipe := map[string]any{"fixture": "synthetic model only"}
	recipeSHA := put(filepath.Join(data, "search.json"), recipe)
	dump := []byte("PGDMPsynthetic model bytes, not a database")
	if e = os.WriteFile(filepath.Join(data, "index.dump"), dump, 0600); e != nil {
		t.Fatal(e)
	}
	source := strings.Repeat("a", 64)
	original := "1234567890123456789"
	restored := "9876543210123456789"
	native := map[string]any{"source_sha256": source, "recipe_sha256": recipeSHA, "database_system_id": original, "placex_rows": 2, "pending_rows": 0, "frozen": true, "native_version": "5.3.2", "postgres_version_num": 160014}
	nativeSHA := put(filepath.Join(data, "native-proof.json"), native)
	build := map[string]any{"status": "native_index_built_pending_restore_and_search_qa", "source_sha256": source, "recipe_sha256": recipeSHA, "snapshot_sha256": digest.Hex(dump), "snapshot_bytes": len(dump), "native_proof_sha256": nativeSHA, "database_system_id": original, "placex_rows": 2, "activated": false, "production_admitted": false}
	buildSHA := put(filepath.Join(data, "build.json"), build)
	qaPath := filepath.Join(dir, "qa.json")
	qaSHA := put(qaPath, map[string]any{"status": "passed", "source_sha256": source, "snapshot_sha256": digest.Hex(dump), "database_system_id": restored, "build_sha256": buildSHA, "source_cases": 4, "production_ready": false, "scope": "synthetic model only; no native or India proof"})
	marker := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/proof" || r.URL.ForceQuery || r.URL.RawQuery != "" || r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" {
			t.Error("unsafe marker request")
		}
		m := Marker{Source: source, Recipe: recipeSHA, System: restored, User: "www-data", ReadOnly: true}
		switch mode.Load() {
		case 1:
			m.Source = strings.Repeat("b", 64)
		case 2:
			m.System = original
		case 3:
			m.Superuser = true
		case 4:
			m.ReadOnly = false
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(m)
	}))
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" {
			t.Error("caller credentials reached engine")
		}
		if mode.Load() == 5 {
			w.WriteHeader(503)
			return
		}
		if r.URL.Path == "/status" {
			w.Write([]byte(`{"status":0,"software_version":"5.3.2"}`))
			return
		}
		if r.URL.Query().Get("format") != "jsonv2" || r.URL.Query().Get("accept-language") != "en" {
			t.Error("native contract lost")
		}
		if mode.Load() == 6 {
			mode.Store(1)
		}
		if r.URL.Query().Has("postalcode") {
			w.Write([]byte(`[{"address":{"postcode":"560001","country_code":"in"}}]`))
			return
		}
		if r.URL.Query().Get("polygon_geojson") != "1" {
			t.Error("centroid-only projection")
		}
		row := nativeFeature{Type: "node", ID: json.Number("9007199254740993"), Name: "Owned source point", Display: "Owned source point", Address: map[string]string{"city": "Owned city"}, Geometry: json.RawMessage(`{"type":"Point","coordinates":[77.6,12.97]}`)}
		if r.URL.Path == "/reverse" {
			json.NewEncoder(w).Encode(row)
		} else {
			json.NewEncoder(w).Encode([]nativeFeature{row})
		}
	}))
	return Config{Directory: data, BuildSHA: buildSHA, QAFile: qaPath, QASHA: qaSHA, EngineURL: engine.URL, ProofURL: marker.URL}, func() { engine.Close(); marker.Close() }
}

func TestCountrySearchPinnedSourceNativeIdentityAndPostProjectionFence(t *testing.T) {
	var logs bytes.Buffer
	previous := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(&logs, nil)))
	defer slog.SetDefault(previous)
	var mode atomic.Int32
	c, close := fixture(t, &mode)
	defer close()
	a, e := Open(context.Background(), c)
	if e != nil {
		t.Fatal(e)
	}
	defer a.Close()
	p, e := a.Query(context.Background(), "/search", map[string][]string{"q": {"Owned source point"}, "limit": {"10"}})
	if e != nil || len(p.Features) != 1 || p.Features[0].OSMID != "9007199254740993" || !p.Features[0].Supported || p.Release.ProductionAdmitted || p.Interpretation.AddressVerified {
		t.Fatal("source feature/uncertainty lost", e)
	}
	for _, m := range []int32{1, 2, 3, 4, 5, 6} {
		mode.Store(m)
		p, e = a.Query(context.Background(), "/search", map[string][]string{"q": {"Owned source point"}})
		if e == nil || len(p.Features) != 0 {
			t.Fatal("wrong native source, role, outage or changed after query projected", m)
		}
	}
	mode.Store(0)
	found, e := a.Postcode(context.Background(), "560001")
	if e != nil || !found {
		t.Fatal(e)
	}
	found, e = a.Postcode(context.Background(), "560002")
	if e != nil || found {
		t.Fatal("invented postal observation", e)
	}
	if _, e = a.Query(context.Background(), "/search", map[string][]string{"q": {"x"}, "format": {"xml"}}); e == nil {
		t.Fatal("native protocol override")
	}
	if e = os.WriteFile(filepath.Join(c.Directory, "index.dump"), []byte("changed source bytes"), 0600); e != nil {
		t.Fatal(e)
	}
	if a.Check(context.Background()) == nil {
		t.Fatal("changed sealed bytes remained ready")
	}
	if strings.Contains(logs.String(), "Owned source point") || strings.Contains(logs.String(), c.Directory) || strings.Contains(logs.String(), c.EngineURL) {
		t.Fatal("private source/request data logged")
	}
	for _, raw := range bytes.Split(bytes.TrimSpace(logs.Bytes()), []byte("\n")) {
		var row map[string]any
		if json.Unmarshal(raw, &row) != nil || row["operation"] != "country_search" || row["stage"] == "" || row["request_id"] == "" || row["duration_seconds"] == nil || row["error_kind"] != "source_or_dependency_unavailable" {
			t.Fatal("missing actionable safe failure record")
		}
	}
}

func TestCountrySearchFullGeometryDoesNotInventCentroidEndpoints(t *testing.T) {
	a := &Adapter{Hash: strings.Repeat("a", 64), SourceSHA: strings.Repeat("b", 64), SnapshotSHA: strings.Repeat("c", 64)}
	row := nativeFeature{Type: "way", ID: json.Number("42"), Display: "Area", Address: map[string]string{}, Geometry: json.RawMessage(`{"type":"Point","coordinates":[77,12]}`)}
	p, e := a.page([]nativeFeature{row})
	if e != nil || p.Features[0].Supported || string(p.Features[0].Geometry) != "null" {
		t.Fatal("native centroid became source geometry", e)
	}
	for _, raw := range []string{`{"type":"LineString","coordinates":[[77,12]]}`, `{"type":"Polygon","coordinates":[[[77,12],[78,12],[78,13],[77,13]]]}`, `{"type":"Point","coordinates":[120,12]}`} {
		valid, _, e := geometry(json.RawMessage(raw))
		if e != nil || valid {
			t.Fatal("unsupported/incomplete geometry admitted", raw, e)
		}
	}
	row.Geometry = json.RawMessage(`{"type":"LineString","coordinates":[[77,12],[77.1,12.1]]}`)
	p, e = a.page([]nativeFeature{row})
	if e != nil || !p.Features[0].Supported {
		t.Fatal(e)
	}
	row.ID = json.Number("9223372036854775808")
	if _, e = a.page([]nativeFeature{row}); e == nil {
		t.Fatal("inexact source identity")
	}
}

func TestCountrySearchLocalConfigurationAndImmutableFileRoles(t *testing.T) {
	var mode atomic.Int32
	c, close := fixture(t, &mode)
	defer close()
	for _, raw := range []string{"https://127.0.0.1:8833", "http://localhost:8833", "http://127.0.0.1:0", "http://127.0.0.1:65536", "http://127.0.0.1:8833/path", "http://127.0.0.1:8833?x=1", "http://user@127.0.0.1:8833"} {
		bad := c
		bad.EngineURL = raw
		if Valid(bad) {
			t.Fatal("nonlocal or caller-selectable endpoint")
		}
	}
	alias := filepath.Join(filepath.Dir(c.QAFile), "qa-alias.json")
	if e := os.Symlink(c.QAFile, alias); e != nil {
		t.Fatal(e)
	}
	c.QAFile = alias
	if a, e := Open(context.Background(), c); e == nil {
		a.Close()
		t.Fatal("symlink QA authority")
	}
}
