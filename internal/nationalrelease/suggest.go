package nationalrelease

import (
	"context"
	"encoding/json"
	"errors"
	"math"
	"net/http"
	"net/url"
	"strconv"
	"time"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/postalgeometry"
	"mapsservice.local/maps/internal/suggest"
)

// suggestSlots bounds type-ahead on its own, so typing never takes a search slot.
const suggestSlots = 16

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

// suggestions answers one type-ahead request and writes one log line for it. The line never carries what was typed,
// the bias point or anything found (docs/development/TELEMETRY.md).
func (s *searchService) suggestions(w http.ResponseWriter, r *http.Request) {
	started := time.Now()
	stage, status, results, cause := "method", http.StatusOK, 0, ""
	defer func() {
		fields := []any{"operation", "suggest", "stage", stage, "duration_seconds", time.Since(started).Seconds(), "results", results, "status", status}
		if id := w.Header().Get("X-Request-ID"); id != "" {
			fields = append(fields, "request_id", id)
		}
		if cause != "" {
			log.Warn("suggest_request", append(fields, "error_kind", cause)...)
			return
		}
		log.Info("suggest_request", fields...)
	}()
	refuse := func(code int, public, kind string) {
		status, cause = code, kind
		issue(w, code, public)
	}
	if r.Method != "GET" {
		refuse(http.StatusMethodNotAllowed, "METHOD_NOT_ALLOWED", "request_rejected")
		return
	}
	stage = "gate"
	select {
	case s.suggestGate <- struct{}{}:
		defer func() { <-s.suggestGate }()
	default:
		refuse(http.StatusTooManyRequests, "SEARCH_BUSY", "capacity_busy")
		return
	}
	stage = "parameters"
	query, code := suggestQuery(r.URL.RawQuery)
	if code != "" {
		refuse(http.StatusBadRequest, code, "request_rejected")
		return
	}
	stage = "index"
	items, e := s.suggest.Suggest(r.Context(), query, s.postal.pinLookup(r.Context()))
	switch {
	case errors.Is(e, suggest.ErrQuery):
		refuse(http.StatusBadRequest, "INVALID_QUERY", "request_rejected")
		return
	case e != nil:
		kind := "index_unavailable"
		if r.Context().Err() != nil {
			kind = "request_cancelled"
		} else if s.suggest == nil {
			kind = "index_not_configured"
		}
		refuse(http.StatusServiceUnavailable, "SUGGEST_UNAVAILABLE", kind)
		return
	}
	if items == nil {
		items = []suggest.Item{}
	}
	stage, results = "complete", len(items)
	reply(w, suggestPage{Release: s.geocoder.release, Suggestions: items})
}

// suggestQuery reads the parameters; the second result is the refusal code.
func suggestQuery(raw string) (suggest.Query, string) {
	none := suggest.Query{}
	q, e := url.ParseQuery(raw)
	if e != nil {
		return none, "MALFORMED_REQUEST"
	}
	for k, v := range q {
		switch k {
		case "q", "lon", "lat", "limit", "lang":
		default:
			return none, "MALFORMED_REQUEST"
		}
		if len(v) != 1 {
			return none, "MALFORMED_REQUEST"
		}
	}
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
