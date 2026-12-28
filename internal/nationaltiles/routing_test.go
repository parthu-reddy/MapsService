package nationaltiles

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func routingPolicy(t *testing.T) (RoutingPolicy, []byte) {
	t.Helper()
	raw, e := os.ReadFile("../../pipelines/national-routing/valhalla.json")
	if e != nil {
		t.Fatal(e)
	}
	return RoutingPolicy{Version: RoutingVersion, SourceSHA: strings.Repeat("a", 64), SourceBytes: 1, RecipeSHA: digest.Hex(raw), Image: ValhallaImage, MemoryBytes: 4 << 30, CPUs: 2, DiskBytes: 32 << 30, MaxFiles: 100000, ReserveBytes: 8 << 30, TimeoutSeconds: 5400, Development: true}, raw
}

func TestRoutingPolicyRecipeAndSeparateReviewNamespace(t *testing.T) {
	p, raw := routingPolicy(t)
	if _, e := DecodeRoutingPolicy(document(p)); e != nil || ValidateRoutingRecipe(raw, p) != nil {
		t.Fatal("valid fixed routing policy refused", e)
	}
	for _, mutate := range []func(*RoutingPolicy){func(p *RoutingPolicy) { p.Version = Version }, func(p *RoutingPolicy) { p.Image = PlanetilerImage }, func(p *RoutingPolicy) { p.MemoryBytes = 5 << 30 }, func(p *RoutingPolicy) { p.CPUs = 3 }, func(p *RoutingPolicy) { p.ReserveBytes = 7 << 30 }, func(p *RoutingPolicy) { p.Development = false }, func(p *RoutingPolicy) { p.SourceBytes = 3 << 30 }} {
		v := p
		mutate(&v)
		if _, e := DecodeRoutingPolicy(document(v)); e == nil {
			t.Fatal("unsafe routing policy accepted")
		}
	}
	for _, variant := range []string{"paths", "threads", "elevation", "country", "duplicate"} {
		var native map[string]any
		json.Unmarshal(raw, &native)
		m := native["mjolnir"].(map[string]any)
		switch variant {
		case "paths":
			m["tile_dir"] = "/input"
		case "threads":
			m["concurrency"] = 99
		case "elevation":
			native["additional_data"].(map[string]any)["elevation_url"] = "https://unreviewed.example/"
		case "country":
			m["data_processing"].(map[string]any)["apply_country_overrides"] = true
		}
		bad := document(native)
		if variant == "duplicate" {
			bad = append([]byte(`{"mjolnir":{},`), bad[1:]...)
		}
		v := p
		v.RecipeSHA = digest.Hex(bad)
		if ValidateRoutingRecipe(bad, v) == nil {
			t.Fatal("unsafe recipe accepted", variant)
		}
	}
	c := Config{Source: "PRIVATE-not-opened", Profile: "PRIVATE-not-opened", Output: "PRIVATE-not-created", Policy: document(p)}
	c.PolicySHA = digest.Hex(c.Policy)
	a := approval(p.limits(), c.PolicySHA, time.Now().UTC())
	c.Approval = document(a)
	if _, e := RunRouting(context.Background(), c); e != ErrApproval {
		t.Fatal("basemap approval authorized routing", e)
	}
	a.SourceUse = "inactive_local_routing_development"
	if _, e := decodeReview(document(a), c.PolicySHA, p.limits(), time.Now().UTC(), a.SourceUse); e != nil {
		t.Fatal("independent routing approval refused", e)
	}
}

func TestRoutingFixedNativeEnvelopeAndGraphManifest(t *testing.T) {
	p, recipe := routingPolicy(t)
	c := Config{Source: "/source.osm.pbf", Profile: "/recipe.json", Output: "/new-output", PolicySHA: strings.Repeat("c", 64)}
	args := strings.Join(routingArgs(p.limits(), c, "maps-national-owned"), "\n")
	for _, expected := range []string{"--network\nnone", "--read-only", "--cap-drop\nALL", "--memory\n4294967296", "--cpus\n2", "dst=/input/source.osm.pbf,readonly", "dst=/profile/valhalla.json,readonly", "valhalla_build_tiles -c /output/valhalla.json -j 2 /input/source.osm.pbf"} {
		if !strings.Contains(args, expected) {
			t.Fatal("fixed isolation/recipe lost", expected)
		}
	}
	for _, bad := range []string{"--network\nhost", "--privileged", "--publish", "Planetiler", "NationalMapsProfile"} {
		if strings.Contains(args, bad) {
			t.Fatal("wrong or expanded recipe", bad)
		}
	}
	dir := t.TempDir()
	os.MkdirAll(filepath.Join(dir, "tiles/2/001"), 0700)
	data := []byte("independently authored graph bytes, not native semantics")
	os.WriteFile(filepath.Join(dir, "tiles/2/001/002.gph"), data, 0600)
	os.WriteFile(filepath.Join(dir, "valhalla.json"), recipe, 0600)
	root, e := os.OpenRoot(dir)
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	value, e := sealRouting(context.Background(), root, p.limits(), c, "run", time.Now(), 123)
	if e != nil {
		t.Fatal(e)
	}
	r := value.(*RoutingResult)
	if len(r.Files) != 1 || r.Files[0].SHA != digest.Hex(data) || r.GraphBytes != int64(len(data)) || r.PolicySHA != c.PolicySHA || r.Activated || r.Production || r.Status != "native_graph_built_pending_route_qa" {
		t.Fatal("graph manifest identity or scope lost", r)
	}
	os.WriteFile(filepath.Join(dir, "tiles/2/001/unexpected"), data, 0600)
	if _, e := sealRouting(context.Background(), root, p.limits(), c, "run", time.Now(), 123); e == nil {
		t.Fatal("unknown graph output accepted")
	}
	os.Remove(filepath.Join(dir, "tiles/2/001/unexpected"))
	os.Remove(filepath.Join(dir, "tiles/2/001/002.gph"))
	os.Symlink(filepath.Join(dir, "valhalla.json"), filepath.Join(dir, "tiles/2/001/002.gph"))
	if _, e := sealRouting(context.Background(), root, p.limits(), c, "run", time.Now(), 123); e == nil {
		t.Fatal("linked graph output accepted")
	}
}

func TestRoutingNativeStageIsolationRetainsEnvelope(t *testing.T) {
	p, _ := routingPolicy(t)
	p.IsolateStages = true
	if _, e := DecodeRoutingPolicy(document(p)); e == nil {
		t.Fatal("isolated recipe requires single native worker")
	}
	p.CPUs = 1
	if _, e := DecodeRoutingPolicy(document(p)); e != nil {
		t.Fatal(e)
	}
	args := strings.Join(routingStageArgs(p.limits(), Config{Source: "/input", Profile: "/profile", Output: "/new"}, "maps-national-owned", true), "\n")
	for _, expected := range []string{"-j 1 -e build /input/source.osm.pbf && valhalla_build_tiles", "-j 1 -s enhance /input/source.osm.pbf", "--network\nnone", "--memory\n4294967296", "--cpus\n1"} {
		if !strings.Contains(args, expected) {
			t.Fatal("native stage isolation or resource envelope lost", expected)
		}
	}
}
