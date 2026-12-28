package catalogue

import (
	"encoding/json"
	"fmt"
	"mapsservice.local/maps/internal/platform/digest"
	"strings"
	"testing"
)

func fixtureBundle(release string) Bundle {
	h := func(s string) string { return digest.Hex([]byte(s)) }
	return Bundle{Version: 1, Sources: []Source{{"base", release, "2026-10-22", "Fixture Licence", "Synthetic engineering fixture", "public", true}}, Layers: []Layer{{"roads", "base", "transportation", "vector", 0, 14, [4]float64{77, 12, 78, 13}, h("schema")}}, Style: Style{h(release + "style"), []string{"base"}, h(release + "glyphs"), h(release + "sprite-json"), h(release + "sprite-png")}}
}
func clone(b Bundle) Bundle {
	raw, _ := json.Marshal(b)
	var out Bundle
	_ = json.Unmarshal(raw, &out)
	return out
}
func TestBundleStrictSafeDescriptor(t *testing.T) {
	b := fixtureBundle("release-one")
	raw, e := canonical(b)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = Decode(raw); e != nil {
		t.Fatal(e)
	}
	for _, bad := range []string{string(raw) + "{}", strings.Replace(string(raw), `[77,12,78,13]`, `[77,12,78,13,99]`, 1), strings.Replace(string(raw), `[77,12,78,13]`, `[77,12,78]`, 1), `{"version":1,"version":1}`, strings.Replace(string(raw), `"version":1`, `"version":1,"path":"/private/secret"`, 1), strings.Replace(string(raw), `"base"`, `"base","base"`, 1), strings.Repeat("[", 20) + strings.Repeat("]", 20), string([]byte{0xff}), strings.Repeat(" ", MaxBundleBytes+1)} {
		if _, e = Decode([]byte(bad)); e == nil {
			t.Fatal("malformed accepted")
		}
	}
	for _, change := range []func(*Bundle){func(b *Bundle) { b.Sources[0].Attribution = "postgres://secret@host" }, func(b *Bundle) { b.Sources[0].Licence = "/private/token" }, func(b *Bundle) { b.Layers[0].Bounds = [4]float64{78, 12, 77, 13} }, func(b *Bundle) { b.Layers[0].MaxZoom = 23 }, func(b *Bundle) { b.Style.Sources = []string{"other"} }, func(b *Bundle) { b.Style.GlyphsSHA256 = "" }, func(b *Bundle) { b.Sources[0].DataDate = "2026-02-30" }, func(b *Bundle) { b.Layers[0].Source = "other" }} {
		x := clone(b)
		change(&x)
		if x.Validate() == nil {
			t.Fatal("invalid descriptor accepted")
		}
	}
}
func TestBundleIndependentLimits(t *testing.T) {
	for _, count := range []int{MaxSources - 1, MaxSources, MaxSources + 1} {
		b := fixtureBundle("release-one")
		b.Sources = nil
		b.Layers = nil
		b.Style.Sources = nil
		for n := 0; n < count; n++ {
			s := fmt.Sprintf("source-%02d", n)
			b.Sources = append(b.Sources, Source{s, "v-one", "2026-10-22", "Fixture", "Synthetic", "public", true})
			b.Style.Sources = append(b.Style.Sources, s)
			b.Layers = append(b.Layers, Layer{s, s, "roads", "vector", 0, 14, [4]float64{77, 12, 78, 13}, digest.Hex([]byte("schema"))})
		}
		if (b.Validate() == nil) != (count <= 16) {
			t.Fatal("source boundary", count)
		}
	}
	for _, count := range []int{31, 32, 33} {
		b := fixtureBundle("release-one")
		l := b.Layers[0]
		b.Layers = nil
		for n := 0; n < count; n++ {
			v := l
			v.ID = fmt.Sprintf("layer-%02d", n)
			b.Layers = append(b.Layers, v)
		}
		if (b.Validate() == nil) != (count <= 32) {
			t.Fatal("layer boundary", count)
		}
	}
	for _, count := range []int{255, 256, 257} {
		b := fixtureBundle("release-one")
		b.Sources[0].Attribution = strings.Repeat("a", count)
		if (b.Validate() == nil) != (count <= 256) {
			t.Fatal("UTF8 text bound", count)
		}
	}
	b := fixtureBundle("release-one")
	b.Sources[0].Visibility = "private"
	if b.Validate() != nil || b.public() {
		t.Fatal("private preview contract")
	}
}
