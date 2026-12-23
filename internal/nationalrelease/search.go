package nationalrelease

import (
	"errors"
	"math"
	"net/http"
	"strconv"
	"strings"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/suggest"
)

// searchService answers address, place and POI search from the national Nominatim engine and PIN and coordinate
// queries from the postal boundaries. Type-ahead answers from its own index behind its own gate.
type searchService struct {
	geocoder *geocoder
	postal   *postalService
	gate     chan struct{}
	// suggest is nil when no index is configured.
	suggest     *suggest.Index
	suggestGate chan struct{}
}

func (s *searchService) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path == "/suggest" {
		s.suggestions(w, r)
		return
	}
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
		allowed["q"], allowed["limit"], allowed["lon"], allowed["lat"] = true, true, true, true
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
	lang := q.Get("lang")
	switch {
	case strings.HasPrefix(r.URL.Path, "/features/"):
		id := strings.TrimPrefix(r.URL.Path, "/features/")
		if strings.HasPrefix(id, "overture:") {
			s.overturePlace(w, id, lang)
			return
		}
		if !discovery.ValidFeatureID(id) {
			issue(w, 400, "INVALID_FEATURE_ID")
			return
		}
		page, e := s.geocoder.Lookup(r.Context(), id, lang)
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
		page, e := s.geocoder.Reverse(r.Context(), lon, lat, lang)
		if e != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		reply(w, page)
	case r.URL.Path == "/pois":
		s.pois(w, r, limit, lang)
	default:
		http.NotFound(w, r)
	}
}

func (s *searchService) pois(w http.ResponseWriter, r *http.Request, limit int, lang string) {
	q := r.URL.Query()
	lon, e1 := strconv.ParseFloat(q.Get("lon"), 64)
	lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
	radius, e3 := strconv.ParseFloat(q.Get("radius_m"), 64)
	if e1 != nil || e2 != nil || e3 != nil || !poiCategory.MatchString(q.Get("category")) || math.IsNaN(radius) || radius <= 0 {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	if radius > POIRadiusM {
		issue(w, 422, "TOO_COMPLEX")
		return
	}
	if !india(lon, lat) {
		issue(w, 422, "OUT_OF_COVERAGE")
		return
	}
	page, e := s.geocoder.POIs(r.Context(), q.Get("category"), lon, lat, radius, lang, limit)
	if e != nil {
		issue(w, 503, "SEARCH_UNAVAILABLE")
		return
	}
	reply(w, page)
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
		reply(w, map[string]any{"kind": "coordinate", "coordinate_scope": "country_development", "coordinate_release": s.geocoder.release, "location": point, "postal": at})
	case "content":
		issue(w, 503, "PRIVATE_SEARCH_UNAVAILABLE")
	default:
		q := r.URL.Query()
		bias, ok := biasPoint(q)
		if !ok {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
		page, e := s.geocoder.Search(r.Context(), p.Text, q.Get("lang"), limit)
		if e != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		reply(w, s.withOverture(r.Context(), page, p.Text, q.Get("lang"), bias, limit))
	}
}
