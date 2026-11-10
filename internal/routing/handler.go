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
	return HandlerWithDirections(DirectionsCandidateHandler(nil, nil, nil))
}

// HandlerWithAnalyses exposes only the bounded public analysis contracts. The
// native worker protocol is never mounted on this application listener.
func HandlerWithAnalyses(directions, analyses http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/api/v1/routes/analyses/capabilities", "/api/v1/routes/matrix", "/api/v1/routes/isochrones", "/api/v1/routes/match", "/api/v1/routes/optimise", "/api/v1/routes/elevation":
			analyses.ServeHTTP(w, r)
		default:
			directions.ServeHTTP(w, r)
		}
	})
}

// HandlerWithDirections installs the operator-validated directions adapter and
// retains the separate legacy calculate contract.
func HandlerWithDirections(directions http.Handler) http.Handler {
	mux := http.NewServeMux()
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
