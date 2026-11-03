package regionalmap

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"mapsservice.local/maps/internal/countrysearch"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/routinggraph"
	"math"
	"net/http"
	"net/url"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

var featureID = regexp.MustCompile(`^osm:(node|way|relation):[1-9][0-9]{0,18}$`)

func (s *server) native(ctx context.Context, path string, v url.Values, out any) error {
	req, e := http.NewRequestWithContext(ctx, "GET", s.config.SearchURL+path+"?"+v.Encode(), nil)
	if e != nil {
		return ErrInvalid
	}
	res, e := s.client.Do(req)
	if e != nil {
		return e
	}
	defer res.Body.Close()
	if res.StatusCode != 200 || !strings.HasPrefix(res.Header.Get("Content-Type"), "application/json") {
		return ErrInvalid
	}
	raw, e := io.ReadAll(io.LimitReader(res.Body, 1<<20+1))
	if e != nil || len(raw) > 1<<20 || json.Unmarshal(raw, out) != nil {
		return ErrInvalid
	}
	return nil
}
func (s *server) searchReady(ctx context.Context) error {
	if s.places != nil {
		if e := s.places.Check(ctx); e != nil {
			return e
		}
		return s.checkManifest(ctx)
	}
	if s.countrySearch != nil {
		if e := s.countrySearch.Check(ctx); e != nil {
			return e
		}
		return s.checkManifest(ctx)
	}
	var status struct {
		Status  *int   `json:"status"`
		Version string `json:"software_version"`
	}
	if s.native(ctx, "/status", url.Values{"format": {"json"}}, &status) != nil || status.Status == nil || *status.Status != 0 || status.Version != "5.3.2" {
		return ErrInvalid
	}
	ids := []string{}
	for _, id := range s.m.POIs {
		p := strings.Split(id, ":")
		if len(p) != 3 {
			return ErrInvalid
		}
		ids = append(ids, strings.ToUpper(p[1][:1])+p[2])
	}
	var rows []nativeFeature
	if s.native(ctx, "/lookup", url.Values{"format": {"jsonv2"}, "osm_ids": {strings.Join(ids, ",")}}, &rows) != nil || len(rows) != len(ids) {
		return ErrInvalid
	}
	seen := map[string]bool{}
	for _, r := range rows {
		seen[r.id()] = true
	}
	for _, id := range s.m.POIs {
		if !seen[id] {
			return ErrInvalid
		}
	}
	return s.checkManifest(ctx)
}

type nativeFeature struct {
	Type string      `json:"osm_type"`
	ID   json.Number `json:"osm_id"`
}

func (n nativeFeature) id() string { return "osm:" + n.Type + ":" + n.ID.String() }
func (s *server) feature(id string) (map[string]any, error) {
	if !featureID.MatchString(id) {
		return nil, ErrInvalid
	}
	row := s.index[id]
	if len(row) != 3 {
		return nil, ErrInvalid
	}
	var offset, length int64
	var want string
	if json.Unmarshal(row[0], &offset) != nil || json.Unmarshal(row[1], &length) != nil || json.Unmarshal(row[2], &want) != nil || offset < 0 || length <= 0 || length > 1<<20 || !digest.MatchString(want) {
		return nil, ErrInvalid
	}
	raw := make([]byte, length)
	if _, e := s.features.ReadAt(raw, offset); e != nil || hash(raw) != want {
		return nil, ErrInvalid
	}
	var f map[string]any
	if json.Unmarshal(raw, &f) != nil || f["id"] != id {
		return nil, ErrInvalid
	}
	return f, nil
}
func (s *server) page(ids []string) map[string]any {
	features := []any{}
	seen := map[string]bool{}
	for _, id := range ids {
		if seen[id] {
			continue
		}
		seen[id] = true
		f, e := s.feature(id)
		if e == nil && f["supported_coverage"] == true {
			features = append(features, f)
		}
	}
	return map[string]any{"release": map[string]any{"release_id": SearchID, "index_release": "sha256:" + s.componentHash("search/"), "source_id": "osm-bengaluru-2026-10-18-local-region", "source_sha256": s.m.SourceSHA, "prepared_sha256": s.m.Files["source/features.ndjson"], "coverage_release_id": CoverageID, "source_effective_at": s.m.SourceEffectiveAt, "production_admitted": false}, "features": features, "next_cursor": nil, "exhaustive": false, "interpretation": map[string]any{"confidence": "unassessed", "address_verified": false, "ambiguity": "not_resolved", "coverage_rule": "full_canonical_geometry"}}
}
func (s *server) search(w http.ResponseWriter, r *http.Request) {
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
		allowed["q"] = true
		allowed["limit"] = true
	case "/reverse":
		allowed["lon"] = true
		allowed["lat"] = true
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
		limit, e = strconv.Atoi(q.Get("limit"))
		if e != nil || limit < 1 || limit > 50 {
			issue(w, 400, "INVALID_LIMIT")
			return
		}
	}
	if strings.HasPrefix(r.URL.Path, "/features/") {
		id := strings.TrimPrefix(r.URL.Path, "/features/")
		if s.places != nil {
			page, e := s.places.Lookup(r.Context(), id)
			if e != nil {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			if len(page.Features) > 0 {
				reply(w, page)
				return
			}
		}
		if s.countrySearch != nil {
			if !featureID.MatchString(id) {
				issue(w, 404, "FEATURE_UNAVAILABLE")
				return
			}
			p := strings.Split(id, ":")
			page, e := s.countrySearch.Query(r.Context(), "/lookup", url.Values{"osm_ids": {strings.ToUpper(p[1][:1]) + p[2]}})
			if e != nil {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			if len(page.Features) != 1 || page.Features[0].ID != id {
				issue(w, 404, "FEATURE_UNAVAILABLE")
				return
			}
			reply(w, page)
			return
		}
		if _, e := s.feature(id); e != nil {
			issue(w, 404, "FEATURE_UNAVAILABLE")
			return
		}
		reply(w, s.page([]string{id}))
		return
	}
	nativeQuery := url.Values{"format": {"jsonv2"}, "limit": {strconv.Itoa(limit)}, "viewbox": {"77.55,13.04,77.66,12.92"}, "bounded": {"1"}, "addressdetails": {"0"}, "accept-language": {"en"}}
	var rows []nativeFeature
	switch r.URL.Path {
	case "/search":
		p, e := discovery.Parse(q.Get("q"))
		if e != nil {
			issue(w, 400, "INVALID_QUERY")
			return
		}
		switch p.Kind {
		case "pin":
			if s.countrySearch != nil && s.directory == nil {
				found, e := s.countrySearch.Postcode(r.Context(), p.Text)
				if e != nil {
					issue(w, 503, "SEARCH_UNAVAILABLE")
					return
				}
				if !found {
					issue(w, 404, "UNKNOWN_POSTAL_CODE")
					return
				}
				reply(w, map[string]any{"kind": "postcode_observation", "country_iso": "IN", "postal_code": p.Text, "observation_status": "observed", "official_directory": false, "boundary_available": false, "coverage_complete": false, "release": s.countrySearch.Release()})
				return
			}
			code, e := s.code(p.Text)
			if e != nil {
				if !errors.Is(e, ErrInvalid) {
					issue(w, 503, "POSTAL_UNAVAILABLE")
					return
				}
				issue(w, 404, "UNKNOWN_POSTAL_CODE")
				return
			}
			reply(w, map[string]any{"kind": "pin", "postal": code})
			return
		case "coordinate":
			point := routinggraph.Point{Lon: p.Lon, Lat: p.Lat}
			if s.places != nil {
				if !countrysearch.Inside(point.Lon, point.Lat) {
					issue(w, 422, "OUT_OF_COVERAGE")
					return
				}
				if s.places.Check(r.Context()) != nil {
					issue(w, 503, "SEARCH_UNAVAILABLE")
					return
				}
				reply(w, map[string]any{"kind": "coordinate", "coordinate_scope": "country_development", "coordinate_release": s.places.Release(), "location": point, "postal": s.atPoint(point)})
				return
			}
			if s.countrySearch != nil {
				if !countrysearch.Inside(point.Lon, point.Lat) {
					issue(w, 422, "OUT_OF_COVERAGE")
					return
				}
				if s.countrySearch.Check(r.Context()) != nil {
					issue(w, 503, "SEARCH_UNAVAILABLE")
					return
				}
				reply(w, map[string]any{"kind": "coordinate", "coordinate_scope": "country_development", "coordinate_release": s.countrySearch.Release(), "location": point, "postal": s.atPoint(point)})
				return
			}
			if !s.inside(point) {
				issue(w, 422, "OUT_OF_COVERAGE")
				return
			}
			reply(w, map[string]any{"kind": "coordinate", "location": point, "postal": s.atPoint(point)})
			return
		case "content":
			issue(w, 503, "PRIVATE_SEARCH_UNAVAILABLE")
			return
		}
		if s.countrySearch != nil {
			page, e := s.countrySearch.Query(r.Context(), "/search", url.Values{"q": {p.Text}, "limit": {strconv.Itoa(limit)}})
			if e != nil {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			reply(w, page)
			return
		}
		if s.places != nil {
			page, e := s.places.Query(r.Context(), p.Text, limit)
			if e != nil {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			if len(page.Features) > 0 {
				reply(w, page)
				return
			}
		}
		nativeQuery.Set("q", p.Text)
		if s.native(r.Context(), "/search", nativeQuery, &rows) != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
	case "/reverse", "/pois":
		x, e1 := strconv.ParseFloat(q.Get("lon"), 64)
		y, e2 := strconv.ParseFloat(q.Get("lat"), 64)
		p := routinggraph.Point{Lon: x, Lat: y}
		inside := s.inside(p)
		if r.URL.Path == "/reverse" && s.countrySearch != nil {
			inside = countrysearch.Inside(p.Lon, p.Lat)
		}
		if e1 != nil || e2 != nil || !inside {
			issue(w, 422, "OUT_OF_COVERAGE")
			return
		}
		if r.URL.Path == "/pois" {
			s.pois(w, r, p, limit)
			return
		}
		if s.countrySearch != nil {
			page, e := s.countrySearch.Query(r.Context(), "/reverse", url.Values{"lon": {q.Get("lon")}, "lat": {q.Get("lat")}})
			if e != nil {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			reply(w, page)
			return
		}
		var row nativeFeature
		if s.native(r.Context(), "/reverse", url.Values{"format": {"jsonv2"}, "lon": {q.Get("lon")}, "lat": {q.Get("lat")}}, &row) != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		if featureID.MatchString(row.id()) {
			rows = append(rows, row)
		}
	default:
		http.NotFound(w, r)
		return
	}
	ids := []string{}
	for _, row := range rows {
		if !featureID.MatchString(row.id()) {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		ids = append(ids, row.id())
	}
	reply(w, s.page(ids))
}
func (s *server) pois(w http.ResponseWriter, r *http.Request, p routinggraph.Point, limit int) {
	category := r.URL.Query().Get("category")
	allowed := map[string]bool{"amenity:cafe": true, "amenity:library": true, "amenity:hospital": true, "amenity:school": true, "amenity:pharmacy": true, "shop:supermarket": true, "tourism:museum": true, "leisure:park": true}
	radius, e := strconv.ParseFloat(r.URL.Query().Get("radius_m"), 64)
	if e != nil || radius <= 0 || radius > 1000 || !allowed[category] {
		issue(w, 400, "INVALID_POI_QUERY")
		return
	}
	raw, e := read(s.root, "source/poi-index.json", 8<<20)
	if e != nil {
		issue(w, 503, "SEARCH_UNAVAILABLE")
		return
	}
	var pois []struct {
		ID       string  `json:"id"`
		Category string  `json:"category"`
		Lon      float64 `json:"lon"`
		Lat      float64 `json:"lat"`
	}
	if json.Unmarshal(raw, &pois) != nil {
		issue(w, 503, "SEARCH_UNAVAILABLE")
		return
	}
	candidates := []struct {
		id       string
		distance float64
	}{}
	for _, f := range pois {
		lat1, lat2 := p.Lat*math.Pi/180, f.Lat*math.Pi/180
		dy := (f.Lat - p.Lat) * math.Pi / 180
		dx := (f.Lon - p.Lon) * math.Pi / 180
		h := math.Sin(dy/2)*math.Sin(dy/2) + math.Cos(lat1)*math.Cos(lat2)*math.Sin(dx/2)*math.Sin(dx/2)
		distance := 2 * 6371008.8 * math.Asin(math.Sqrt(h))
		if f.Category == category && distance <= radius {
			candidates = append(candidates, struct {
				id       string
				distance float64
			}{f.ID, distance})
		}
	}
	sort.Slice(candidates, func(i, j int) bool {
		if candidates[i].distance == candidates[j].distance {
			return candidates[i].id < candidates[j].id
		}
		return candidates[i].distance < candidates[j].distance
	})
	ids := []string{}
	for _, f := range candidates {
		ids = append(ids, f.id)
		if len(ids) == limit {
			break
		}
	}
	if s.countrySearch != nil {
		// Keep the existing bounded Bengaluru POI inventory, but project each
		// result through the same country index used by subsequent detail reads.
		// An old regional page must not be mixed with a country detail release.
		if hash(raw) != s.m.Files["source/poi-index.json"] {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		if len(ids) == 0 {
			page := discovery.Page{Release: s.countrySearch.Release(), Features: []discovery.Feature{}, Interpretation: &discovery.Interpretation{Confidence: "unassessed", Ambiguity: "not_resolved", CoverageRule: "full_canonical_geometry"}}
			if s.countrySearch.Check(r.Context()) != nil {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			reply(w, page)
			return
		}
		nativeIDs := []string{}
		distances := map[string]float64{}
		for i, id := range ids {
			parts := strings.Split(id, ":")
			if len(parts) != 3 || !featureID.MatchString(id) {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			nativeIDs = append(nativeIDs, strings.ToUpper(parts[1][:1])+parts[2])
			distances[id] = candidates[i].distance
		}
		page, e := s.countrySearch.Query(r.Context(), "/lookup", url.Values{"osm_ids": {strings.Join(nativeIDs, ",")}})
		if e != nil {
			issue(w, 503, "SEARCH_UNAVAILABLE")
			return
		}
		for i := range page.Features {
			distance, ok := distances[page.Features[i].ID]
			if !ok {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			page.Features[i].Distance = &distance
		}
		sort.Slice(page.Features, func(i, j int) bool {
			a, b := page.Features[i], page.Features[j]
			if *a.Distance == *b.Distance {
				return a.ID < b.ID
			}
			return *a.Distance < *b.Distance
		})
		reply(w, page)
		return
	}
	reply(w, s.page(ids))
}
