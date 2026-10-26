package ingestion

import (
	"context"
	"os"
	"testing"
)

func TestRegionalProjectionReadOnlyIntegrity(t *testing.T) {
	_, prepared, _, config, _ := projectionFixture(t, nil)
	dest := streamOutput(t)
	if _, e := ProjectPBFStream(context.Background(), prepared, dest, config, streamRelease, false, 0, nil); e != nil {
		t.Fatal(e)
	}
	projected, e := dest.OpenRoot(streamRelease)
	if e != nil {
		t.Fatal(e)
	}
	defer projected.Close()
	p, e := OpenRegionalProjection(context.Background(), prepared, projected, streamRelease)
	if e != nil {
		t.Fatal(e)
	}
	p.File.Close()
	if p.Features != 1 || p.SHA == "" || p.Bytes < 1 {
		t.Fatal("projection identity", p.Features)
	}
	if _, e = OpenRegionalProjection(context.Background(), prepared, projected, "00000000-0000-4000-8000-000000000999"); e == nil {
		t.Fatal("foreign release accepted")
	}
	before, _ := projected.ReadFile("features.ndjson")
	f, e := projected.OpenFile("features.ndjson", os.O_WRONLY|os.O_APPEND, 0600)
	if e != nil {
		t.Fatal(e)
	}
	_, _ = f.Write([]byte("\n"))
	f.Close()
	if _, e = OpenRegionalProjection(context.Background(), prepared, projected, streamRelease); e == nil {
		t.Fatal("corrupt feature accepted")
	}
	if e = projected.WriteFile("features.ndjson", before, 0600); e != nil {
		t.Fatal(e)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = OpenRegionalProjection(ctx, prepared, projected, streamRelease); e == nil {
		t.Fatal("canceled verification accepted")
	}
}
