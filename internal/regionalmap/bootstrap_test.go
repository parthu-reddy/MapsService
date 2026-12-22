package regionalmap

import (
	"encoding/json"
	"net/http"
	"strings"
	"testing"
)

func TestBootstrapSearchOptionsCarryTheSource(t *testing.T) {
	sha := strings.Repeat("a", 64)
	s := &server{base: "/api/v1/release/", m: Manifest{SourceSHA: sha, Bounds: []float64{77, 12, 78, 13}, Files: map[string]string{"search/index.dump": sha}}}
	got := s.bootstrapConfig(http.NotFoundHandler())
	var source struct {
		Source string `json:"source_sha256"`
		Index  string `json:"index_release"`
	}
	if got.Assets != nil || got.Notices != nil || got.SearchOptions.Scope != "regional_development" || json.Unmarshal(got.SearchOptions.SearchSource, &source) != nil || source.Source != sha || source.Index != "sha256:"+s.componentHash("search/") {
		t.Fatal(got.SearchOptions)
	}
}
