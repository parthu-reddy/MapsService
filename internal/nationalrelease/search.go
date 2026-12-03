package nationalrelease

import (
	"errors"
	"net/http"
	"strconv"
	"strings"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/placeindex"
	"mapsservice.local/maps/internal/routinggraph"
)

// reverseRadius bounds reverse lookup to the nearest named settlement point.
const reverseRadius = discovery.RadiusM

type searchService struct {
	places *placeindex.Index
	postal *postalService
	gate   chan struct{}
}

func (s *searchService) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" {
		issue(w, 405, "METHOD_NOT_ALLOWED")
		return
	}
	select {
	case s.gate <- struct{}{}:
		defer func() { <-s.gate }()
	default:
		issue(w, 429, "SEARCH_BUSY")
		return
	}
	q := r.URL.Query()
	allowed := map[string]bool{"lang": true}
	switch r.URL.Path {
	case "/search":
		allowed["q"], allowed["limit"] = true, true
	case "/reverse":
		allowed["lon"], allowed["lat"] = true, true
	case "/pois":
		for _, k := range []string{"lon", "lat", "limit", "radius_m", "category"} {
			allowed[k] = true
		}
	}
	for k, v := range q {
		if !allowed[k] || len(v) != 1 {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
	}
	if _, e := discovery.Languages(q.Get("lang")); e != nil {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	limit := 10
	if q.Has("limit") {
		var e error
		if limit, e = strconv.Atoi(q.Get("limit")); e != nil || limit < 1 || limit > discovery.PageLimit {
			issue(w, 400, "INVALID_LIMIT")
			return
		}
	}
	if s.places.Check(r.Context()) != nil {
		issue(w, 503, "SEARCH_UNAVAILABLE")
		return
	}
	switch {
	case strings.HasPrefix(r.URL.Path, "/features/"):
		page, e := s.places.Lookup(r.Context(), strings.TrimPrefix(r.URL.Path, "/features/"))
		if e != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		if len(page.Features) == 0 {
			issue(w, 404, "FEATURE_UNAVAILABLE")
			return
		}
		reply(w, page)
	case r.URL.Path == "/search":
		s.search(w, r, limit)
	case r.URL.Path == "/reverse":
		lon, e1 := strconv.ParseFloat(q.Get("lon"), 64)
		lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
		if e1 != nil || e2 != nil || !india(lon, lat) {
			issue(w, 422, "OUT_OF_COVERAGE")
			return
		}
		page, e := s.places.Nearest(r.Context(), lon, lat, reverseRadius)
		if e != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		reply(w, page)
	case r.URL.Path == "/pois":
		// Points of interest need the national address/POI index, which this set does not include (Phase 12 H12a).
		issue(w, 404, "FEATURE_UNAVAILABLE")
	default:
		http.NotFound(w, r)
	}
}

func (s *searchService) search(w http.ResponseWriter, r *http.Request, limit int) {
	p, e := discovery.Parse(r.URL.Query().Get("q"))
	if e != nil {
		var problem *discovery.Issue
		if errors.As(e, &problem) {
			issue(w, problem.Status, problem.Code)
			return
		}
		issue(w, 400, "INVALID_QUERY")
		return
	}
	switch p.Kind {
	case "pin":
		code, ok := s.postal.code(p.Text)
		if !ok {
			issue(w, 404, "UNKNOWN_POSTAL_CODE")
			return
		}
		reply(w, map[string]any{"kind": "pin", "postal": code})
	case "coordinate":
		point := routinggraph.Point{Lon: p.Lon, Lat: p.Lat}
		if !india(point.Lon, point.Lat) {
			issue(w, 422, "OUT_OF_COVERAGE")
			return
		}
		at, e := s.postal.atPoint(r.Context(), point.Lon, point.Lat)
		if e != nil {
			issue(w, 503, "POSTAL_UNAVAILABLE")
			return
		}
		reply(w, map[string]any{"kind": "coordinate", "coordinate_scope": "country_development", "coordinate_release": s.places.Release(), "location": point, "postal": at})
	case "content":
		issue(w, 503, "PRIVATE_SEARCH_UNAVAILABLE")
	default:
		page, e := s.places.Query(r.Context(), p.Text, limit)
		if e != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		reply(w, page)
	}
}
