package nationalrelease

import (
	"context"
	"encoding/json"
	"errors"
	"math"
	"net/http"
	"net/url"
	"slices"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/postalgeometry"
	"mapsservice.local/maps/internal/suggest"
)

// Type-ahead and the places on the map each have their own bound, so neither takes a search slot or the other's.
const (
	suggestSlots = 16
	placesSlots  = 16
)

// openSuggest opens the configured type-ahead index, or nothing when none is configured. A configured index that is
// wrong, or was built from another source than the graph, refuses startup.
func openSuggest(ctx context.Context, c *suggest.Config, sourceSHA string) (*suggest.Index, error) {
	if c == nil {
		return nil, nil
	}
	index, e := suggest.Open(ctx, *c)
	if e != nil {
		return nil, e
	}
	if index.Manifest().Source != sourceSHA {
		index.Close()
		return nil, ErrInvalid
	}
	return index, nil
}

type suggestPage struct {
	Release     discovery.Release `json:"release"`
	Suggestions []suggest.Item    `json:"suggestions"`
	Exhaustive  bool              `json:"exhaustive"`
}

// refusal is why a read of the index has no answer: what the caller is told, and the cause for the log.
type refusal struct {
	status       int
	code, reason string
}

// fromIndex answers one read of the index behind its own gate and writes one log line for it. The line never carries
// what was typed, a point or box of the map, or anything found (docs/development/TELEMETRY.md).
func (s *searchService) fromIndex(w http.ResponseWriter, r *http.Request, operation string, gate chan struct{}, read func(q url.Values) (any, int, *refusal)) {
	started := time.Now()
	stage, status, results, cause := "method", http.StatusOK, 0, ""
	defer func() {
		fields := []any{"operation", operation, "stage", stage, "duration_seconds", time.Since(started).Seconds(), "results", results, "status", status}
		if id := w.Header().Get("X-Request-ID"); id != "" {
			fields = append(fields, "request_id", id)
		}
		if cause != "" {
			log.Warn(operation+"_request", append(fields, "error_kind", cause)...)
			return
		}
		log.Info(operation+"_request", fields...)
	}()
	refuse := func(no refusal) {
		status, cause = no.status, no.reason
		issue(w, no.status, no.code)
	}
	if r.Method != "GET" {
		refuse(refusal{http.StatusMethodNotAllowed, "METHOD_NOT_ALLOWED", "request_rejected"})
		return
	}
	stage = "gate"
	select {
	case gate <- struct{}{}:
		defer func() { <-gate }()
	default:
		refuse(refusal{http.StatusTooManyRequests, "SEARCH_BUSY", "capacity_busy"})
		return
	}
	stage = "parameters"
	q, e := url.ParseQuery(r.URL.RawQuery)
	if e != nil {
		refuse(refusal{http.StatusBadRequest, "MALFORMED_REQUEST", "request_rejected"})
		return
	}
	body, found, no := read(q)
	if no != nil {
		if no.status == http.StatusServiceUnavailable {
			stage = "index"
			if r.Context().Err() != nil {
				no.reason = "request_cancelled"
			} else if s.suggest == nil {
				no.reason = "index_not_configured"
			}
		}
		refuse(*no)
		return
	}
	stage, results = "complete", found
	httpapi.Reply(w, body)
}

func (s *searchService) suggestions(w http.ResponseWriter, r *http.Request) {
	s.fromIndex(w, r, "suggest", s.suggestGate, func(q url.Values) (any, int, *refusal) {
		query, code := suggestQuery(q)
		if code != "" {
			return nil, 0, &refusal{http.StatusBadRequest, code, "request_rejected"}
		}
		items, e := s.suggest.Suggest(r.Context(), query, s.postal.pinLookup(r.Context()))
		switch {
		case errors.Is(e, suggest.ErrQuery):
			return nil, 0, &refusal{http.StatusBadRequest, "INVALID_QUERY", "request_rejected"}
		case e != nil:
			return nil, 0, &refusal{http.StatusServiceUnavailable, "SUGGEST_UNAVAILABLE", "index_unavailable"}
		}
		if items == nil {
			items = []suggest.Item{}
		}
		return suggestPage{Release: s.geocoder.release, Suggestions: items}, len(items), nil
	})
}

type placesPage struct {
	Release discovery.Release `json:"release"`
	Places  []suggest.Shown   `json:"places"`
	Total   int               `json:"total"` // of the asked groups in the box; Places holds the best of them
}

// placesInView answers which places a part of the map holds.
func (s *searchService) placesInView(w http.ResponseWriter, r *http.Request) {
	s.fromIndex(w, r, "places", s.placesGate, func(q url.Values) (any, int, *refusal) {
		rejected := func(status int, code string) (any, int, *refusal) {
			return nil, 0, &refusal{status, code, "request_rejected"}
		}
		if !once(q, "bbox", "groups", "limit", "lang") {
			return rejected(http.StatusBadRequest, "MALFORMED_REQUEST")
		}
		box, ok := boxOf(q.Get("bbox"))
		if !ok {
			return rejected(http.StatusBadRequest, "MALFORMED_REQUEST")
		}
		if box.TooWide() {
			return rejected(http.StatusUnprocessableEntity, "ZOOM_IN")
		}
		limit := suggest.MaxShown
		if q.Has("limit") {
			var e error
			if limit, e = strconv.Atoi(q.Get("limit")); e != nil || limit < 1 || limit > suggest.MaxShown {
				return rejected(http.StatusBadRequest, "INVALID_LIMIT")
			}
		}
		languages, e := discovery.Languages(language(q.Get("lang")))
		if e != nil {
			return rejected(http.StatusBadRequest, "MALFORMED_REQUEST")
		}
		var groups []string
		if q.Has("groups") {
			groups = strings.Split(q.Get("groups"), ",")
		}
		places, total, e := s.suggest.InView(r.Context(), box, groups, limit, languages)
		switch {
		case errors.Is(e, suggest.ErrQuery):
			return rejected(http.StatusBadRequest, "UNKNOWN_GROUP")
		case e != nil:
			return nil, 0, &refusal{http.StatusServiceUnavailable, "PLACES_UNAVAILABLE", "index_unavailable"}
		}
		return placesPage{s.geocoder.release, places, total}, len(places), nil
	})
}

// boxOf reads "west,south,east,north" in degrees.
func boxOf(raw string) (suggest.Box, bool) {
	parts := strings.Split(raw, ",")
	if len(parts) != 4 {
		return suggest.Box{}, false
	}
	var v [4]float64
	for i, part := range parts {
		var e error
		if v[i], e = strconv.ParseFloat(part, 64); e != nil {
			return suggest.Box{}, false
		}
	}
	box := suggest.Box{West: v[0], South: v[1], East: v[2], North: v[3]}
	return box, box.Valid()
}

// once reports that only the known parameters are given, each once.
func once(q url.Values, known ...string) bool {
	for k, v := range q {
		if !slices.Contains(known, k) || len(v) != 1 {
			return false
		}
	}
	return true
}

// suggestQuery reads the parameters; the second result is the refusal code.
func suggestQuery(q url.Values) (suggest.Query, string) {
	none := suggest.Query{}
	if !once(q, "q", "lon", "lat", "limit", "lang") {
		return none, "MALFORMED_REQUEST"
	}
	var e error
	out := suggest.Query{Text: q.Get("q"), Limit: 8}
	var ok bool
	if out.Bias, ok = biasPoint(q); !ok {
		return none, "MALFORMED_REQUEST"
	}
	if q.Has("limit") {
		if out.Limit, e = strconv.Atoi(q.Get("limit")); e != nil || out.Limit < 1 || out.Limit > suggest.MaxLimit {
			return none, "INVALID_LIMIT"
		}
	}
	if out.Languages, e = discovery.Languages(q.Get("lang")); e != nil {
		return none, "MALFORMED_REQUEST"
	}
	if out.Languages == nil {
		out.Languages = []string{"en"}
	}
	return out, ""
}

// biasPoint reads the optional lon and lat that only rank results; false when they are not a point.
func biasPoint(q url.Values) (*[2]float64, bool) {
	if !q.Has("lon") && !q.Has("lat") {
		return nil, true
	}
	lon, e1 := strconv.ParseFloat(q.Get("lon"), 64)
	lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
	// The comparisons are false for NaN, and the bounds exclude the infinities.
	if e1 != nil || e2 != nil || !(math.Abs(lon) <= 180 && math.Abs(lat) <= 90) {
		return nil, false
	}
	return &[2]float64{lon, lat}, true
}

// pinLookup places a typed PIN from this release's boundaries: the centre of its bounds when that lies inside the
// area, otherwise the first vertex of its outline.
func (p *postalService) pinLookup(ctx context.Context) suggest.PINLookup {
	return func(code string) (float64, float64, string, bool) {
		if p.geometry == nil {
			return 0, 0, "", false
		}
		row, ok := p.geometry.Row(code)
		if !ok {
			return 0, 0, "", false
		}
		geometry, e := p.geometry.Read(ctx, code)
		if e != nil {
			log.Warn("suggest_pin_unavailable", "operation", "suggest", "stage", "pin", "error_kind", "postal_unavailable")
			return 0, 0, "", false
		}
		lon, lat := (row.Bounds[0]+row.Bounds[2])/2, (row.Bounds[1]+row.Bounds[3])/2
		if inside, _ := postalgeometry.Contains(geometry, lon, lat); !inside {
			if lon, lat, ok = firstVertex(geometry); !ok {
				return 0, 0, "", false
			}
		}
		return lon, lat, "PIN code", true
	}
}

// firstVertex is the first point of the first outer ring.
func firstVertex(geometry json.RawMessage) (float64, float64, bool) {
	var g struct {
		Type        string          `json:"type"`
		Coordinates json.RawMessage `json:"coordinates"`
	}
	if json.Unmarshal(geometry, &g) != nil {
		return 0, 0, false
	}
	var polygons [][][][]float64
	if g.Type == "Polygon" {
		var polygon [][][]float64
		if json.Unmarshal(g.Coordinates, &polygon) != nil {
			return 0, 0, false
		}
		polygons = [][][][]float64{polygon}
	} else if json.Unmarshal(g.Coordinates, &polygons) != nil {
		return 0, 0, false
	}
	if len(polygons) == 0 || len(polygons[0]) == 0 || len(polygons[0][0]) == 0 || len(polygons[0][0][0]) < 2 {
		return 0, 0, false
	}
	return polygons[0][0][0][0], polygons[0][0][0][1], true
}
