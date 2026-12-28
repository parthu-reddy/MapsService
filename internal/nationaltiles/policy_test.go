package nationaltiles

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func policy() Policy {
	return Policy{Version: Version, SourceSHA: strings.Repeat("a", 64), SourceBytes: 1234, WaterSHA: strings.Repeat("d", 64), WaterBytes: 5, MaxRejected: 1, ProfileSHA: strings.Repeat("b", 64), Image: PlanetilerImage, Bounds: []float64{67, 5, 99, 38}, MemoryBytes: 4 << 30, HeapMiB: 2560, CPUs: 2, DiskBytes: 32 << 30, MaxFiles: 10000, ArchiveBytes: 12 << 30, ReserveBytes: 8 << 30, TimeoutSeconds: 5400, MaxZoom: 14, Development: true}
}

func document(v any) []byte { b, _ := json.Marshal(v); return b }

func approval(p Policy, policySHA string, at time.Time) Approval {
	return Approval{Version: 1, PolicySHA: policySHA, SourceSHA: p.SourceSHA, SourceUse: "inactive_local_basemap_development", SourceReview: true, ResourceGrant: true, Reviewer: "Owned synthetic test reviewer", ReviewedAt: at.UTC().Format(time.RFC3339Nano)}
}

func TestNationalPolicySeparateCapsAndExactReview(t *testing.T) {
	p := policy()
	raw := document(p)
	if _, e := DecodePolicy(raw); e != nil {
		t.Fatal(e)
	}
	now := time.Date(2026, 10, 28, 12, 0, 0, 0, time.UTC)
	a := approval(p, digest.Hex(raw), now)
	if _, e := DecodeApproval(document(a), digest.Hex(raw), p, now); e != nil {
		t.Fatal(e)
	}
	for _, mutate := range []func(*Policy){
		func(p *Policy) { p.MemoryBytes++ }, func(p *Policy) { p.SourceBytes = 2<<30 + 1 },
		func(p *Policy) { p.DiskBytes = 40<<30 + 1 }, func(p *Policy) { p.ReserveBytes-- },
		func(p *Policy) { p.TimeoutSeconds++ }, func(p *Policy) { p.CPUs++ },
		func(p *Policy) { p.HeapMiB = 4096 }, func(p *Policy) { p.Bounds[2] = 120 },
		func(p *Policy) { p.Image = "unreviewed@sha256:" + strings.Repeat("a", 64) },
		func(p *Policy) { p.WaterSHA = "" }, func(p *Policy) { p.WaterBytes = 0 }, func(p *Policy) { p.WaterBytes = 2<<30 + 1 },
		func(p *Policy) { p.MaxRejected = -1 }, func(p *Policy) { p.MaxRejected = maxRejections + 1 },
		func(p *Policy) { p.Development = false }, func(p *Policy) { p.MaxZoom = 22 },
	} {
		changed := policy()
		mutate(&changed)
		if _, e := DecodePolicy(document(changed)); !errors.Is(e, ErrPolicy) {
			t.Fatal("unsafe cap accepted", changed)
		}
	}
	for _, mutate := range []func(*Approval){
		func(a *Approval) { a.ResourceGrant = false }, func(a *Approval) { a.SourceReview = false },
		func(a *Approval) { a.SourceSHA = strings.Repeat("c", 64) }, func(a *Approval) { a.PolicySHA = strings.Repeat("c", 64) },
		func(a *Approval) { a.SourceUse = "production" }, func(a *Approval) { a.Production = true },
		func(a *Approval) { a.Reviewer = "\nprivate" }, func(a *Approval) { a.ReviewedAt = now.Add(-24*time.Hour - time.Second).Format(time.RFC3339Nano) },
		func(a *Approval) { a.ReviewedAt = now.Add(2 * time.Minute).Format(time.RFC3339Nano) },
	} {
		changed := a
		mutate(&changed)
		if _, e := DecodeApproval(document(changed), digest.Hex(raw), p, now); !errors.Is(e, ErrApproval) {
			t.Fatal("unreviewed launch accepted", changed)
		}
	}
	for _, raw := range [][]byte{[]byte("null"), append(document(p), []byte("{}")...), []byte(strings.Replace(string(document(p)), `"version":`, `"version":"wrong","version":`, 1)), []byte(strings.Replace(string(document(p)), `"maxzoom":14`, `"maxzoom":14,"command":"echo bad"`, 1))} {
		if _, e := DecodePolicy(raw); e == nil {
			t.Fatal("ambiguous policy accepted")
		}
	}
}

func TestFixedNativeArgumentsCannotEnableNetworkOrUnboundResources(t *testing.T) {
	p := policy()
	c := Config{Source: "/owned/source.osm.pbf", Water: "/owned/water.zip", Profile: "/owned/NationalMapsProfile.java", Output: "/owned/output"}
	args := dockerArgs(p, c, "maps-national-fixed")
	joined := strings.Join(args, "\n")
	for _, expected := range []string{"--network\nnone", "--pull\nnever", "--memory\n4294967296", "--memory-swap\n4294967296", "--cpus\n2", "--cpu-shares\n2", "-XX:+ExitOnOutOfMemoryError", "--read-only", "--cap-drop\nALL", "--log-driver\nnone", "src=/owned/water.zip,dst=/input/water.zip,readonly", "dst=/input/source.osm.pbf,readonly", "--threads=2", "--download=false", "--fetch-wikidata=false", "--maxzoom=14", "-XX:+UseSerialGC", "-XX:MaxDirectMemorySize=268435456", "-XX:ActiveProcessorCount=2", "memory.events", `"$@"`, `exit "$result"`} {
		if !strings.Contains(joined, expected) {
			t.Fatal("recipe lost required boundary", expected)
		}
	}
	for _, bad := range []string{"--privileged", "--force", "--network=host", "--download=true"} {
		if strings.Contains(joined, bad) {
			t.Fatal("unsafe recipe", bad)
		}
	}
	if !strings.Contains(joined, "--mbtiles-cache-size=-65536") || !strings.Contains(joined, "--mbtiles-temp-store=FILE") {
		t.Fatal("SQLite native memory/temp storage are not bounded")
	}
	// First verify source/profile faults with a valid synthetic approval; the
	// command must not create an output or reach Docker on either fault.
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	c.Output = filepath.Join(dir, "no-effects")
	c.Source, c.Profile = filepath.Join(dir, "source"), filepath.Join(dir, "profile")
	if e := os.WriteFile(c.Source, []byte("actual fixture bytes"), 0600); e != nil {
		t.Fatal(e)
	}
	p.SourceBytes = int64(len("actual fixture bytes"))
	c.Policy = document(p)
	c.PolicySHA = digest.Hex(c.Policy)
	c.Approval = document(approval(p, c.PolicySHA, time.Now().UTC()))
	_, e := Run(context.Background(), c)
	if SafeCode(e) != "INPUT_IDENTITY_CHANGED" {
		t.Fatal("source hash was not checked", e)
	}
	// The sea is held to its own hash, and a policy that names it cannot run without it.
	profile := []byte("actual profile bytes")
	for path, raw := range map[string][]byte{c.Profile: profile, filepath.Join(dir, "water"): []byte("other")} {
		if e := os.WriteFile(path, raw, 0600); e != nil {
			t.Fatal(e)
		}
	}
	p.SourceSHA, p.ProfileSHA = digest.Hex([]byte("actual fixture bytes")), digest.Hex(profile)
	c.Policy = document(p)
	c.PolicySHA = digest.Hex(c.Policy)
	c.Approval = document(approval(p, c.PolicySHA, time.Now().UTC()))
	for water, code := range map[string]string{filepath.Join(dir, "water"): "INPUT_IDENTITY_CHANGED", "": "UNSAFE_INPUT"} {
		c.Water = water
		if _, e = Run(context.Background(), c); SafeCode(e) != code {
			t.Fatal("sea shapes were not checked", water, e)
		}
	}
	if _, e := os.Stat(c.Output); !os.IsNotExist(e) {
		t.Fatal("refusal created output")
	}
	c.Approval = []byte(`{}`)
	_, e = Run(context.Background(), c)
	if !errors.Is(e, ErrApproval) {
		t.Fatal("review did not precede effects", e)
	}
}

func TestWorkspaceQuotaAndMutablePathRefusals(t *testing.T) {
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	root, e := os.OpenRoot(dir)
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	fd, e := os.Open(dir)
	if e != nil {
		t.Fatal(e)
	}
	defer fd.Close()
	p := policy()
	p.DiskBytes, p.MaxFiles, p.ReserveBytes = 7, 1, 0
	if e := root.WriteFile("owned", []byte("1234567"), 0600); e != nil {
		t.Fatal(e)
	}
	if e := within(context.Background(), root, fd, p); e != nil {
		t.Fatal("exact quota", e)
	}
	p.DiskBytes = 6
	if SafeCode(within(context.Background(), root, fd, p)) != "JOB_DISK_QUOTA" {
		t.Fatal("byte quota")
	}
	p.DiskBytes = 100
	if e := root.WriteFile("extra", []byte("x"), 0600); e != nil {
		t.Fatal(e)
	}
	if SafeCode(within(context.Background(), root, fd, p)) != "JOB_DISK_QUOTA" {
		t.Fatal("file quota")
	}
	root.Remove("extra")
	if e := root.Symlink("owned", "link"); e != nil {
		t.Fatal(e)
	}
	if SafeCode(within(context.Background(), root, fd, p)) != "UNSAFE_WORKSPACE" {
		t.Fatal("workspace link")
	}
	f, _ := os.Open(filepath.Join(dir, "owned"))
	defer f.Close()
	if e := os.Rename(filepath.Join(dir, "owned"), filepath.Join(dir, "previous")); e != nil {
		t.Fatal(e)
	}
	os.WriteFile(filepath.Join(dir, "owned"), []byte("1234567"), 0600)
	if SafeCode(mountedIdentity(filepath.Join(dir, "owned"), f)) != "INPUT_IDENTITY_CHANGED" {
		t.Fatal("same bytes replaced the reviewed inode")
	}
	log := &limitedLog{limit: 3}
	if n, e := log.Write([]byte("123")); n != 3 || e != nil {
		t.Fatal("inclusive log cap")
	}
	if _, e := log.Write([]byte("4")); e == nil || !log.exceeded || len(log.data) != 3 {
		t.Fatal("log cap retained excess payload")
	}
}

func TestRejectionLedgerIsBoundedExactAndNeverImplicit(t *testing.T) {
	dir := t.TempDir()
	r, e := os.OpenRoot(dir)
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	p := policy()
	p.GeometryPolicy = "quarantine"
	if _, _, e := geometryRejections(r, p); e == nil {
		t.Fatal("missing quarantine ledger accepted")
	}
	valid := []byte("{\"schema_version\":2,\"feature_ref\":\"osm:way:9002\",\"cause\":\"UNSUPPORTED_DISPLAY_GEOMETRY\",\"rejected_layers\":[\"land\"],\"preserved_layers\":[]}\n")
	if e := r.WriteFile("geometry-rejections.ndjson", valid, 0600); e != nil {
		t.Fatal(e)
	}
	count, hash, e := geometryRejections(r, p)
	if e != nil || count != 1 || hash != digest.Hex(valid) {
		t.Fatal("exact ledger", count, hash, e)
	}
	p.GeometryPolicy = "reject"
	if _, _, e := geometryRejections(r, p); e == nil {
		t.Fatal("strict mode tolerated dropped geometry")
	}
	p.GeometryPolicy = "quarantine"
	partial := []byte("{\"schema_version\":2,\"feature_ref\":\"osm:way:9002\",\"cause\":\"UNSUPPORTED_DISPLAY_GEOMETRY\",\"rejected_layers\":[\"buildings\"],\"preserved_layers\":[\"boundaries\"]}\n")
	r.WriteFile("geometry-rejections.ndjson", partial, 0600)
	if count, hash, e := geometryRejections(r, p); e != nil || count != 1 || hash != digest.Hex(partial) {
		t.Fatal("explicit per-layer omission rejected", count, hash, e)
	}
	for _, change := range []struct{ before, after string }{
		{`"schema_version":2`, `"schema_version":3`},
		{`"schema_version":2`, `"schema_version":null`},
		{`["boundaries"]`, `null`},
		{`["boundaries"]`, `["buildings"]`},
		{`["boundaries"]`, `["private"]`},
		{`["buildings"]`, `[]`},
		{`["buildings"]`, `["roads"]`},
		{`["buildings"]`, `["water","buildings"]`},
		{`["buildings"]`, `["buildings","buildings"]`},
		{`"schema_version":2`, `"schema_version":2,"schema_version":2`},
		{`["boundaries"]}`, `["boundaries"],"admin_level":"4"}`},
	} {
		r.WriteFile("geometry-rejections.ndjson", []byte(strings.Replace(string(partial), change.before, change.after, 1)), 0600)
		if _, _, e := geometryRejections(r, p); e == nil {
			t.Fatal("ambiguous layer evidence accepted", change)
		}
	}
	r.WriteFile("geometry-rejections.ndjson", append(append([]byte{}, partial...), partial...), 0600)
	if _, _, e := geometryRejections(r, p); e == nil {
		t.Fatal("duplicate source omission accepted")
	}
	p.GeometryPolicy = "reject"
	r.WriteFile("geometry-rejections.ndjson", partial, 0600)
	if _, _, e := geometryRejections(r, p); e == nil {
		t.Fatal("strict mode tolerated partial omission")
	}
	p.GeometryPolicy = "quarantine"
	for _, bad := range [][]byte{bytes.Replace(valid, []byte("9002"), []byte("9223372036854775808"), 1), bytes.Replace(valid, []byte("UNSUPPORTED_DISPLAY_GEOMETRY"), []byte("raw-error-text"), 1), bytes.Replace(valid, []byte("\"schema_version\":2,"), nil, 1), []byte(strings.Repeat("x", 1025))} {
		r.WriteFile("geometry-rejections.ndjson", bad, 0600)
		if _, _, e := geometryRejections(r, p); e == nil {
			t.Fatal("invalid rejection ledger", string(bad[:min(20, len(bad))]))
		}
	}
}

func TestABuildThatLeavesOutMoreThanWasReviewedIsNotSealed(t *testing.T) {
	r, e := os.OpenRoot(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	r.WriteFile("basemap.mbtiles", []byte("SQLite format 3\x00 and tiles"), 0600)
	r.WriteFile("geometry-rejections.ndjson", []byte("{\"schema_version\":2,\"feature_ref\":\"osm:way:9002\",\"cause\":\"UNSUPPORTED_DISPLAY_GEOMETRY\",\"rejected_layers\":[\"land\"],\"preserved_layers\":[]}\n"), 0600)
	p := policy()
	p.GeometryPolicy = "quarantine"
	for reviewed, code := range map[int]string{0: "GEOMETRY_REJECTIONS_ABOVE_REVIEW", 1: ""} {
		p.MaxRejected = reviewed
		result, e := sealBasemap(context.Background(), r, p, Config{}, "run", time.Now(), 1)
		if code == "" && (e != nil || result.(*Result).RejectedGeometries != 1 || result.(*Result).WaterSHA != p.WaterSHA) || code != "" && SafeCode(e) != code {
			t.Fatal("reviewed number not applied", reviewed, result, e)
		}
	}
}
