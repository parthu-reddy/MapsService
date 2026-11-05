package routing

import (
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
)

type Request struct {
	Locations []httpapi.Coordinate `json:"locations"`
	Profile   string               `json:"profile"`
}

func Handler() http.Handler {
	mux := http.NewServeMux()
	// The panel uses the directions contract, including an honest unavailable
	// capability view until a validated graph/profile/coverage is configured.
	directions := DirectionsCandidateHandler(nil, nil, nil)
	mux.Handle("/api/v1/routes/capabilities", directions)
	mux.Handle("/api/v1/routes/directions", directions)
	mux.HandleFunc("/api/v1/routes/calculate", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CalculateRoute)
		if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
			return
		}
		var request Request
		if !httpapi.DecodeObject(w, r, &request) {
			return
		}
		if len(request.Locations) < 2 || len(request.Locations) > 16 {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Provide between 2 and 16 locations.")
			return
		}
		for _, point := range request.Locations {
			if !point.Valid() {
				httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Each location needs finite lon and lat within coordinate ranges.")
				return
			}
		}
		if request.Profile != "car" && request.Profile != "bicycle" && request.Profile != "pedestrian" {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Choose car, bicycle or pedestrian.")
			return
		}
		httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "Routing is unavailable until a compatible graph release is active.")
	})
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}
