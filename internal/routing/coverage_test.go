package routing

import (
	"context"
	"encoding/json"
	"strings"
	"testing"
)

func TestCoveredRequestStrictContext(t *testing.T) {
	base := `{"locations":[{"lon":77.592,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`
	for _, extra := range []string{`"coverage_snapshot":"",`, `"coverage_snapshot":null,`, `"coverage_snapshot":"sha256:bad",`, `"COVERAGE_SNAPSHOT":"x",`, `"engine":"private",`, `"options":{"use_ferry":false},`, `"graph_release":"",`} {
		var q CoveredRequest
		if json.Unmarshal([]byte("{"+extra+base[1:]), &q) == nil {
			t.Fatal("accepted", extra)
		}
	}
	var q CoveredRequest
	if json.Unmarshal([]byte(`{"coverage_snapshot":"sha256:`+strings.Repeat("a", 64)+`",`+base[1:]), &q) != nil || q.Profile != "car" || len(q.Locations) != 2 {
		t.Fatal("valid context rejected")
	}
}
func TestCandidateCoverageUnavailableWithoutSnapshot(t *testing.T) {
	for _, pair := range [][2]string{{"", ""}, {"00000000-0000-4000-8000-000000000903", "sha256:" + strings.Repeat("a", 64)}} {
		if c, e := NewCandidateCoverage(context.Background(), nil, pair[0], pair[1]); c != nil || e != ErrCoverageUnavailable {
			t.Fatal(c, e)
		}
	}
	var c *Coverage
	if e := c.covers(context.Background(), "MultiPoint", [][2]float64{{0, 0}}); e != ErrCoverageUnavailable {
		t.Fatal(e)
	}
}
