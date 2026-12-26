package nationalrelease

import (
	"fmt"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/countryrouting"
)

// More routes are offered between two stops only; the request must say which it wants.
func TestDirectionsAlternativesRequest(t *testing.T) {
	g := &graphService{graph: &countryrouting.Graph{GraphSHA: "a", SourceSHA: "b", ProfileSHA: "c"}}
	const two = `{"lon":77.59,"lat":12.97},{"lon":77.6,"lat":12.97}`
	// An accepted request goes on to the release check, which these names fail on purpose.
	for _, c := range []struct {
		stops, alternatives string
		status              int
	}{{two, `,"alternatives":true`, 409}, {two, `,"alternatives":false`, 409}, {two, "", 400}, {two + `,{"lon":77.61,"lat":12.97}`, `,"alternatives":true`, 400}, {two + `,{"lon":77.61,"lat":12.97}`, `,"alternatives":false`, 409},
		// The way a car is driving: whole degrees, at the first stop only.
		{`{"lon":77.59,"lat":12.97,"heading":0},{"lon":77.6,"lat":12.97}`, `,"alternatives":false`, 409}, {`{"lon":77.59,"lat":12.97,"heading":360},{"lon":77.6,"lat":12.97}`, `,"alternatives":false`, 400},
		{`{"lon":77.59,"lat":12.97,"heading":12.5},{"lon":77.6,"lat":12.97}`, `,"alternatives":false`, 400}, {`{"lon":77.59,"lat":12.97},{"lon":77.6,"lat":12.97,"heading":90}`, `,"alternatives":false`, 400}} {
		w := httptest.NewRecorder()
		r := httptest.NewRequest("POST", "/directions", strings.NewReader(fmt.Sprintf(`{"locations":[%s],"profile":"car","graph_release":"x","coverage_snapshot":"x","profile_gate":"x","exclude_ferries":false%s}`, c.stops, c.alternatives)))
		r.Header.Set("Content-Type", "application/json")
		g.ServeHTTP(w, r)
		if w.Code != c.status {
			t.Fatal(c, w.Code, w.Body.String())
		}
	}
}
