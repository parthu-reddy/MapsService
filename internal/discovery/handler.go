package discovery

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/searchindex"
)

// Native is fixed to the private candidate's Unix DB and loopback Nominatim.
// It has no caller-selectable engine URL, provider or native query parameters.
type Native struct {
	Root     *os.Root
	Expected string
}

func (n Native) query(parent context.Context, q string, center *[2]float64, limit int) ([]string, searchindex.Proof, error) {
	ctx, cancel := context.WithTimeout(parent, 8*time.Second)
	defer cancel()
	proof, e := searchindex.Probe(ctx, n.Root, n.Expected)
	if e != nil {
		return nil, proof, problem(503, "SEARCH_UNAVAILABLE")
	}
	v := url.Values{"format": {"jsonv2"}, "limit": {strconv.Itoa(limit)}, "addressdetails": {"0"}}
	path := "/search"
	v.Set("q", q)
	if center != nil {
		path = "/reverse"
		v.Del("q")
		v.Del("limit")
		v.Set("lon", strconv.FormatFloat(center[0], 'g', -1, 64))
		v.Set("lat", strconv.FormatFloat(center[1], 'g', -1, 64))
	}
	req, _ := http.NewRequestWithContext(ctx, "GET", "http://127.0.0.1:8080"+path+"?"+v.Encode(), nil)
	transport := &http.Transport{Proxy: nil, DialContext: (&net.Dialer{Timeout: time.Second}).DialContext, MaxConnsPerHost: 1, MaxResponseHeaderBytes: 8192, ResponseHeaderTimeout: 2 * time.Second}
	defer transport.CloseIdleConnections()
	c := &http.Client{Transport: transport, Timeout: 3 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	res, e := c.Do(req)
	if e != nil {
		return nil, proof, problem(503, "SEARCH_UNAVAILABLE")
	}
	defer res.Body.Close()
	if res.StatusCode != 200 || !strings.HasPrefix(res.Header.Get("Content-Type"), "application/json") {
		return nil, proof, problem(503, "SEARCH_UNAVAILABLE")
	}
	b, e := io.ReadAll(io.LimitReader(res.Body, ResponseBytes+1))
	if e != nil || len(b) > ResponseBytes {
		return nil, proof, problem(503, "SEARCH_UNAVAILABLE")
	}
	ids, e := nativeIdentities(b, center != nil, limit)
	return ids, proof, e
}

func nativeIdentities(b []byte, reverse bool, limit int) ([]string, error) {
	type row struct {
		Type     string `json:"osm_type"`
		ID       int64  `json:"osm_id"`
		Error    string `json:"error"`
		Category string `json:"category"`
		Kind     string `json:"type"`
		Rank     int    `json:"place_rank"`
	}
	var rows []row
	if reverse {
		var r row
		if json.Unmarshal(b, &r) != nil {
			return nil, problem(503, "SEARCH_UNAVAILABLE")
		}
		if r.Error == "" {
			rows = append(rows, r)
		}
	} else if json.Unmarshal(b, &rows) != nil || len(rows) > limit {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	ids := []string{}
	seen := map[string]bool{}
	for _, r := range rows {
		// Native country reference data can provide a reverse fallback without
		// an OSM identity. It is not part of the owned source projection and must
		// never become an invented address/feature. Recognize only this exact
		// documented native class; malformed/other missing IDs still fail closed.
		if reverse && r.Type == "" && r.ID == 0 && r.Category == "place" && r.Kind == "country" && r.Rank == 4 {
			continue
		}
		id := "osm:" + r.Type + ":" + strconv.FormatInt(r.ID, 10)
		if !featureID.MatchString(id) {
			return nil, problem(503, "SEARCH_UNAVAILABLE")
		}
		if !seen[id] {
			ids = append(ids, id)
			seen[id] = true
		}
	}
	return ids, nil
}
func (s *Store) geocode(ctx context.Context, n Native, q string, p *[2]float64, limit int) (any, error) {
	if s == nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	if p != nil {
		_, e := s.read(ctx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
			var inside bool
			e := tx.QueryRow(ctx, `SELECT public.ST_Covers(coverage,public.ST_SetSRID(public.ST_MakePoint($2,$3),4326)) FROM spatial.discovery_releases WHERE id=$1`, r.ID, p[0], p[1]).Scan(&inside)
			if e != nil {
				return nil, problem(503, "COVERAGE_UNAVAILABLE")
			}
			if !inside {
				return nil, problem(422, "OUT_OF_COVERAGE")
			}
			return nil, nil
		})
		if e != nil {
			return nil, e
		}
	}
	if n.Root == nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	ids, proof, e := n.query(ctx, q, p, limit)
	if e != nil {
		return nil, e
	}
	return s.read(ctx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
		if proof.Release != r.Index || proof.Source != r.SourceSHA {
			return nil, problem(409, "SOURCE_CONTEXT_MISMATCH")
		}
		page := Page{Release: r, Features: []Feature{}}
		for _, id := range ids {
			f, e := scan(tx.QueryRow(ctx, `SELECT `+projection+` FROM spatial.discovery_features f JOIN spatial.discovery_releases r ON r.id=f.release_id WHERE f.release_id=$1 AND f.feature_id=$2`, r.ID, id), false)
			if errors.Is(e, pgx.ErrNoRows) {
				continue
			}
			if e != nil {
				return nil, problem(503, "SEARCH_UNAVAILABLE")
			}
			if f.Supported {
				page.Features = append(page.Features, f)
			}
		}
		return page, nil
	})
}

type Postal interface {
	Lookup(context.Context, string) (any, error)
	AtPoint(context.Context, float64, float64) (any, error)
}
type Service struct {
	Store   *Store
	Postal  Postal
	Native  Native
	English *EnglishIndex // Explicit inactive operator composition; nil keeps native ranking.
}

func (s Service) Search(ctx context.Context, raw string, limit int) (any, error) {
	p, e := Parse(raw)
	if e != nil {
		return nil, e
	}
	if limit < 1 || limit > PageLimit {
		return nil, problem(422, "TOO_COMPLEX")
	}
	switch p.Kind {
	case "content":
		return nil, problem(503, "PRIVATE_SEARCH_UNAVAILABLE")
	case "pin":
		if s.Postal == nil {
			return nil, problem(503, "POSTAL_UNAVAILABLE")
		}
		v, e := s.Postal.Lookup(ctx, p.Text)
		return map[string]any{"kind": "pin", "postal": v}, e
	case "coordinate":
		if s.Postal == nil {
			return nil, problem(503, "POSTAL_UNAVAILABLE")
		}
		v, e := s.Postal.AtPoint(ctx, p.Lon, p.Lat)
		return map[string]any{"kind": "coordinate", "location": map[string]float64{"lon": p.Lon, "lat": p.Lat}, "postal": v}, e
	default:
		fetchLimit := limit
		if s.English != nil {
			fetchLimit = PageLimit
		}
		v, err := s.Store.geocode(ctx, s.Native, p.Text, nil, fetchLimit)
		if err != nil || s.English == nil {
			return v, err
		}
		return s.Store.english(ctx, s.English, v.(Page), p.Text, limit)
	}
}

// Handler is an explicit engineering composition; no product service mounts it.
// Protected search is deliberately unavailable until its owning ACL integration.
func Handler(s Service) http.Handler {
	m := http.NewServeMux()
	capacity := make(chan struct{}, 4)
	reply := func(w http.ResponseWriter, r *http.Request, v any, e error) {
		w.Header().Set("Cache-Control", "private, no-store")
		if e != nil {
			status, code := 503, "SEARCH_UNAVAILABLE"
			var d *Issue
			var p *postal.Issue
			if errors.As(e, &d) {
				status, code = d.Status, d.Code
			} else if errors.As(e, &p) {
				status, code = p.Status, p.Code
			}
			httpapi.Fail(w, r, status, code, "The discovery request could not be completed.")
			return
		}
		b, e := json.Marshal(v)
		if e != nil || len(b) > ResponseBytes {
			httpapi.Fail(w, r, 422, "TOO_COMPLEX", "The result exceeds the response budget.")
			return
		}
		httpapi.JSON(w, 200, v)
	}
	wrap := func(allowed []string, fn func(*http.Request) (any, error)) http.HandlerFunc {
		return func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Cache-Control", "private, no-store")
			if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r, append(allowed, "lang")...) {
				return
			}
			prefs, e := Languages(r.URL.Query().Get("lang"))
			if e != nil {
				reply(w, r, nil, e)
				return
			}
			v, e := fn(r)
			method := "owned_feature_details"
			switch r.URL.Path {
			case "/api/v1/search":
				method = "native_forward_candidates"
			case "/api/v1/reverse":
				method = "native_nearest_suitable_source"
			case "/api/v1/pois":
				method = "owned_poi_subset"
			}
			reply(w, r, present(v, prefs, method), e)
		}
	}
	limit := func(r *http.Request) (int, error) {
		v := r.URL.Query().Get("limit")
		if v == "" {
			return 10, nil
		}
		n, e := strconv.Atoi(v)
		if e != nil || strconv.Itoa(n) != v {
			return 0, problem(400, "INVALID_LIMIT")
		}
		return n, nil
	}
	m.HandleFunc("/api/v1/search", wrap([]string{"q", "limit"}, func(r *http.Request) (any, error) {
		n, e := limit(r)
		if e != nil {
			return nil, e
		}
		return s.Search(r.Context(), r.URL.Query().Get("q"), n)
	}))
	m.HandleFunc("/api/v1/reverse", wrap([]string{"lon", "lat"}, func(r *http.Request) (any, error) {
		q := r.URL.Query()
		lon, e := strconv.ParseFloat(q.Get("lon"), 64)
		lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
		if e != nil || e2 != nil || !point(lon, lat) {
			return nil, problem(400, "INVALID_COORDINATES")
		}
		return s.Store.geocode(r.Context(), s.Native, "", &[2]float64{lon, lat}, 1)
	}))
	m.HandleFunc("/api/v1/features/{id}", wrap(nil, func(r *http.Request) (any, error) {
		if s.Store == nil {
			return nil, problem(503, "SEARCH_UNAVAILABLE")
		}
		return s.Store.Detail(r.Context(), r.PathValue("id"))
	}))
	m.HandleFunc("/api/v1/pois", wrap([]string{"category", "bbox", "lon", "lat", "radius_m", "limit", "cursor"}, func(r *http.Request) (any, error) {
		v := r.URL.Query()
		n, e := limit(r)
		if e != nil {
			return nil, e
		}
		prefs, _ := Languages(v.Get("lang"))
		q := POIQuery{Language: strings.Join(prefs, ","), Category: v.Get("category"), Limit: n, Cursor: v.Get("cursor")}
		if v.Has("bbox") {
			parts := strings.Split(v.Get("bbox"), ",")
			if len(parts) != 4 {
				return nil, problem(400, "INVALID_POI_QUERY")
			}
			var b [4]float64
			for i, p := range parts {
				b[i], e = strconv.ParseFloat(p, 64)
				if e != nil {
					return nil, problem(400, "INVALID_POI_QUERY")
				}
			}
			q.BBox = &b
		}
		if v.Has("lon") || v.Has("lat") || v.Has("radius_m") {
			lon, e1 := strconv.ParseFloat(v.Get("lon"), 64)
			lat, e2 := strconv.ParseFloat(v.Get("lat"), 64)
			radius, e3 := strconv.ParseFloat(v.Get("radius_m"), 64)
			if e1 != nil || e2 != nil || e3 != nil {
				return nil, problem(400, "INVALID_POI_QUERY")
			}
			q.Center = &[2]float64{lon, lat}
			q.Radius = radius
		}
		if v.Has("cursor") && q.Cursor == "" {
			return nil, problem(400, "INVALID_CURSOR")
		}
		return s.Store.POIs(r.Context(), q)
	}))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "private, no-store")
		select {
		case capacity <- struct{}{}:
			defer func() { <-capacity }()
		default:
			httpapi.Fail(w, r, 429, "SEARCH_BUSY", "Discovery capacity is busy.")
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 8*time.Second)
		defer cancel()
		m.ServeHTTP(w, r.WithContext(ctx))
	})
}
