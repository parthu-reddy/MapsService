package edge_test

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/releasebootstrap"
)

// The startup document and /api/v1/capabilities name the same features with the same reason words.
func TestBootstrapFeaturesMatchCapabilities(t *testing.T) {
	const base = "/api/v1/release/"
	set := base + "v1/sets/" + strings.Repeat("a", 64) + "/"
	public := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == base+"v1/context" {
			_ = json.NewEncoder(w).Encode(map[string]any{"services": map[string]string{"graph": set + "graph/", "search": set + "search/", "postal": set + "postal/"}})
			return
		}
		_, _ = w.Write([]byte(`{}`))
	})
	bootstrap, err := releasebootstrap.New(releasebootstrap.Config{Base: base, Public: public})
	if err != nil {
		t.Fatal(err)
	}
	read := func(h http.Handler, path string) map[string]edge.Feature {
		t.Helper()
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		var v struct {
			Features map[string]edge.Feature `json:"features"`
		}
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &v) != nil {
			t.Fatal(path, w.Code, w.Body)
		}
		return v.Features
	}
	names := func(m map[string]edge.Feature) []string {
		out := []string{}
		for k := range m {
			out = append(out, k)
		}
		slices.Sort(out)
		return out
	}
	document, capabilities := read(bootstrap, base+"bootstrap"), read(edge.Handler(), "/api/v1/capabilities")
	if !slices.Equal(names(document), names(capabilities)) {
		t.Fatal("feature names", names(document), names(capabilities))
	}
	for name, got := range document {
		want := edge.Feature{Available: false, Reason: edge.ReasonUnavailable}
		if got.Available {
			want = edge.Feature{Available: true, Reason: edge.ReasonActive}
		}
		if got != want {
			t.Fatal(name, got)
		}
	}
}
