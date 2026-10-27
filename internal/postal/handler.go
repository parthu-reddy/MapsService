package postal

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/http"
	"strconv"
	"strings"

	"mapsservice.local/maps/internal/platform/httpapi"
)

func Handler(store *Store) http.Handler {
	mux := http.NewServeMux()
	lookup := func(kind string) http.HandlerFunc {
		return func(w http.ResponseWriter, r *http.Request) {
			op := httpapi.PostalLookup
			switch kind {
			case "geometry":
				op = httpapi.PostalGeometry
			case "neighbors":
				op = httpapi.PostalNeighbors
			}
			httpapi.Observe(r, op)
			if !httpapi.Method(w, r, "GET") {
				return
			}
			allowed := []string{"release_id"}
			if kind == "neighbors" {
				allowed = append(allowed, "include_corners", "include_geometry", "format", "limit", "cursor")
			}
			if httpapi.RejectQuery(w, r, allowed...) {
				return
			}
			options := PageOptions{Limit: DefaultPageLimit}
			if kind == "neighbors" {
				q := r.URL.Query()
				bad := false
				for name, dst := range map[string]*bool{"include_corners": &options.Corners, "include_geometry": &options.Inline} {
					if q.Has(name) {
						if q.Get(name) != "true" && q.Get(name) != "false" {
							bad = true
						}
						*dst = q.Get(name) == "true"
					}
				}
				if q.Has("limit") {
					n, e := strconv.Atoi(q.Get("limit"))
					if e != nil || strconv.Itoa(n) != q.Get("limit") || n < 1 || n > CandidateLimit {
						bad = true
					}
					options.Limit = n
				}
				if options.Inline && q.Get("format") != "geojson" || !options.Inline && q.Has("format") || q.Has("cursor") && q.Get("cursor") == "" {
					bad = true
				}
				options.Cursor = q.Get("cursor")
				if len(options.Cursor) > 1024 {
					bad = true
				}
				if bad {
					httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Use limit 1–128, boolean flags and format=geojson with include_geometry=true.")
					return
				}
			}
			if r.PathValue("country") != "IN" {
				httpapi.Fail(w, r, 404, "UNSUPPORTED_COUNTRY", "This country is not supported.")
				return
			}
			code := r.PathValue("code")
			if !ValidCode(code) {
				httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Provide six ASCII digits as postal code.")
				return
			}
			if !available(w, r, store) {
				return
			}
			var v any
			var err error
			switch kind {
			case "geometry":
				v, err = store.Geometry(r.Context(), code)
			case "neighbors":
				v, err = store.NeighborPage(r.Context(), code, options)
			default:
				v, err = store.Lookup(r.Context(), code)
			}
			respond(w, r, v, err, kind == "geometry" || options.Inline)
		}
	}
	mux.HandleFunc("/api/v1/countries/{country}/postal-codes/{code}", lookup("code"))
	mux.HandleFunc("/api/v1/countries/{country}/postal-codes/{code}/geometry", lookup("geometry"))
	mux.HandleFunc("/api/v1/countries/{country}/postal-codes/{code}/neighbors", lookup("neighbors"))
	point := func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.PostalPoint)
		if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r, "lon", "lat", "release_id") {
			return
		}
		if c := r.PathValue("country"); c != "" && c != "IN" {
			httpapi.Fail(w, r, 404, "UNSUPPORTED_COUNTRY", "This country is not supported.")
			return
		}
		q := r.URL.Query()
		lon, e1 := strconv.ParseFloat(q.Get("lon"), 64)
		lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
		p := httpapi.Coordinate{Longitude: &lon, Latitude: &lat}
		if e1 != nil || e2 != nil || !p.Valid() {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Provide finite lon and lat within coordinate ranges.")
			return
		}
		if !available(w, r, store) {
			return
		}
		v, err := store.AtPoint(r.Context(), lon, lat)
		respond(w, r, v, err, false)
	}
	mux.HandleFunc("/api/v1/countries/{country}/postal-codes/at-point", point)
	// Kept for existing first-party clients; explicitly fixed to IN.
	mux.HandleFunc("/api/v1/postal-codes/at-point", point)
	mux.HandleFunc("/", httpapi.NotFound)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		mux.ServeHTTP(w, r)
	})
}
func available(w http.ResponseWriter, r *http.Request, s *Store) bool {
	w.Header().Set("Cache-Control", "no-store")
	if s == nil {
		httpapi.Fail(w, r, 503, "DATA_RELEASE_UNAVAILABLE", "Postal lookup is unavailable until a validated data release is configured.")
		return false
	}
	if q := r.URL.Query(); q.Has("release_id") && q.Get("release_id") != s.release {
		httpapi.Fail(w, r, 409, "RELEASE_MISMATCH", "Request the configured postal release.")
		return false
	}
	return true
}
func respond(w http.ResponseWriter, r *http.Request, v any, err error, geometry bool) {
	if err != nil {
		var i *Issue
		if !errors.As(err, &i) {
			i = &Issue{503, "POSTAL_UNAVAILABLE"}
		}
		message := "Postal data is unavailable for this request."
		if i.Code == "TOO_COMPLEX" {
			message = "Reduce the page limit or request individual geometry details; the canonical response exceeds its budget."
		}
		if i.Code == "RELEASE_MISMATCH" {
			message = "The postal boundary, adjacency or cursor context does not match the configured release. Request the current release."
		}
		httpapi.Fail(w, r, i.Status, i.Code, message)
		return
	}
	body, err := json.Marshal(v)
	if err != nil {
		httpapi.Fail(w, r, 503, "POSTAL_UNAVAILABLE", "Postal data could not be encoded.")
		return
	}
	if len(body) > OutputLimit {
		httpapi.Fail(w, r, 422, "TOO_COMPLEX", "Request a smaller detail; the canonical response exceeds the output budget.")
		return
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	if geometry {
		w.Header().Set("Content-Type", "application/geo+json; charset=utf-8")
		h := sha256.Sum256(body)
		etag := `"` + hex.EncodeToString(h[:]) + `"`
		w.Header().Set("ETag", etag)
		for _, tag := range strings.Split(r.Header.Get("If-None-Match"), ",") {
			if tag = strings.TrimSpace(tag); tag == "*" || strings.TrimPrefix(tag, "W/") == etag {
				w.WriteHeader(http.StatusNotModified)
				return
			}
		}
	}
	w.WriteHeader(200)
	_, _ = w.Write(body)
}
