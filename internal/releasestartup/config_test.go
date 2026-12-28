package releasestartup

import (
	"bytes"
	"context"
	"encoding/json"
	"log/slog"
	"mapsservice.local/maps/internal/countrymap"
	"mapsservice.local/maps/internal/countryrouting"
	"mapsservice.local/maps/internal/nationalrelease"
	"mapsservice.local/maps/internal/postalgeometry"
	"mapsservice.local/maps/internal/regionalmap"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

func configuration() Config {
	return Config{Version: 1, Mode: "engineering", Listen: "127.0.0.1:8780", PublicURL: "https://maps.example/maps-service/", WebDirectory: "/web", DatabaseFile: "/secrets/dsn", CursorKeyFile: "/secrets/key", DescriptorsDirectory: "/descriptors", GraphDirectory: "/graph", GraphEngineURL: "http://engine:8002", ProfileCorpusFile: "/corpus.json", CoverageRelease: "00000000-0000-4000-8000-000000000001", PostalRelease: "00000000-0000-4000-8000-000000000001", MapDirectory: "/map", AssetsDirectory: "/assets", MartinURL: "http://martin:3000", SearchDirectory: "/search", DiscoveryRelease: "00000000-0000-4000-8000-000000000001"}
}

func productionConfiguration() Config {
	h := strings.Repeat("a", 64)
	n := nationalrelease.Config{BasemapRelease: h, AssetsURL: "http://assets:8793", OSMNotice: "© OpenStreetMap contributors, ODbL 1.0", PostalNotice: "India PIN code boundaries, CC0 1.0"}
	n.Routing = countryrouting.Config{Directory: "/data/graph", BuildSHA: h, ServingFile: "/data/serving.json", ServingSHA: h, AccessFile: "/data/access.bin", AccessSHA: h, CorpusFile: "/data/corpus.json", CorpusSHA: h, QAFile: "/data/qa.json", QASHA: h, EngineURL: "http://valhalla:8002"}
	n.Postal = nationalrelease.PostalConfig{Geometry: postalgeometry.Config{Source: "/data/postal.geojson", Index: "/data/index.json", IndexSHA: h}, Adjacency: "/data/adjacency.json", AdjacencySHA: h}
	n.Search = nationalrelease.SearchConfig{EngineURL: "http://nominatim:8080", Manifest: "/data/search/manifest.json", ManifestSHA: h}
	return Config{Version: 1, Mode: "production", Listen: "0.0.0.0:8794", National: &n}
}

func regionalConfiguration() Config {
	return Config{Version: 1, Mode: "regional_development", Listen: "127.0.0.1:8810", PublicURL: "http://127.0.0.1:8810/", WebDirectory: "/web", Regional: &regionalmap.Config{Directory: "/regional", ManifestSHA256: strings.Repeat("a", 64), GraphURL: "http://127.0.0.1:8811", SearchURL: "http://127.0.0.1:8812"}}
}

func TestStartupConfigurationAndPrivateFailure(t *testing.T) {
	c := configuration()
	raw, _ := json.Marshal(c)
	if _, err := decode(raw); err != nil {
		t.Fatal(err)
	}
	for _, budget := range []int{0, 1, 4, 8} {
		v := c
		v.DatabasePoolConnections = budget
		b, _ := json.Marshal(v)
		parsed, e := decode(b)
		want := int32(budget)
		if budget == 0 {
			want = 4
		}
		if e != nil || parsed.databaseConnections() != want {
			t.Fatal("bounded database budget refused", budget, e)
		}
	}
	for _, budget := range []int{-1, 9, 1000000} {
		v := c
		v.DatabasePoolConnections = budget
		b, _ := json.Marshal(v)
		if _, e := decode(b); e == nil {
			t.Fatal("unbounded database budget accepted", budget)
		}
	}
	if _, e := decode(append([]byte(`{"database_pool_connections":1.5,`), raw[1:]...)); e == nil {
		t.Fatal("fractional database budget accepted")
	}
	analysis := &AnalysisConfig{MatrixURL: "http://matrix:8002", IsochroneURL: "http://isochrone:8002", MatchURL: "http://match:8002", OptimiseURL: "http://optimise:8002"}
	c.Analysis = analysis
	enabled, _ := json.Marshal(c)
	if _, err := decode(enabled); err != nil {
		t.Fatal("complete isolated analysis configuration refused", err)
	}
	for _, endpoint := range []string{"", "http://engine:8002/", "http://MATRIX:8002", "http://matrix:8002?", "http://user:secret@worker:8002", "https://worker:8002", "http://worker:8002/private"} {
		copy := *analysis
		copy.MatchURL = endpoint
		c.Analysis = &copy
		if c.validate() == nil {
			t.Fatal("invalid/shared analysis endpoint accepted")
		}
	}
	c.Analysis = nil
	previousBundle := c
	c.Retained = map[string]Config{strings.Repeat("a", 64): previousBundle}
	retained, _ := json.Marshal(c)
	if _, err := decode(retained); err != nil {
		t.Fatal("valid bounded retained bundle refused", err)
	}
	for _, mutate := range []func(*Config){
		func(c *Config) { c.Retained["wrong"] = previousBundle },
		func(c *Config) {
			p := previousBundle
			p.DatabasePoolConnections = 8
			c.Retained[strings.Repeat("a", 64)] = p
		},
		func(c *Config) {
			p := previousBundle
			p.DatabaseFile = "/different/dsn"
			c.Retained[strings.Repeat("a", 64)] = p
		},
		func(c *Config) {
			p := previousBundle
			p.PublicURL = "https://other.example/"
			c.Retained[strings.Repeat("a", 64)] = p
		},
		func(c *Config) {
			p := previousBundle
			p.Retained = map[string]Config{}
			c.Retained[strings.Repeat("a", 64)] = p
		},
		func(c *Config) {
			p := previousBundle
			p.Version = 2
			c.Retained[strings.Repeat("a", 64)] = p
		},
		func(c *Config) {
			p := previousBundle
			p.Mode = "production"
			c.Retained[strings.Repeat("a", 64)] = p
		},
		func(c *Config) {
			for _, h := range []string{"b", "c", "d"} {
				c.Retained[strings.Repeat(h, 64)] = previousBundle
			}
		},
	} {
		v := c
		v.Retained = map[string]Config{strings.Repeat("a", 64): previousBundle}
		mutate(&v)
		if v.validate() == nil {
			t.Fatal("unsafe/unbounded retained bundle accepted")
		}
	}
	c.Retained = nil
	for name, raw := range map[string][]byte{"duplicate": append([]byte(`{"mode":"production",`), raw[1:]...), "unknown": append([]byte(`{"unexpected":true,`), raw[1:]...), "trailing": append(append([]byte{}, raw...), []byte("{}")...), "oversized": bytes.Repeat([]byte(" "), 32769), "null": []byte("null")} {
		t.Run(name, func(t *testing.T) {
			if _, err := decode(raw); err == nil {
				t.Fatal("ambiguous configuration accepted")
			}
		})
	}
	for _, mutate := range []func(*Config){func(c *Config) { c.PostalRelease = "" }, func(c *Config) { c.Mode = "production" }, func(c *Config) { c.Listen = ":8780" }, func(c *Config) { c.PublicURL = "http://public.example/" }, func(c *Config) { c.PublicURL = "https://maps.example/%2e/" }, func(c *Config) { c.DatabaseFile = "relative" }} {
		v := c
		mutate(&v)
		if v.validate() == nil {
			t.Fatal("unsafe config accepted")
		}
	}
	dir := t.TempDir()
	path := filepath.Join(dir, "config.json")
	if err := os.WriteFile(path, raw, 0600); err != nil {
		t.Fatal(err)
	}
	// Resolve the platform's temporary directory alias before testing link denial.
	path, _ = filepath.EvalSymlinks(path)
	if _, err := Load(path); err != nil {
		t.Fatal(err)
	}
	link := filepath.Join(filepath.Dir(path), "link")
	if err := os.Symlink(path, link); err != nil {
		t.Fatal(err)
	}
	if _, err := Load(link); err == nil {
		t.Fatal("symlink config accepted")
	}
	if _, err := ReadFile(path, int64(len(raw)-1)); err == nil {
		t.Fatal("oversize file accepted")
	}
	var sink bytes.Buffer
	previous := log
	log = slog.New(slog.NewJSONHandler(&sink, nil))
	defer func() { log = previous }()
	c.DatabaseFile = "/private-dsn-CANARY-do-not-log"
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	h, err := Start(ctx, c)
	if err == nil || h != nil {
		t.Fatal("failed start exposed handler")
	}
	if strings.Contains(sink.String(), "CANARY") || strings.Contains(sink.String(), "maps.example") {
		t.Fatal("private configuration logged")
	}
	var entry map[string]any
	if json.Unmarshal(sink.Bytes(), &entry) != nil || entry["operation"] != "public_startup" || entry["stage"] != "database_configuration" || entry["run_id"] == "" || entry["duration_seconds"] == nil || entry["error_kind"] != "context_unavailable" {
		t.Fatalf("incomplete safe log: %s", sink.String())
	}
}

func TestRegionalModeIsLocalAndDisjoint(t *testing.T) {
	c := regionalConfiguration()
	raw, _ := json.Marshal(c)
	if _, e := decode(raw); e != nil {
		t.Fatal(e)
	}
	preview := c
	preview.PublicURL = "https://owned-preview.trycloudflare.com/"
	if preview.validate() != nil {
		t.Fatal("explicit HTTPS preview refused")
	}
	preview.Listen = "0.0.0.0:8810"
	if preview.validate() == nil {
		t.Fatal("HTTPS preview listens to every address")
	}
	withCountry := c
	withCountry.Country = &countrymap.Config{PublicURL: c.PublicURL}
	if withCountry.validate() != nil {
		t.Fatal("local country display configuration refused")
	}
	for _, mutate := range []func(*Config){
		func(v *Config) { v.Country.PublicURL = "http://127.0.0.1:8830/" },
		func(v *Config) { v.Country.PublicURL = "https://maps.example/" },
		func(v *Config) { v.Mode = "engineering" },
		func(v *Config) { v.PublicURL = "https://owned-preview.trycloudflare.com/" },
	} {
		v := withCountry
		pin := *withCountry.Country
		v.Country = &pin
		mutate(&v)
		if v.validate() == nil {
			t.Fatal("country display escaped local regional host")
		}
	}
	for _, mutate := range []func(*Config){func(c *Config) { c.Mode = "production" }, func(c *Config) { c.Listen = "0.0.0.0:8810" }, func(c *Config) { c.PublicURL = "http://maps.example/" }, func(c *Config) { c.DatabaseFile = "/private/dsn" }, func(c *Config) { c.GraphEngineURL = "http://other:8002" }, func(c *Config) { c.Regional = nil }} {
		copy := c
		mutate(&copy)
		if copy.validate() == nil {
			t.Fatal("unsafe or mixed regional configuration accepted")
		}
	}
}

func TestManagedGraphConfigurationIsExplicitAndBounded(t *testing.T) {
	c := configuration()
	c.GraphDirectory, c.GraphEngineURL = "/data", "http://127.0.0.1:8002"
	c.ManagedGraph = &ManagedGraphConfig{Version: 1, LeaseDirectory: "/leases", ReleaseSetSHA256: strings.Repeat("a", 64), GraphRelease: "sha256:" + strings.Repeat("b", 64), Executable: "/usr/local/bin/valhalla_service", ExecutableSHA256: strings.Repeat("c", 64)}
	raw, _ := json.Marshal(c)
	if _, err := decode(raw); err != nil {
		t.Fatal("explicit bounded managed recipe refused", err)
	}
	for _, mutate := range []func(*Config){
		func(v *Config) { v.ManagedGraph.Version = 2 },
		func(v *Config) { v.ManagedGraph.ReleaseSetSHA256 = "" },
		func(v *Config) { v.ManagedGraph.GraphRelease = strings.Repeat("b", 64) },
		func(v *Config) { v.ManagedGraph.ExecutableSHA256 = strings.Repeat("C", 64) },
		func(v *Config) { v.ManagedGraph.Executable = "/bin/sh" },
		func(v *Config) { v.ManagedGraph.LeaseDirectory = "/" },
		func(v *Config) { v.ManagedGraph.LeaseDirectory = "/data/leases" },
		func(v *Config) { v.ManagedGraph.LeaseDirectory = "/secrets" },
		func(v *Config) { v.ManagedGraph.LeaseDirectory = "/data/../leases" },
		func(v *Config) { v.GraphDirectory = "/other" },
		func(v *Config) { v.GraphEngineURL = "http://external:8002" },
		func(v *Config) { v.Analysis = &AnalysisConfig{} },
		func(v *Config) { v.Retained = map[string]Config{} },
		func(v *Config) { v.Mode = "production" },
	} {
		v := c
		m := *c.ManagedGraph
		v.ManagedGraph = &m
		mutate(&v)
		if v.validate() == nil {
			t.Fatal("unsupported managed ownership accepted")
		}
	}
	for _, injected := range []string{`"arguments":["/bin/sh"],`, `"pid":123,`, `"lease_directory":"/other",`} {
		bad := bytes.Replace(raw, []byte(`"managed_graph":{`), []byte(`"managed_graph":{`+injected), 1)
		if _, err := decode(bad); err == nil {
			t.Fatal("ambiguous/arbitrary managed command accepted")
		}
	}
	previous := c
	c.ManagedGraph = nil
	c.Retained = map[string]Config{strings.Repeat("d", 64): previous}
	if c.validate() == nil {
		t.Fatal("managed retained engine escaped v1 single-bundle boundary")
	}
}

// Production mode carries only the pinned national set and a container listener;
// every engineering and regional field, and a web directory, refuse.
func TestProductionModeIsNationalOnly(t *testing.T) {
	c := productionConfiguration()
	n := *c.National
	raw, _ := json.Marshal(c)
	if _, e := decode(raw); e != nil {
		t.Fatal("production configuration refused", e)
	}
	for name, mutate := range map[string]func(*Config){
		"web":      func(c *Config) { c.WebDirectory = "/web" },
		"public":   func(c *Config) { c.PublicURL = "https://maps.example/" },
		"regional": func(c *Config) { c.Regional = &regionalmap.Config{} },
		"database": func(c *Config) { c.DatabaseFile = "/dsn" },
		"listen":   func(c *Config) { c.Listen = "release:8794" },
		"missing":  func(c *Config) { c.National = nil },
		"invalid":  func(c *Config) { bad := n; bad.BasemapRelease = "x"; c.National = &bad },
	} {
		v := c
		mutate(&v)
		raw, _ := json.Marshal(v)
		if _, e := decode(raw); e == nil {
			t.Fatal(name, "accepted")
		}
	}
	engineering := configuration()
	engineering.National = &n
	if engineering.validate() == nil {
		t.Fatal("national set attached to engineering mode")
	}
}

// A field that a mode does not read refuses the configuration, a field added later too.
func TestEachModeRefusesTheFieldsItDoesNotUse(t *testing.T) {
	for _, mode := range []struct {
		c    Config
		used string
	}{
		{productionConfiguration(), " Version Mode Listen National "},
		{regionalConfiguration(), " Version Mode Listen PublicURL WebDirectory Regional Country "},
	} {
		if mode.c.validate() != nil {
			t.Fatal(mode.c.Mode, "refused")
		}
		for i := range reflect.TypeFor[Config]().NumField() {
			name := reflect.TypeFor[Config]().Field(i).Name
			if strings.Contains(mode.used, " "+name+" ") {
				continue
			}
			c := mode.c
			switch field := reflect.ValueOf(&c).Elem().Field(i); field.Kind() {
			case reflect.String:
				field.SetString("x")
			case reflect.Int:
				field.SetInt(1)
			case reflect.Map:
				field.Set(reflect.MakeMap(field.Type()))
			case reflect.Pointer:
				field.Set(reflect.New(field.Type().Elem()))
			default:
				t.Fatal(name, "has a kind that this test does not set")
			}
			if c.validate() == nil {
				t.Errorf("%s accepts %s", mode.c.Mode, name)
			}
		}
	}
}

func TestEngineeringModeChecksItsControlsAndHasNoRegionalMap(t *testing.T) {
	h := strings.Repeat("a", 64)
	controls := ControlsConfig{DatabaseFile: "/controls/dsn", CatalogueFile: "/controls/catalogue", CatalogueSHA256: h, LegalityFile: "/controls/legality", LegalitySHA256: h}
	c := configuration()
	c.Controls = &controls
	if c.validate() != nil {
		t.Fatal("complete controls refused")
	}
	for name, mutate := range map[string]func(*Config){
		"database":       func(c *Config) { c.Controls.DatabaseFile = "dsn" },
		"catalogue":      func(c *Config) { c.Controls.CatalogueFile = "/controls/../catalogue" },
		"legality":       func(c *Config) { c.Controls.LegalityFile = "" },
		"catalogue hash": func(c *Config) { c.Controls.CatalogueSHA256 = strings.ToUpper(h) },
		"legality hash":  func(c *Config) { c.Controls.LegalitySHA256 = h[1:] },
		"regional":       func(c *Config) { c.Regional = regionalConfiguration().Regional },
		"country":        func(c *Config) { c.Country = &countrymap.Config{PublicURL: c.PublicURL} },
	} {
		v, own := c, controls
		v.Controls = &own
		mutate(&v)
		if v.validate() == nil {
			t.Error(name, "accepted")
		}
	}
	other := regionalConfiguration()
	other.PublicURL = "http://127.0.0.1:8811/"
	if other.validate() == nil {
		t.Error("a local regional map is announced on another port than it listens to")
	}
}
