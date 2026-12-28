package releases

import (
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/digest"
	"strings"
	"testing"
)

// Independent authored topology, rather than the production dependencies table.
var fixtureOrder = []struct {
	kind string
	deps []string
}{
	{"coverage_source", nil}, {"postal_source", nil}, {"map_source", nil}, {"search_source", nil},
	{"coverage", []string{"coverage_source"}}, {"postal", []string{"postal_source", "coverage"}},
	{"adjacency", []string{"postal", "coverage"}}, {"tile_schema", nil}, {"tiles", []string{"map_source", "tile_schema", "coverage"}},
	{"glyphs", nil}, {"sprite_png", nil}, {"sprite_json", []string{"sprite_png"}},
	{"style", []string{"tiles", "tile_schema", "glyphs", "sprite_json", "sprite_png"}}, {"profiles", nil},
	{"graph", []string{"map_source", "profiles", "coverage"}}, {"templates", nil}, {"metadata", []string{"templates"}},
	{"bindings", []string{"graph", "profiles", "metadata"}}, {"controls", []string{"graph", "profiles", "bindings"}},
	{"search", []string{"search_source", "coverage"}}, {"poi", []string{"search_source", "coverage"}},
}

func fixture(name string, skew int64) (Manifest, map[string]Artifact, map[string][]byte) {
	m := Manifest{1, name, map[string]Ref{}, skew, digest.Hex([]byte("explicit-reviewed-skew-policy"))}
	as := map[string]Artifact{}
	payloads := map[string][]byte{}
	for _, entry := range fixtureOrder {
		b := []byte("owned synthetic payload " + name + " " + entry.kind)
		a := Artifact{Version: 1, Kind: entry.kind, Release: name, PayloadSHA256: digest.Hex(b), Requires: map[string]Ref{}}
		for _, dep := range entry.deps {
			a.Requires[dep] = m.Components[dep]
		}
		switch entry.kind {
		case "coverage_source", "postal_source", "map_source":
			a.SourceTime = "2026-10-21T00:00:00Z"
		case "search_source":
			a.SourceTime = "2026-10-22T00:00:00Z"
		}
		raw, _ := json.Marshal(a)
		m.Components[entry.kind] = Ref{name, digest.Hex(raw)}
		as[entry.kind] = a
		payloads[entry.kind] = b
	}
	return m, as, payloads
}
func TestManifestStrictIndependentContract(t *testing.T) {
	m, as, _ := fixture("release-a", 86400)
	raw, _ := json.Marshal(m)
	if len(m.Components) != 21 || Compatible(m, as) != nil {
		t.Fatal("complete independently authored set")
	}
	if _, e := Decode(raw); e != nil {
		t.Fatal(e)
	}
	cases := [][]byte{[]byte(`{}`), append(append([]byte{}, raw...), []byte(` {}`)...), []byte(strings.Replace(string(raw), `"version":1`, `"version":1,"version":1`, 1)), []byte(strings.Replace(string(raw), `"version":1`, `"version":1,"unknown":true`, 1)), []byte(strings.Repeat("[", 12) + strings.Repeat("]", 12)), []byte(strings.Replace(string(raw), `"version":1`, `"version":null`, 1))}
	for i, b := range cases {
		if _, e := Decode(b); e == nil {
			t.Fatalf("strict case %d accepted", i)
		}
	}
	for _, name := range []string{"coverage", "adjacency", "graph", "profiles", "bindings", "controls", "style", "glyphs", "metadata", "templates", "search", "poi"} {
		copyM, _, _ := fixture("release-a", 86400)
		delete(copyM.Components, name)
		if copyM.Validate() == nil {
			t.Fatal("missing", name)
		}
	}
	for _, v := range []int64{-1, 604801} {
		m.MaxSourceSkewSeconds = v
		if m.Validate() == nil {
			t.Fatal("unbounded policy", v)
		}
	}
	for _, v := range []int64{0, 604799, 604800} {
		m.MaxSourceSkewSeconds = v
		if m.Validate() != nil {
			t.Fatal("policy boundary", v)
		}
	}
}
func TestAllMandatoryEdgesUseExactDescriptor(t *testing.T) {
	for _, entry := range fixtureOrder {
		for _, dep := range entry.deps {
			t.Run(entry.kind+"-"+dep, func(t *testing.T) {
				m, as, _ := fixture("release-a", 86400)
				r := m.Components[dep]
				r.SHA256 = digest.Hex([]byte("other-version"))
				m.Components[dep] = r
				if !errors.Is(Compatible(m, as), ErrCompatibility) {
					t.Fatal("mixed version accepted")
				}
			})
		}
	}
	m, as, _ := fixture("release-a", 86400)
	m.Components["extraneous"] = m.Components["style"]
	if Compatible(m, as) == nil {
		t.Fatal("unknown component")
	}
}
func TestSkewBoundariesAndDescriptorSafety(t *testing.T) {
	for _, n := range []int64{86399, 86400, 86401} {
		m, as, _ := fixture("release-a", n)
		e := Compatible(m, as)
		if (e == nil) != (n >= 86400) {
			t.Fatal("independent one-day boundary", n, e)
		}
	}
	for _, raw := range []string{`{"version":1,"kind":"graph","release":"a","payload_sha256":"` + strings.Repeat("a", 64) + `","requires":null}`, `{"version":1,"kind":"invented"}`, `{"version":1,"version":1}`} {
		if _, e := DecodeArtifact([]byte(raw)); e == nil {
			t.Fatal("unsafe descriptor accepted")
		}
	}
	a := Artifact{Version: 1, Kind: "map_source", Release: "a", PayloadSHA256: strings.Repeat("a", 64), SourceTime: "2026-10-21T01:00:00+01:00", Requires: map[string]Ref{}}
	raw, _ := json.Marshal(a)
	if _, e := DecodeArtifact(raw); e == nil {
		t.Fatal("non UTC source time")
	}
	a.SourceTime = "2026-10-21T00:00:00+00:00"
	raw, _ = json.Marshal(a)
	if _, e := DecodeArtifact(raw); e != nil {
		t.Fatal("explicit UTC offset must be independent of host timezone", e)
	}
}
