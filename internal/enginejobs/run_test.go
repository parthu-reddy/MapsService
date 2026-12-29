package enginejobs

import (
	"bytes"
	"context"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"google.golang.org/protobuf/proto"
	"mapsservice.local/maps/internal/ingestion"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

const runRelease = "00000000-0000-4000-8000-000000000462"

// preparedInput is the folder that the import leaves for the builders, with two nodes and a way.
func preparedInput(t *testing.T) string {
	t.Helper()
	frame := func(kind string, m proto.Message) []byte {
		raw, _ := proto.Marshal(m)
		blob, _ := proto.Marshal(&pb.Blob{Data: &pb.Blob_Raw{Raw: raw}})
		head, _ := proto.Marshal(&pb.BlobHeader{Type: proto.String(kind), Datasize: proto.Int32(int32(len(blob)))})
		return append(append(binary.BigEndian.AppendUint32(nil, uint32(len(head))), head...), blob...)
	}
	texts := &pb.StringTable{S: []string{"", "highway", "service"}}
	raw := frame("OSMHeader", &pb.HeaderBlock{RequiredFeatures: []string{"OsmSchema-V0.6"}})
	raw = append(raw, frame("OSMData", &pb.PrimitiveBlock{Stringtable: texts, Primitivegroup: []*pb.PrimitiveGroup{{Nodes: []*pb.Node{
		{Id: proto.Int64(1), Lat: proto.Int64(120000000), Lon: proto.Int64(770000000)}, {Id: proto.Int64(2), Lat: proto.Int64(120000090), Lon: proto.Int64(770001000)}}}}})...)
	raw = append(raw, frame("OSMData", &pb.PrimitiveBlock{Stringtable: texts, Primitivegroup: []*pb.PrimitiveGroup{{Ways: []*pb.Way{
		{Id: proto.Int64(1), Keys: []uint32{1}, Vals: []uint32{2}, Refs: []int64{1, 1}}}}}})...)
	acquired, out := root(t), root(t)
	sha := digest.Hex(raw)
	uri := "data/originals/sha256/" + sha[:2] + "/" + sha + "/original"
	if e := os.MkdirAll(filepath.Join(acquired.Name(), filepath.Dir(uri)), 0700); e != nil {
		t.Fatal(e)
	}
	if e := acquired.WriteFile(uri, raw, 0400); e != nil {
		t.Fatal(e)
	}
	manifest, _ := json.Marshal(ingestion.Manifest{SchemaVersion: 1, SourceID: "synthetic-osm", RecordKind: "original", SHA256: sha, Bytes: int64(len(raw)), OriginalURI: uri, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"})
	budget, e := os.ReadFile("../../config/osm-regional-budget.json")
	if e != nil {
		t.Fatal(e)
	}
	if _, e = ingestion.PreparePBFStream(context.Background(), acquired, out, manifest, budget, runRelease, false, 0, nil); e != nil {
		t.Fatal(e)
	}
	return filepath.Join(out.Name(), runRelease)
}

// builders puts two small scripts in the place of the native programs, with the policy that names their hashes.
func builders(t *testing.T, build string) []byte {
	t.Helper()
	dir := t.TempDir()
	p := policy()
	for name, text := range map[string]string{
		"valhalla_build_config": "#!/bin/sh\necho '{\"mjolnir\":{},\"service_limits\":{\"status\":{}}}'\n",
		"valhalla_build_tiles":  "#!/bin/sh\n" + build + "\n",
	} {
		if e := os.WriteFile(filepath.Join(dir, name), []byte(text), 0700); e != nil {
			t.Fatal(e)
		}
		p.Binaries[name] = digest.Hex([]byte(text))
	}
	t.Setenv("PATH", dir+":/bin:/usr/bin")
	raw, _ := json.Marshal(p)
	return raw
}

const goodBuild = `mkdir -p tiles/0 && printf tile > tiles/0/a.gph`

func TestRunBuildsPausesResumesAndSeals(t *testing.T) {
	c := Config{Prepared: preparedInput(t), Output: root(t).Name(), Release: runRelease, Policy: builders(t, goodBuild), PauseAfterBuild: true}
	var stages []string
	c.Notify = func(stage string, attempt int) { stages = append(stages, fmt.Sprint(stage, attempt)) }
	got, e := Run(context.Background(), c)
	if e != nil || got != (Result{Status: "paused", Release: runRelease, Attempt: 1}) {
		t.Fatal(got, e)
	}
	if want := "input0 engine_identity0 checkpoint_verify0 configuration1 native_build1 native_execution1 build_verify1 build_checkpoint1"; strings.Join(stages, " ") != want {
		t.Fatal(stages)
	}
	c.Resume, c.PauseAfterBuild = true, false
	for range 2 { // the second run finds everything sealed and changes nothing
		if got, e = Run(context.Background(), c); e != nil || got.Status != "built" || got.Attempt != 1 || got.ProductionAdmitted {
			t.Fatal(got, e)
		}
	}
	raw, e := os.ReadFile(filepath.Join(c.Output, runRelease, "build.json"))
	if e != nil || digest.Hex(raw) != got.ManifestSHA {
		t.Fatal(e, "the result does not name the sealed manifest")
	}
	c.Resume = false
	_, e = Run(context.Background(), c)
	requireCode(t, e, "JOB_OUTPUT_CONFLICT")
	if e = os.WriteFile(filepath.Join(c.Output, runRelease, "attempt-001", "tiles", "0", "a.gph"), []byte("tilf"), 0600); e != nil {
		t.Fatal(e)
	}
	c.Resume = true
	_, e = Run(context.Background(), c)
	requireCode(t, e, "ENGINE_OUTPUT_CORRUPT")
	resolved, _ := filepath.EvalSymlinks(c.Output)
	if _, e = InspectCompleted(context.Background(), Config{Output: resolved, Release: runRelease, Policy: c.Policy}, got.ManifestSHA); e == nil {
		t.Fatal("a changed tile passed the inspection")
	}
}

func TestRunCountsAttemptsAndKeepsTheirFailure(t *testing.T) {
	c := Config{Prepared: preparedInput(t), Output: root(t).Name(), Release: runRelease, Policy: builders(t, "exit 3")}
	for attempt := range 5 {
		_, e := Run(context.Background(), c)
		want, code := "ENGINE_BUILD_FAILED", "ENGINE_BUILD_FAILED"
		if attempt == 4 {
			want, code = "ENGINE_RETRY_QUOTA", "ENGINE_RETRY_QUOTA"
		}
		requireCode(t, e, want)
		job, e := os.OpenRoot(filepath.Join(c.Output, runRelease))
		if e != nil {
			t.Fatal(e)
		}
		s, e := load(job)
		job.Close()
		if e != nil || s.Status != "failed" || s.Code != code || s.Attempt != min(attempt+1, 4) {
			t.Fatal(s, e)
		}
		c.Resume = true
	}
}

func TestRunRefusesBeforeItWrites(t *testing.T) {
	prepared, good := preparedInput(t), builders(t, goodBuild)
	for name, c := range map[string]struct {
		change func(*Config)
		code   string
	}{
		"release":      {func(c *Config) { c.Release = "x" }, "INVALID_ENGINE_ARGUMENT"},
		"other":        {func(c *Config) { c.Release = "00000000-0000-4000-8000-000000000463" }, "ENGINE_INPUT_MISMATCH"},
		"nested":       {func(c *Config) { c.Output = filepath.Join(c.Prepared, "out") }, "INVALID_ENGINE_ARGUMENT"},
		"policy":       {func(c *Config) { c.Policy = []byte(`{}`) }, "INVALID_ENGINE_POLICY"},
		"program":      {func(c *Config) { c.Policy = bytes.Replace(good, []byte(`"valhalla_build_tiles":"`), []byte(`"valhalla_build_tiles":"0`), 1)[:len(good)] }, "INVALID_ENGINE_POLICY"},
		"engine root":  {func(c *Config) { c.EngineRoot = "/x" }, "INVALID_ENGINE_ARGUMENT"},
		"runtime root": {func(c *Config) { c.RuntimeRoot = "/x" }, "INVALID_ENGINE_ARGUMENT"},
		"no job":       {func(c *Config) { c.Resume = true }, "JOB_NOT_FOUND"},
	} {
		t.Run(name, func(t *testing.T) {
			run := Config{Prepared: prepared, Output: root(t).Name(), Release: runRelease, Policy: good}
			c.change(&run)
			_, e := Run(context.Background(), run)
			requireCode(t, e, c.code)
			if entries, _ := os.ReadDir(run.Output); len(entries) > 1 {
				t.Fatal("left", entries)
			}
		})
	}
	out := root(t)
	if e := out.WriteFile("foreign", nil, 0600); e != nil {
		t.Fatal(e)
	}
	_, e := Run(context.Background(), Config{Prepared: prepared, Output: out.Name(), Release: runRelease, Policy: good})
	requireCode(t, e, "UNSAFE_JOB_WORKSPACE")
}
