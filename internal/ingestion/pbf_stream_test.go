package ingestion

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"strings"
	"testing"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

const streamRelease = "00000000-0000-4000-8000-000000000440"

func streamBudget(t testing.TB) RegionalBudget {
	t.Helper()
	raw, e := os.ReadFile("../../config/osm-regional-budget.json")
	if e != nil {
		t.Fatal(e)
	}
	b, e := LoadRegionalBudget(raw)
	if e != nil {
		t.Fatal(e)
	}
	return b
}
func budgetBytes(b RegionalBudget) []byte { raw, _ := json.Marshal(b); return raw }
func streamFixture(t *testing.T, mutate func([]*pb.PrimitiveBlock)) []byte {
	t.Helper()
	b := pbfPrimitive()
	nodes := proto.Clone(b).(*pb.PrimitiveBlock)
	nodes.Primitivegroup[0].Ways = nil
	ways := proto.Clone(b).(*pb.PrimitiveBlock)
	ways.Primitivegroup[0].Nodes = nil
	rels := &pb.PrimitiveBlock{Stringtable: &pb.StringTable{S: []string{"", "from", "via", "to"}}, Primitivegroup: []*pb.PrimitiveGroup{{Relations: []*pb.Relation{
		{Id: proto.Int64(1), Memids: []int64{1, 1}, RolesSid: []int32{0, 0}, Types: []pb.Relation_MemberType{pb.Relation_WAY, pb.Relation_RELATION}},
		{Id: proto.Int64(2), Memids: []int64{1, 0}, RolesSid: []int32{0, 0}, Types: []pb.Relation_MemberType{pb.Relation_RELATION, pb.Relation_NODE}},
	}}}}
	blocks := []*pb.PrimitiveBlock{nodes, ways, rels}
	if mutate != nil {
		mutate(blocks)
	}
	raw := pbfHeader(t)
	for _, b := range blocks {
		raw = append(raw, pbfFrame(t, "OSMData", b, true)...)
	}
	return raw
}
func streamOutput(t *testing.T) *os.Root {
	t.Helper()
	r, e := os.OpenRoot(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { r.Close() })
	return r
}
func expectStreamCode(t *testing.T, err error, code string) {
	t.Helper()
	i, ok := err.(*Issue)
	if !ok || i.Code != code {
		t.Fatalf("want %s got %v", code, err)
	}
}

func TestPBFStreamDiskReferencesAndDurableResume(t *testing.T) {
	raw := streamFixture(t, nil)
	root, m, _ := osmFixture(t, string(raw))
	out := streamOutput(t)
	budget := budgetBytes(streamBudget(t))
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	got, e := PreparePBFStream(ctx, root, out, m, budget, streamRelease, false, 0, func(stage string, n int64) {
		if stage == "checkpoint" && n == 2 {
			_, e := PreparePBFStream(context.Background(), root, out, m, budget, streamRelease, true, 0, nil)
			expectStreamCode(t, e, "WORKER_BUSY")
			cancel()
		}
	})
	if got != nil {
		t.Fatal(got)
	}
	expectStreamCode(t, e, "CANCELLED")
	// Simulate an uncommitted append left by a killed worker. Only verified
	// scratch tails are discarded; committed prefixes must remain exact.
	f, e := out.OpenFile(streamRelease+"/node.ids", os.O_WRONLY|os.O_APPEND, 0600)
	if e != nil {
		t.Fatal(e)
	}
	_, _ = f.Write([]byte("uncommitted"))
	f.Close()
	got, e = PreparePBFStream(context.Background(), root, out, m, budget, streamRelease, true, 0, nil)
	if e != nil || got.Status != "prepared" || got.Elements != 5 || got.References != 6 || got.Blocks != 4 || got.ProductionAdmitted {
		t.Fatalf("%+v %v", got, e)
	}
	stored, _ := out.ReadFile(streamRelease + "/source.osm.pbf")
	if !bytes.Equal(stored, raw) {
		t.Fatal("source changed")
	}
	var build struct {
		Complete   bool              `json:"reference_complete"`
		Admitted   bool              `json:"production_admitted"`
		Artifacts  map[string]string `json:"artifacts_sha256"`
		Roles      map[string]string `json:"input_roles"`
		Projection string            `json:"owned_feature_projection"`
	}
	final, _ := out.ReadFile(streamRelease + "/build-inputs.json")
	if json.Unmarshal(final, &build) != nil || !build.Complete || build.Admitted || build.Projection != "not_generated" || build.Roles["native_search_import"] != "source.osm.pbf" {
		t.Fatal("untruthful build manifest")
	}
	for name, sha := range build.Artifacts {
		raw, e := out.ReadFile(streamRelease + "/" + name)
		if e != nil || digest.Hex(raw) != sha {
			t.Fatal("artifact hash", name)
		}
	}
	// Completed retries reconcile, and never replace a completed artifact.
	beforeInfo, e := out.Stat(streamRelease + "/node.ids")
	if e != nil {
		t.Fatal(e)
	}
	if _, e = PreparePBFStream(context.Background(), root, out, m, budget, streamRelease, true, 0, nil); e != nil {
		t.Fatal(e)
	}
	afterInfo, e := out.Stat(streamRelease + "/node.ids")
	if e != nil || !beforeInfo.ModTime().Equal(afterInfo.ModTime()) {
		t.Fatal("completed index modified")
	}
	after, _ := out.ReadFile(streamRelease + "/build-inputs.json")
	if !bytes.Equal(final, after) {
		t.Fatal("completed output replaced")
	}
	_, e = PreparePBFStream(context.Background(), root, out, m, budget, streamRelease, false, 0, nil)
	expectStreamCode(t, e, "ARTIFACT_CONFLICT")
}

func TestPBFStreamRefusalsAndPinnedCheckpoint(t *testing.T) {
	for _, tc := range []struct {
		name, code string
		mutate     func([]*pb.PrimitiveBlock)
	}{
		{"missing-forward-relation", "OSM_MISSING_REFERENCE", func(b []*pb.PrimitiveBlock) { b[2].Primitivegroup[0].Relations[0].Memids[1] = 99 }},
		{"missing-node", "OSM_MISSING_REFERENCE", func(b []*pb.PrimitiveBlock) { b[1].Primitivegroup[0].Ways[0].Refs[1] = 90 }},
		{"unordered", "OSM_SORT_ORDER_REQUIRED", func(b []*pb.PrimitiveBlock) { b[0].Primitivegroup[0].Nodes[1].Id = proto.Int64(1) }},
		{"coordinate", "INVALID_COORDINATE", func(b []*pb.PrimitiveBlock) { b[0].Primitivegroup[0].Nodes[0].Lat = proto.Int64(910000000) }},
		{"tags", "INVALID_OSM_TAG", func(b []*pb.PrimitiveBlock) { b[1].Primitivegroup[0].Ways[0].Keys = []uint32{1, 1} }},
	} {
		t.Run(tc.name, func(t *testing.T) {
			raw := streamFixture(t, tc.mutate)
			root, m, _ := osmFixture(t, string(raw))
			out := streamOutput(t)
			_, e := PreparePBFStream(context.Background(), root, out, m, budgetBytes(streamBudget(t)), streamRelease, false, 0, nil)
			expectStreamCode(t, e, tc.code)
			if _, e = out.Stat(streamRelease + "/build-inputs.json"); !os.IsNotExist(e) {
				t.Fatal("failure completed")
			}
		})
	}
	for _, fault := range []string{"manifest", "policy", "checkpoint", "counter", "prefix", "snapshot", "foreign", "symlink", "source"} {
		t.Run(fault, func(t *testing.T) {
			raw := streamFixture(t, nil)
			root, m, _ := osmFixture(t, string(raw))
			out := streamOutput(t)
			b := streamBudget(t)
			budget := budgetBytes(b)
			if _, e := PreparePBFStream(context.Background(), root, out, m, budget, streamRelease, false, 2, nil); e != nil {
				t.Fatal(e)
			}
			want := "CHECKPOINT_CORRUPT"
			switch fault {
			case "manifest":
				m = bytes.Replace(m, []byte(`"synthetic":true`), []byte(`"synthetic":false`), 1)
				want = "CHECKPOINT_MISMATCH"
			case "policy":
				b.TimeoutSeconds--
				budget = budgetBytes(b)
				want = "CHECKPOINT_MISMATCH"
			case "checkpoint":
				_ = out.WriteFile(streamRelease+"/checkpoint.json", []byte(`{"sha256":"bad"}`), 0600)
				want = "CHECKPOINT_MISMATCH"
			case "counter":
				name := streamRelease + "/checkpoint.json"
				state, _ := out.ReadFile(name)
				edited := bytes.Replace(state, []byte(`"last_id":2`), []byte(`"last_id":1`), 1)
				if bytes.Equal(state, edited) {
					t.Fatal("no counter to edit", string(state))
				}
				_ = out.WriteFile(name, edited, 0600)
				want = "CHECKPOINT_MISMATCH"
			case "prefix":
				_ = out.WriteFile(streamRelease+"/node.ids", make([]byte, 16), 0600)
			case "snapshot":
				_ = out.WriteFile(streamRelease+"/source.osm.pbf", bytes.Repeat([]byte{0}, len(raw)), 0600)
			case "foreign":
				_ = out.WriteFile(streamRelease+"/foreign", []byte("retain me"), 0600)
				want = "ARTIFACT_CONFLICT"
			case "symlink":
				_ = out.Remove(streamRelease + "/node.ids")
				_ = out.Symlink("way.ids", streamRelease+"/node.ids")
				want = "ARTIFACT_CONFLICT"
			case "source":
				var manifest Manifest
				_ = json.Unmarshal(m, &manifest)
				if e := root.Chmod(manifest.OriginalURI, 0600); e != nil {
					t.Fatal(e)
				}
				f, e := root.OpenFile(manifest.OriginalURI, os.O_WRONLY, 0600)
				if e != nil {
					t.Fatal(e)
				}
				_, _ = f.WriteAt([]byte{0xff}, 0)
				f.Close()
				want = "HASH_MISMATCH"
			}
			before, _ := out.ReadFile(streamRelease + "/node.ids")
			_, e := PreparePBFStream(context.Background(), root, out, m, budget, streamRelease, true, 0, nil)
			expectStreamCode(t, e, want)
			after, _ := out.ReadFile(streamRelease + "/node.ids")
			if !bytes.Equal(before, after) {
				t.Fatal("refusal changed spool")
			}
		})
	}
}

func TestPBFStreamRegionalBudgetBoundaries(t *testing.T) {
	raw := streamFixture(t, nil)
	root, m, _ := osmFixture(t, string(raw))
	base := streamBudget(t)
	for _, tc := range []struct {
		name  string
		limit int64
		set   func(*RegionalBudget, int64)
	}{
		{"source", int64(len(raw)), func(b *RegionalBudget, n int64) { b.SourceBytes = n }},
		{"elements", 5, func(b *RegionalBudget, n int64) { b.Elements = n }},
		{"references", 6, func(b *RegionalBudget, n int64) { b.References = n }},
		{"disk", int64(len(raw)) + streamReserve + 5*8 + 6*9, func(b *RegionalBudget, n int64) { b.DiskBytes = n }},
	} {
		for _, delta := range []int64{-1, 0, 1} {
			t.Run(tc.name+string(rune('b'+delta)), func(t *testing.T) {
				b := base
				tc.set(&b, tc.limit+delta)
				out := streamOutput(t)
				_, e := PreparePBFStream(context.Background(), root, out, m, budgetBytes(b), streamRelease, false, 0, nil)
				if (e == nil) != (delta >= 0) {
					t.Fatalf("limit %s delta %d: %v", tc.name, delta, e)
				}
			})
		}
	}
	for _, name := range []string{"expanded", "blob", "block"} {
		t.Run(name, func(t *testing.T) {
			b := base
			switch name {
			case "expanded":
				b.ExpandedBytes = 1
			case "blob":
				b.BlobBytes = 1
			case "block":
				b.BlockElements = 1
			}
			_, e := PreparePBFStream(context.Background(), root, streamOutput(t), m, budgetBytes(b), streamRelease, false, 0, nil)
			if e == nil {
				t.Fatal("budget ignored")
			}
		})
	}
	b := base
	b.SourceBytes = 2 << 30
	if _, e := LoadRegionalBudget(budgetBytes(b)); e == nil {
		t.Fatal("national policy accepted")
	}
	if _, e := LoadRegionalBudget([]byte(strings.Replace(string(budgetBytes(base)), `"version":`, `"unknown":1,"version":`, 1))); e == nil {
		t.Fatal("unknown policy accepted")
	}
}

// A file that grew past its limit is refused; one at the limit is copied whole.
func TestPBFStreamCopyRefusesMoreThanItsLimit(t *testing.T) {
	for _, c := range []struct {
		size int
		code string
	}{{4, ""}, {5, "REGIONAL_BUDGET_EXCEEDED"}} {
		var out bytes.Buffer
		n, sha, err := streamCopy(context.Background(), &out, bytes.NewReader(make([]byte, c.size)), 4)
		if c.code != "" {
			expectStreamCode(t, err, c.code)
		} else if err != nil || n != 4 || sha != digest.Hex(make([]byte, 4)) || out.Len() != 4 {
			t.Fatal(n, sha, err)
		}
	}
}
