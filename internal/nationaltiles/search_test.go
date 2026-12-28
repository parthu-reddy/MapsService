package nationaltiles

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/searchindex"
)

func searchPolicy(t *testing.T) (SearchPolicy, SearchRecipe, []byte) {
	t.Helper()
	raw, e := os.ReadFile("../../pipelines/national-search/nominatim.json")
	if e != nil {
		t.Fatal(e)
	}
	p := SearchPolicy{Version: SearchVersion, SourceSHA: strings.Repeat("a", 64), SourceBytes: 1, RecipeSHA: digest.Hex(raw), Image: searchindex.EngineImage, MemoryBytes: 4 << 30, CPUs: 2, DiskBytes: 32 << 30, MaxFiles: 100000, ReserveBytes: 8 << 30, TimeoutSeconds: 5400, Development: true}
	r, e := DecodeSearchRecipe(raw, p)
	if e != nil {
		t.Fatal(e)
	}
	return p, r, raw
}

func TestSearchPolicyRecipeAndIndependentApproval(t *testing.T) {
	p, recipe, _ := searchPolicy(t)
	if _, e := DecodeSearchPolicy(document(p)); e != nil {
		t.Fatal(e)
	}
	for _, change := range []func(*SearchPolicy){func(p *SearchPolicy) { p.Version = RoutingVersion }, func(p *SearchPolicy) { p.Image = ValhallaImage }, func(p *SearchPolicy) { p.SourceBytes = 3 << 30 }, func(p *SearchPolicy) { p.MemoryBytes = 5 << 30 }, func(p *SearchPolicy) { p.ReserveBytes = 7 << 30 }, func(p *SearchPolicy) { p.Development = false }} {
		bad := p
		change(&bad)
		if _, e := DecodeSearchPolicy(document(bad)); e == nil {
			t.Fatal("unsafe search policy accepted")
		}
	}
	for _, change := range []func(*SearchRecipe){func(r *SearchRecipe) { r.Threads = 9 }, func(r *SearchRecipe) { r.OutputGroup = 0 }, func(r *SearchRecipe) { r.CacheMiB = 1024 }, func(r *SearchRecipe) { r.SharedMiB = 1024 }, func(r *SearchRecipe) { r.WorkMiB = 512 }} {
		bad := recipe
		change(&bad)
		raw := document(bad)
		policy := p
		policy.RecipeSHA = digest.Hex(raw)
		if _, e := DecodeSearchRecipe(raw, policy); e == nil {
			t.Fatal("unsafe search recipe accepted")
		}
	}
	c := Config{Policy: document(p), Source: "PRIVATE-unopened", Profile: "PRIVATE-unopened", Output: "PRIVATE-uncreated"}
	c.PolicySHA = digest.Hex(c.Policy)
	for _, use := range []string{"inactive_local_basemap_development", "inactive_local_routing_development"} {
		a := approval(p.limits(), c.PolicySHA, time.Now().UTC())
		a.SourceUse = use
		c.Approval = document(a)
		if _, e := RunSearch(context.Background(), c); e != ErrApproval {
			t.Fatal("another job approval authorized search", e)
		}
	}
}

// Existing policy/approval tests cover native authority. This distinct matrix
// proves the new read-only preflight cannot create, overwrite or follow inputs.
func TestSearchReadOnlyPreflightInputIdentityAndNoClobber(t *testing.T) {
	p, _, recipe := searchPolicy(t)
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	source := []byte("independent input bytes; not a native PBF fixture")
	p.SourceBytes, p.SourceSHA = int64(len(source)), digest.Hex(source)
	for _, name := range []string{"inputs", "outputs"} {
		if e = os.Mkdir(filepath.Join(dir, name), 0700); e != nil {
			t.Fatal(e)
		}
	}
	c := Config{Source: filepath.Join(dir, "inputs/source.osm.pbf"), Profile: filepath.Join(dir, "inputs/search.json"), Output: filepath.Join(dir, "outputs/new-attempt"), Policy: document(p)}
	c.PolicySHA = digest.Hex(c.Policy)
	if e = os.WriteFile(c.Source, source, 0600); e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(c.Profile, recipe, 0600); e != nil {
		t.Fatal(e)
	}
	if _, e = searchPreflightInputs(context.Background(), c); e != nil {
		t.Fatal(e)
	}
	if _, e = os.Lstat(c.Output); !os.IsNotExist(e) {
		t.Fatal("read-only preflight created attempt")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = searchPreflightInputs(ctx, c); e != context.Canceled {
		t.Fatal("preflight ignored cancellation", e)
	}
	for _, name := range []string{c.Source, c.Profile} {
		original, e := os.ReadFile(name)
		if e != nil {
			t.Fatal(e)
		}
		changed := append([]byte{}, original...)
		changed[0] ^= 1
		if e = os.WriteFile(name, changed, 0600); e != nil {
			t.Fatal(e)
		}
		if _, e = searchPreflightInputs(context.Background(), c); e == nil {
			t.Fatal("changed input accepted")
		}
		if e = os.WriteFile(name, original, 0600); e != nil {
			t.Fatal(e)
		}
	}
	alias := filepath.Join(dir, "source-alias")
	if e = os.Symlink(c.Source, alias); e != nil {
		t.Fatal(e)
	}
	bad := c
	bad.Source = alias
	if _, e = searchPreflightInputs(context.Background(), bad); e == nil {
		t.Fatal("symlink input accepted")
	}
	if e = os.WriteFile(c.Output, []byte("prior output sentinel"), 0600); e != nil {
		t.Fatal(e)
	}
	if _, e = searchPreflightInputs(context.Background(), c); SafeCode(e) != "OUTPUT_ALREADY_EXISTS" {
		t.Fatal("preflight accepted prior output", e)
	}
	if raw, e := os.ReadFile(c.Output); e != nil || string(raw) != "prior output sentinel" {
		t.Fatal("prior output changed")
	}
}

func TestSearchNativeResourcesAndCapabilityEnvelope(t *testing.T) {
	p, r, _ := searchPolicy(t)
	args := strings.Join(searchArgs(r, p.limits(), Config{Source: "/source", Profile: "/recipe", Output: "/new"}, "maps-national-owned"), "\n")
	for _, expected := range []string{"--network\nnone", "--read-only", "--cap-drop\nALL", "--cap-add\nCHOWN", "--cap-add\nSETUID", "--cap-add\nSETGID", "--entrypoint\n/usr/bin/setpriv", "--regid=20\n--clear-groups\n/bin/sh", "--memory\n4294967296", "src=/source,dst=/input/source.osm.pbf,readonly", "src=/recipe,dst=/profile/search.json,readonly", "--allow-group-access", "maps_country_search_release", "sha256sum --check --status"} {
		if !strings.Contains(args, expected) {
			t.Fatal("fixed search isolation/recipe lost", expected)
		}
	}
	if strings.Count(args, "--cap-add\n") != 3 {
		t.Fatal("unreviewed capability expansion")
	}
	for _, bad := range []string{"DAC_OVERRIDE", "FOWNER", "--privileged", "--publish", "--network\nhost", "docker.sock", "replication --init"} {
		if strings.Contains(args, bad) {
			t.Fatal("unsafe search execution", bad)
		}
	}
}

func TestSearchSnapshotSealIdentityAndFailureGuards(t *testing.T) {
	p, _, recipe := searchPolicy(t)
	dir := t.TempDir()
	root, e := os.OpenRoot(dir)
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	snapshot := []byte("PGDMPindependent format/hash fixture, not a native database")
	proof := map[string]any{"source_sha256": p.SourceSHA, "recipe_sha256": p.RecipeSHA, "native_version": "5.3.2", "database_system_id": "1234567890123456789", "placex_rows": 2, "pending_rows": 0, "frozen": true, "postgres_version_num": 160009}
	os.WriteFile(filepath.Join(dir, "native-proof.json"), document(proof), 0600)
	os.WriteFile(filepath.Join(dir, "search.json"), recipe, 0600)
	os.WriteFile(filepath.Join(dir, "index.dump"), snapshot, 0600)
	os.WriteFile(filepath.Join(dir, "native-snapshot.sha256"), []byte(digest.Hex(snapshot)+"\n"), 0600)
	os.WriteFile(filepath.Join(dir, "work-cleanup.json"), []byte(`{"owned_work_removed":true,"snapshot_retained":true}`), 0600)
	c := Config{PolicySHA: strings.Repeat("b", 64)}
	value, e := sealSearch(context.Background(), root, p.limits(), c, "run", time.Now(), 123)
	if e != nil {
		t.Fatal(e)
	}
	r := value.(*SearchResult)
	if r.SnapshotSHA != digest.Hex(snapshot) || r.SnapshotBytes != int64(len(snapshot)) || r.Rows != 2 || r.Activated || r.Production || r.Status != "native_index_built_pending_restore_and_search_qa" {
		t.Fatal("search provenance/scope lost", r)
	}
	for _, mutation := range []func(){func() { proof["pending_rows"] = 1 }, func() { proof["source_sha256"] = strings.Repeat("c", 64) }} {
		mutation()
		os.WriteFile(filepath.Join(dir, "native-proof.json"), document(proof), 0600)
		if _, e := sealSearch(context.Background(), root, p.limits(), c, "run", time.Now(), 123); SafeCode(e) != "SEARCH_PROOF_INVALID" {
			t.Fatal("invalid native index became sealed", e)
		}
		proof["pending_rows"], proof["source_sha256"] = 0, p.SourceSHA
	}
	os.WriteFile(filepath.Join(dir, "native-proof.json"), document(proof), 0600)
	os.WriteFile(filepath.Join(dir, "index.dump"), []byte("wrong snapshot header"), 0600)
	if _, e := sealSearch(context.Background(), root, p.limits(), c, "run", time.Now(), 123); SafeCode(e) != "SEARCH_SNAPSHOT_INVALID" {
		t.Fatal("wrong dump format accepted", e)
	}
	os.Remove(filepath.Join(dir, "index.dump"))
	os.Symlink(filepath.Join(dir, "search.json"), filepath.Join(dir, "index.dump"))
	if _, e := sealSearch(context.Background(), root, p.limits(), c, "run", time.Now(), 123); SafeCode(e) != "SEARCH_SNAPSHOT_INVALID" {
		t.Fatal("linked dump accepted", e)
	}
}
