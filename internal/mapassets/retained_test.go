package mapassets

import (
	"bytes"
	"net/http/httptest"
	"strings"
	"testing"
)

// P13-T025: a retained release's bundle is bound to its own TileJSON and served
// under its own immutable revision beside the first bundle.
func TestRetainedReleaseBundlesServeTheirOwnTileJSON(t *testing.T) {
	c, single := fixture(t)
	retained := strings.Replace(c.TileJSON, strings.Repeat("a", 64), strings.Repeat("b", 64), 1)
	c.Retained = []Binding{{c.Directory, retained}}
	h, err := New(c)
	if err != nil {
		t.Fatal(err)
	}
	if h.Revision() != single.Revision() || len(h.bundles) != 2 {
		t.Fatalf("retained-bundles: %s %d", h.Revision(), len(h.bundles))
	}
	seen := map[string]bool{}
	for revision := range h.bundles {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/maps/assets/"+revision+"/styles/streets.json", nil))
		want := c.TileJSON
		if revision != h.Revision() {
			want = retained
		}
		if w.Code != 200 || !bytes.Contains(w.Body.Bytes(), []byte(`"url":"`+want+`"`)) || !bytes.Contains(w.Body.Bytes(), []byte("/assets/"+revision+"/glyphs/")) {
			t.Errorf("retained-style-own-binding %s: %d %s", revision, w.Code, w.Body.String())
		}
		seen[want] = true
	}
	if len(seen) != 2 {
		t.Errorf("retained-style-own-binding: %v", seen)
	}
	for _, path := range []string{"/maps/assets/" + strings.Repeat("f", 64) + "/styles/streets.json", "/maps/assets/styles/streets.json", "/maps/assets/" + h.Revision()} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != 404 {
			t.Errorf("retained-unknown-revision %s: %d", path, w.Code)
		}
	}
	for name, bad := range map[string][]Binding{
		"retained-duplicate-refused":   {{c.Directory, c.TileJSON}},
		"retained-bound-refused":       {{c.Directory, retained}, {c.Directory, strings.Replace(retained, strings.Repeat("b", 64), strings.Repeat("c", 64), 1)}, {c.Directory, strings.Replace(retained, strings.Repeat("b", 64), strings.Repeat("d", 64), 1)}, {c.Directory, strings.Replace(retained, strings.Repeat("b", 64), strings.Repeat("e", 64), 1)}},
		"retained-unversioned-refused": {{c.Directory, "https://tiles.example/maps/public/latest/basemap.json"}},
	} {
		b := c
		b.Retained = bad
		if _, err := New(b); err == nil {
			t.Errorf("%s: started", name)
		}
	}
}
