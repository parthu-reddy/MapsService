package buildwatch

import (
	"path/filepath"
	"testing"
)

func TestCompletionEventsExcludeServingDataSourcesAndOwnReceipts(t *testing.T) {
	root := t.TempDir()
	cases := map[string]bool{
		".tools/P09/routing/20261029T010203.123456Z/maps-graph":                      true,
		".tools/mapexperience/20261029T010203.123456Z/maps-assets":                   true,
		"evidence/P09/routing/20261029T010203.123456Z/report.json":                   true,
		".tools/P03/repository-hygiene/20261029T010203.123456Z/native/image/maps-db": true,
		".tools/national/india-routing/tiles/1.gph":                                  false,
		".tools/maintenance/build-watch/state.json":                                  false,
		"evidence/maintenance/build-completion/20261029T010203.123456Z/report.json":  false,
		"evidence/P09/routing/20261029T010203.123456Z/report.partial.json":           false,
		"data/originals/india.osm.pbf":                                               false,
	}
	for n, want := range cases {
		t.Run(n, func(t *testing.T) {
			if got := CompletionPath(root, filepath.Join(root, n)); got != want {
				t.Fatalf("event %s: %v != %v", n, got, want)
			}
		})
	}
	if CompletionPath(root, filepath.Join(root, "..", "other", "evidence/P09/routing/20261029T010203.123456Z/report.json")) {
		t.Fatal("external path admitted")
	}
}
