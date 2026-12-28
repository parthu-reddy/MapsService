package ingestion

import (
	"context"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"testing"
)

func TestRegionalNativeBuildConsumerReadOnlyClosure(t *testing.T) {
	ctx := context.Background()
	source := streamFixture(t, nil)
	acquired, manifest, _ := osmFixture(t, string(source))
	out := streamOutput(t)
	_, e := PreparePBFStream(ctx, acquired, out, manifest, budgetBytes(streamBudget(t)), streamRelease, false, 0, nil)
	if e != nil {
		t.Fatal(e)
	}
	r, e := out.OpenRoot(streamRelease)
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	before, _ := r.Stat("source.osm.pbf")
	got, e := OpenRegionalBuildInput(ctx, r)
	if e != nil {
		t.Fatal(e)
	}
	if got.Release != streamRelease || got.SourceSHA != digest.Hex(source) || got.Elements != 5 || got.Bytes != int64(len(source)) {
		t.Fatalf("%+v", got)
	}
	if _, e = got.File.Write([]byte("no write")); e == nil {
		t.Fatal("consumer opened input writable")
	}
	got.File.Close()
	after, _ := r.Stat("source.osm.pbf")
	if !before.ModTime().Equal(after.ModTime()) {
		t.Fatal("input mutated")
	}
	f, e := r.OpenFile("node.ids", os.O_WRONLY, 0600)
	if e != nil {
		t.Fatal(e)
	}
	_, _ = f.WriteAt([]byte("corrupt!"), 0)
	f.Close()
	_, e = OpenRegionalBuildInput(ctx, r)
	expectStreamCode(t, e, "CHECKPOINT_CORRUPT")
}
