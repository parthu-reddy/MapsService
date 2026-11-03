package releases

import (
	"bytes"
	"encoding/json"
	"sync"
	"sync/atomic"
	"testing"
)

func TestParsedMetadataBoundsEvictionRejectsInvalidAndIsolatesMaps(t *testing.T) {
	cache := parsedCache[Manifest]{limit: 2}
	var calls int
	parse := func(raw []byte) (Manifest, error) { calls++; return decodeManifest(raw) }
	m, _, _ := fixture("memo-a", 86400)
	raw, _ := json.Marshal(m)
	first, e := cache.decode(raw, parse, cloneManifest)
	if e != nil {
		t.Fatal(e)
	}
	first.Components["graph"] = Ref{Release: "mutated"}
	second, e := cache.decode(raw, parse, cloneManifest)
	if e != nil || calls != 1 || second.Components["graph"] != m.Components["graph"] {
		t.Fatal("memo skipped clone or repeated parse", calls, e)
	}
	for _, name := range []string{"memo-b", "memo-c"} {
		v, _, _ := fixture(name, 86400)
		b, _ := json.Marshal(v)
		if _, e = cache.decode(b, parse, cloneManifest); e != nil {
			t.Fatal(e)
		}
	}
	if len(cache.values) != 2 || len(cache.order) != 2 {
		t.Fatal("memo unbounded")
	}
	if _, e = cache.decode(raw, parse, cloneManifest); e != nil || calls != 4 {
		t.Fatal("bounded eviction did not reparse", calls, e)
	}
	bad := append([]byte(`{"version":1,`), raw[1:]...)
	for range 2 {
		if _, e = cache.decode(bad, parse, cloneManifest); e == nil {
			t.Fatal("invalid warmed syntax accepted")
		}
	}
	if calls != 6 || len(cache.values) != 2 {
		t.Fatal("invalid parse retained", calls)
	}
	if _, e = cache.decode(bytes.Repeat([]byte{' '}, MaxManifestBytes+1), parse, cloneManifest); e == nil || calls != 6 {
		t.Fatal("size boundary changed")
	}
}
func TestParsedArtifactConcurrentCallersCannotMutateRetainedMetadata(t *testing.T) {
	_, artifacts, _ := fixture("memo-parallel", 86400)
	a := artifacts["graph"]
	raw, _ := json.Marshal(a)
	cache := parsedCache[Artifact]{limit: 2}
	var calls atomic.Int32
	parse := func(b []byte) (Artifact, error) { calls.Add(1); return decodeArtifact(b) }
	first, e := cache.decode(raw, parse, cloneArtifact)
	if e != nil {
		t.Fatal(e)
	}
	first.Requires["profiles"] = Ref{Release: "mutated"}
	var wg sync.WaitGroup
	for range 32 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			v, e := cache.decode(raw, parse, cloneArtifact)
			if e != nil || v.Requires["profiles"] != a.Requires["profiles"] {
				t.Error("shared mutation", e)
			}
			v.Requires["graph"] = Ref{Release: "private-copy"}
		}()
	}
	wg.Wait()
	if calls.Load() != 1 {
		t.Fatal("warm descriptor reparsed", calls.Load())
	}
	if _, e = DecodeArtifact(append([]byte(`{"unknown":true,`), raw[1:]...)); e == nil {
		t.Fatal("unknown field accepted on warm descriptor")
	}
}
