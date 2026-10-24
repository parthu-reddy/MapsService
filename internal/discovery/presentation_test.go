package discovery

import (
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5/pgxpool"
	"net/http/httptest"
	"reflect"
	"strings"
	"testing"
)

func TestLanguagePreferenceGrammarAndFallback(t *testing.T) {
	for _, raw := range []string{"", "en", "kn-IN,hi,en", "zh-Hant-TW,en", "abc-123"} {
		if _, e := Languages(raw); e != nil {
			t.Fatal(raw, e)
		}
	}
	for _, raw := range []string{"en,en", "en,hi,kn,ta", " en", "en; q=1", "*", "en_uk", "en\n", "en,,hi", "name:kn", strings.Repeat("a", 48)} {
		_, e := Languages(raw)
		code(t, e, "INVALID_LANGUAGE")
	}
	name := "Original"
	f := Feature{ID: "osm:node:9", Name: &name, Names: map[string]string{"name:kn": "ಪರೀಕ್ಷೆ", "name:hi": "परीक्षा", "name:en": "Test"}, Geometry: json.RawMessage(`{"type":"Point","coordinates":[77,12]}`)}
	for _, c := range []struct{ pref, text, basis string }{{"kn-IN,en", "ಪರೀಕ್ಷೆ", "preferred_name"}, {"ta,hi", "परीक्षा", "preferred_name"}, {"ta", "Original", "source_name"}, {"", "Original", "source_name"}} {
		pref, _ := Languages(c.pref)
		l := label(f, pref)
		if l.Text != c.text || l.Basis != c.basis {
			t.Fatal(c, l)
		}
	}
	before, _ := json.Marshal(f)
	v := present(Page{Features: []Feature{f}}, []string{"kn"}, "native_nearest_suitable_source").(Page)
	v.Features[0].Label = nil
	after, _ := json.Marshal(v.Features[0])
	if string(before) != string(after) {
		t.Fatal("presentation changed source identity/geometry")
	}
	f.Name = nil
	f.Names = map[string]string{"name:kn": "ಪರೀಕ್ಷೆ"}
	if l := label(f, nil); l.Basis != "alternate_name" || l.Language == nil || *l.Language != "kn" {
		t.Fatal(l)
	}
	f.Names = map[string]string{"name:en": " \n"}
	if l := label(f, nil); l.Text != "Unnamed feature (osm:node:9)" || l.Basis != "typed_identity" {
		t.Fatal(l)
	}
}

func TestInterpretationNeverClaimsVerifiedAddress(t *testing.T) {
	for _, method := range []string{"native_nearest_suitable_source", "native_forward_candidates", "owned_feature_details", "owned_poi_subset"} {
		p := present(Page{Features: []Feature{}}, nil, method).(Page)
		if p.Interpretation.AddressVerified || p.Interpretation.Confidence != "unassessed" || p.Interpretation.Ambiguity != "not_resolved" || p.Interpretation.CoverageRule != "full_canonical_geometry" {
			t.Fatal(p)
		}
	}
	for _, path := range []string{"/api/v1/search?q=place:x&lang=en,en", "/api/v1/reverse?lon=77&lat=12&lang=*", "/api/v1/features/osm:node:1?lang=en;bad", "/api/v1/pois?lang=en,en"} {
		w := httptest.NewRecorder()
		Handler(Service{}).ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != 400 {
			t.Fatal(path, w.Code)
		}
	}
}

func TestPOICursorBindsLanguagePreference(t *testing.T) {
	pool, e := pgxpool.New(context.Background(), "postgres://unused@localhost/maps?sslmode=disable")
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s, e := New(pool, "00000000-0000-4000-8000-000000000001", "sha256:"+strings.Repeat("a", 64), []byte(strings.Repeat("k", 32)))
	if e != nil {
		t.Fatal(e)
	}
	q := POIQuery{Category: "amenity:cafe", Center: &[2]float64{77, 12}, Radius: 10, Limit: 1, Language: "kn,en"}
	token, e := s.next(q, "osm:node:1")
	if e != nil {
		t.Fatal(e)
	}
	q.Cursor = *token
	if a, e := s.after(q); a != "osm:node:1" || e != nil {
		t.Fatal(a, e)
	}
	q.Language = "en,kn"
	_, e = s.after(q)
	code(t, e, "STALE_SEARCH_CONTEXT")
	langs, _ := Languages("KN-in,EN")
	if !reflect.DeepEqual(langs, []string{"kn-in", "en"}) {
		t.Fatal(langs)
	}
}
