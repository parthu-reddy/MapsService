package businessplaces

import (
	"net/http"
	"net/url"
	"slices"
	"strconv"
	"unicode/utf8"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/suggest"
)

const (
	mostNamed = 10
	fewNamed  = 3 // what the search bar shows first
)

// Answer holds our places of a view, for a name, or for an open place.
type Answer struct {
	Places []Place `json:"places"`
	Total  int     `json:"total"`
	// State is "list_kept" while a whole list was suddenly short and the older copy stays; else "current".
	State string `json:"state"`
}

// ServeHTTP answers one of ?bbox=west,south,east,north  ?q=name[&lon=&lat=]  ?open=<id in the open map data>.
func (k *Keeper) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	httpapi.Observe(r, httpapi.BusinessPlaces)
	w.Header().Set("Cache-Control", "no-store")
	if !httpapi.Method(w, r, http.MethodGet) {
		return
	}
	bad := func(status int, code string) { httpapi.Fail(w, r, status, code, "The request is unavailable.") }
	q, err := url.ParseQuery(r.URL.RawQuery)
	if err != nil || len(r.URL.RawQuery) > 1024 {
		bad(http.StatusBadRequest, "MALFORMED_REQUEST")
		return
	}
	kinds := 0
	for name, values := range q {
		if len(values) != 1 || !slices.Contains([]string{"bbox", "q", "open", "lon", "lat", "limit"}, name) {
			bad(http.StatusBadRequest, "MALFORMED_REQUEST")
			return
		}
		if name == "bbox" || name == "q" || name == "open" {
			kinds++
		}
	}
	most, limit := suggest.MaxShown, suggest.MaxShown
	if q.Has("q") {
		most, limit = mostNamed, fewNamed
	}
	if q.Has("limit") {
		if limit, err = strconv.Atoi(q.Get("limit")); err != nil || limit < 1 || limit > most {
			bad(http.StatusBadRequest, "INVALID_LIMIT")
			return
		}
	}
	near, ok := point(q)
	box, boxed := suggest.ParseBox(q.Get("bbox"))
	named := utf8.RuneCountInString(suggest.Normalize(q.Get("q")))
	switch {
	case kinds != 1, !ok, near != nil && !q.Has("q"), q.Has("bbox") && !boxed, q.Has("open") && !openID.MatchString(q.Get("open")),
		q.Has("q") && (named < 2 || utf8.RuneCountInString(q.Get("q")) > 200):
		bad(http.StatusBadRequest, "MALFORMED_REQUEST")
		return
	case boxed && box.TooWide():
		bad(http.StatusUnprocessableEntity, "ZOOM_IN")
		return
	}
	if k == nil || k.old() {
		w.Header().Set("Retry-After", "60")
		bad(http.StatusServiceUnavailable, "PLACES_UNAVAILABLE")
		return
	}
	have := k.view.Load()
	answer := Answer{State: "current"}
	if have.state.Refused != nil {
		answer.State = "list_kept"
	}
	switch {
	case boxed:
		answer.Places, answer.Total = have.inBox(box, limit)
	case q.Has("q"):
		answer.Places, answer.Total = have.named(q.Get("q"), near, limit)
	default:
		answer.Places = have.linked(q.Get("open"))
		answer.Total = len(answer.Places)
	}
	w.Header().Set("Cache-Control", "public, max-age=30")
	httpapi.JSON(w, http.StatusOK, answer)
}

func point(q url.Values) (*[2]float64, bool) {
	if !q.Has("lon") && !q.Has("lat") {
		return nil, true
	}
	lon, e1 := strconv.ParseFloat(q.Get("lon"), 64)
	lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
	if e1 != nil || e2 != nil || !(lon >= -180 && lon <= 180 && lat >= -90 && lat <= 90) {
		return nil, false
	}
	return &[2]float64{lon, lat}, true
}
