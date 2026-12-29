package ingestion

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"os"
	"reflect"
	"testing"

	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

func projectionFixture(t *testing.T, mutate func([]*pb.PrimitiveBlock)) (*os.Root, *os.Root, []byte, []byte, []byte) {
	t.Helper()
	raw := streamFixture(t, mutate)
	acquisition, m, c := osmFixture(t, string(raw))
	out := streamOutput(t)
	budget := budgetBytes(streamBudget(t))
	if _, e := PreparePBFStream(context.Background(), acquisition, out, m, budget, streamRelease, false, 0, nil); e != nil {
		t.Fatal(e)
	}
	prepared, e := out.OpenRoot(streamRelease)
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { prepared.Close() })
	return acquisition, prepared, m, c, raw
}
func readProjection(t *testing.T, out *os.Root) []OSMPublicFeature {
	t.Helper()
	f, e := out.Open(streamRelease + "/features.ndjson")
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	var result []OSMPublicFeature
	s := bufio.NewScanner(f)
	s.Buffer(make([]byte, 4096), 4<<20)
	for s.Scan() {
		var feature OSMPublicFeature
		if e = json.Unmarshal(s.Bytes(), &feature); e != nil {
			t.Fatal(e)
		}
		result = append(result, feature)
	}
	if e = s.Err(); e != nil {
		t.Fatal(e)
	}
	return result
}
func TestPBFProjectionGeometryPolicyAndResume(t *testing.T) {
	acquisition, prepared, m, c, _ := projectionFixture(t, func(b []*pb.PrimitiveBlock) {
		nodes := b[0]
		nodes.Stringtable.S = append(nodes.Stringtable.S, "amenity", "cafe", "name:kn", "addr:city", "ಬೆಂಗಳೂರು")
		nodes.Primitivegroup[0].Nodes[0].Keys = []uint32{3, 5, 7, 8}
		nodes.Primitivegroup[0].Nodes[0].Vals = []uint32{4, 6, 9, 9}
		b[2].Stringtable.S = append(b[2].Stringtable.S, "name", "ಸಂಬಂಧ")
		b[2].Primitivegroup[0].Relations[0].Keys = []uint32{4}
		b[2].Primitivegroup[0].Relations[0].Vals = []uint32{5}
	})
	out := streamOutput(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	_, e := ProjectPBFStream(ctx, prepared, out, c, streamRelease, false, 0, func(stage string, _ int64) {
		if stage == "features_checkpoint" {
			_, busy := ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, true, 0, nil)
			expectStreamCode(t, busy, "WORKER_BUSY")
			cancel()
		}
	})
	expectStreamCode(t, e, "CANCELLED")
	// Tail from an uncommitted feature block is removed only after all hashes pass.
	f, e := out.OpenFile(streamRelease+"/features.ndjson", os.O_APPEND|os.O_WRONLY, 0600)
	if e != nil {
		t.Fatal(e)
	}
	_, _ = f.Write([]byte("scratch"))
	f.Close()
	r, e := ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, true, 0, nil)
	if e != nil || r.Status != "projected" || r.Nodes != 2 || r.Features != 3 || r.ProductionAdmitted {
		t.Fatalf("%+v %v", r, e)
	}
	features := readProjection(t, out)
	if features[0].ID != "osm:node:1" || features[0].Name == nil || *features[0].Name != "ಪರೀಕ್ಷೆ" || features[0].Category == nil || *features[0].Category != "amenity:cafe" || !features[0].POI || features[0].Address["addr:city"] != "ಬೆಂಗಳೂರು" || features[0].Names["name:kn"] != "ಬೆಂಗಳೂರು" || string(features[0].Geometry) != `{"coordinates":[77,12],"type":"Point"}` {
		t.Fatal("independent point/tag oracle", features[0])
	}
	if features[1].ID != "osm:way:1" || string(features[1].Geometry) != `{"coordinates":[[77,12],[77.0001,12.000009]],"type":"LineString"}` {
		t.Fatal("independent ordered coordinate oracle", string(features[1].Geometry))
	}
	if features[2].ID != "osm:relation:1" || features[2].GeometryStatus != "unsupported_relation" || string(features[2].Geometry) != "null" {
		t.Fatal("relation identity/geometry")
	}
	small, e := ValidateOSMPBF(context.Background(), acquisition, m, c)
	if e != nil {
		t.Fatal(e)
	}
	if len(small.Public) != len(features) {
		t.Fatal("small adapter feature count drift")
	}
	wantByID := map[string]OSMPublicFeature{}
	for _, f := range small.Public {
		wantByID[f.ID] = f
	}
	for _, f := range features {
		if !reflect.DeepEqual(wantByID[f.ID], f) {
			t.Fatal("small adapter drift", f.ID)
		}
	}
	before, _ := out.ReadFile(streamRelease + "/projection.json")
	info, _ := out.Stat(streamRelease + "/features.ndjson")
	if _, e = ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, true, 0, nil); e != nil {
		t.Fatal(e)
	}
	after, _ := out.ReadFile(streamRelease + "/projection.json")
	afterInfo, _ := out.Stat(streamRelease + "/features.ndjson")
	if !bytes.Equal(before, after) || !info.ModTime().Equal(afterInfo.ModTime()) {
		t.Fatal("completed output changed")
	}
	fresh := streamOutput(t)
	if _, e = ProjectPBFStream(context.Background(), prepared, fresh, c, streamRelease, false, 0, nil); e != nil {
		t.Fatal(e)
	}
	clean, _ := fresh.ReadFile(streamRelease + "/features.ndjson")
	resumed, _ := out.ReadFile(streamRelease + "/features.ndjson")
	if !bytes.Equal(clean, resumed) {
		t.Fatal("resume drift")
	}
	for _, n := range projectionNames {
		raw, _ := out.ReadFile(streamRelease + "/" + n)
		var final struct {
			Artifacts map[string]streamFile `json:"artifacts"`
		}
		_ = json.Unmarshal(before, &final)
		if final.Artifacts[n].SHA != digest.Hex(raw) || final.Artifacts[n].Bytes != int64(len(raw)) {
			t.Fatal("final artifact closure")
		}
	}
}
func TestPBFProjectionPinnedInputAndAtomicRefusals(t *testing.T) {
	for _, fault := range []string{"config", "prepared-source", "prepared-index", "prefix", "coordinate-prefix", "checkpoint", "foreign", "symlink", "completed-tail"} {
		t.Run(fault, func(t *testing.T) {
			_, prepared, _, c, _ := projectionFixture(t, nil)
			out := streamOutput(t)
			limit := int64(2)
			if fault == "prefix" {
				limit = 7
			}
			if fault == "completed-tail" {
				limit = 0
			}
			if _, e := ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, false, limit, nil); e != nil {
				t.Fatal(e)
			}
			want := "CHECKPOINT_CORRUPT"
			switch fault {
			case "config":
				c = append(c, ' ')
				want = "CHECKPOINT_MISMATCH"
			case "prepared-source":
				_ = prepared.WriteFile("source.osm.pbf", []byte("corrupt"), 0600)
			case "prepared-index":
				_ = prepared.WriteFile("node.ids", make([]byte, 16), 0600)
			case "prefix", "coordinate-prefix":
				n := "features.ndjson"
				if fault == "coordinate-prefix" {
					n = "node-coordinates.bin"
				}
				_ = out.WriteFile(streamRelease+"/"+n, []byte("corrupt"), 0600)
			case "checkpoint":
				_ = out.WriteFile(streamRelease+"/checkpoint.json", []byte(`{}`), 0600)
				want = "CHECKPOINT_MISMATCH"
			case "foreign":
				_ = out.WriteFile(streamRelease+"/foreign", []byte("keep"), 0600)
				want = "ARTIFACT_CONFLICT"
			case "symlink":
				_ = out.Remove(streamRelease + "/node-coordinates.bin")
				_ = out.Symlink("features.ndjson", streamRelease+"/node-coordinates.bin")
				want = "ARTIFACT_CONFLICT"
			case "completed-tail":
				f, e := out.OpenFile(streamRelease+"/features.ndjson", os.O_APPEND|os.O_WRONLY, 0600)
				if e != nil {
					t.Fatal(e)
				}
				_, _ = f.Write([]byte("tail"))
				f.Close()
			}
			before, _ := out.ReadFile(streamRelease + "/features.ndjson")
			_, e := ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, true, 0, nil)

			expectStreamCode(t, e, want)
			after, _ := out.ReadFile(streamRelease + "/features.ndjson")
			if !bytes.Equal(before, after) {
				t.Fatal("refusal modified output")
			}
		})
	}
}
func TestPBFProjectionLateInputChangeAndReadOnlyBoundary(t *testing.T) {
	_, prepared, _, c, _ := projectionFixture(t, nil)
	_, e := ProjectPBFStream(context.Background(), prepared, prepared, c, streamRelease, false, 0, nil)
	expectStreamCode(t, e, "ARTIFACT_CONFLICT")
	if _, e = prepared.Stat(streamRelease); !os.IsNotExist(e) {
		t.Fatal("output modified prepared bundle")
	}
	out := streamOutput(t)
	lastStage := ""
	_, e = ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, false, 0, func(stage string, _ int64) {
		lastStage = stage
		if stage == "features_checkpoint" {
			_ = prepared.WriteFile("node.ids", make([]byte, 16), 0600)
		}
	})
	expectStreamCode(t, e, "CHECKPOINT_CORRUPT")
	if lastStage != "completion_verify" {
		t.Fatal("integrity refusal stage", lastStage)
	}
	if _, e = out.Stat(streamRelease + "/projection.json"); !os.IsNotExist(e) {
		t.Fatal("late input drift completed")
	}
	// Another valid preparation in the same place is not the one that was read.
	_, prepared, _, c, _ = projectionFixture(t, nil)
	out = streamOutput(t)
	_, e = ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, false, 0, func(stage string, _ int64) {
		if stage == "features_checkpoint" {
			raw, _ := prepared.ReadFile("build-inputs.json")
			_ = prepared.WriteFile("build-inputs.json", append(raw, '\n'), 0600)
		}
	})
	expectStreamCode(t, e, "PREPARATION_MISMATCH")
	_, prepared, _, c, _ = projectionFixture(t, nil)
	out = streamOutput(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	_, e = ProjectPBFStream(ctx, prepared, out, c, streamRelease, false, 0, func(stage string, _ int64) {
		if stage == "publish" {
			cancel()
		}
	})
	expectStreamCode(t, e, "CANCELLED")
	if _, e = out.Stat(streamRelease + "/projection.json"); !os.IsNotExist(e) {
		t.Fatal("canceled completion published")
	}
}

func TestPBFProjectionAreaAndCombinedDiskBudget(t *testing.T) {
	// A valid prepared source can still have an invalid public area: preparation
	// deliberately owns references, while projection owns the area policy.
	_, prepared, _, c, _ := projectionFixture(t, func(b []*pb.PrimitiveBlock) {
		b[1].Stringtable.S = append(b[1].Stringtable.S, "building", "yes")
		b[1].Primitivegroup[0].Ways[0].Keys = []uint32{5}
		b[1].Primitivegroup[0].Ways[0].Vals = []uint32{6}
	})
	out := streamOutput(t)
	_, e := ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, false, 0, nil)
	expectStreamCode(t, e, "INVALID_OSM_AREA")
	if _, e = out.Stat(streamRelease + "/projection.json"); !os.IsNotExist(e) {
		t.Fatal("invalid area completed")
	}
	_, prepared, _, c, _ = projectionFixture(t, func(b []*pb.PrimitiveBlock) {
		b[1].Stringtable.S = append(b[1].Stringtable.S, "building", "yes")
		w := b[1].Primitivegroup[0].Ways[0]
		w.Keys = []uint32{5}
		w.Vals = []uint32{6}
		w.Refs = []int64{1, 1, -1, 0}
	})
	out = streamOutput(t)
	r, e := ProjectPBFStream(context.Background(), prepared, out, c, streamRelease, false, 0, nil)
	if e != nil {
		t.Fatal(e)
	}
	got := readProjection(t, out)
	if string(got[0].Geometry) != `{"coordinates":[[[77,12],[77.0001,12.000009],[77,12],[77,12]]],"type":"Polygon"}` {
		t.Fatal("polygon order")
	}
	// Rebuild the immutable preparation under each exact disk bound, then project.
	for _, delta := range []int64{-1, 0, 1} {
		t.Run(string(rune('b'+delta)), func(t *testing.T) {
			raw := streamFixture(t, func(b []*pb.PrimitiveBlock) {
				b[1].Stringtable.S = append(b[1].Stringtable.S, "building", "yes")
				w := b[1].Primitivegroup[0].Ways[0]
				w.Keys = []uint32{5}
				w.Vals = []uint32{6}
				w.Refs = []int64{1, 1, -1, 0}
			})
			acq, m, c := osmFixture(t, string(raw))
			b := streamBudget(t)
			b.DiskBytes = r.DiskBytes + delta
			// The config's budget JSON length itself contributes to accounting. Use
			// compact JSON in the baseline too, and correct its exact length delta.
			old, _ := prepared.ReadFile("budget.json")
			b.DiskBytes += int64(len(budgetBytes(b)) - len(old))
			prepOut := streamOutput(t)
			if _, e := PreparePBFStream(context.Background(), acq, prepOut, m, budgetBytes(b), streamRelease, false, 0, nil); e != nil {
				t.Fatal(e)
			}
			p, e := prepOut.OpenRoot(streamRelease)
			if e != nil {
				t.Fatal(e)
			}
			defer p.Close()
			_, e = ProjectPBFStream(context.Background(), p, streamOutput(t), c, streamRelease, false, 0, nil)
			if delta < 0 {
				expectStreamCode(t, e, "REGIONAL_BUDGET_EXCEEDED")
			} else if e != nil {
				t.Fatal(e)
			}
		})
	}
}
