package nationalrelease

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"math"
	"net"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"strconv"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/suggest"
)

// SearchConfig pins the national Nominatim build (scripts/deploy/national_search.py seal writes the manifest) and
// names the engine that serves it. The engine container refuses to start unless its database marker carries the same
// source and recipe hashes as this manifest (deploy/nominatim-serve.sh).
type SearchConfig struct {
	EngineURL   string `json:"engine_url"`
	Manifest    string `json:"manifest"`
	ManifestSHA string `json:"manifest_sha256"`
}

// SearchManifest is the sealed description of one national Nominatim build.
type SearchManifest struct {
	Version       int    `json:"version"`
	SourceSHA     string `json:"source_sha256"`
	RecipeSHA     string `json:"recipe_sha256"`
	EngineVersion string `json:"engine_version"`
	PlacexRows    int64  `json:"placex_rows"`
	SearchRows    int64  `json:"search_name_rows"`
	DatabaseBytes int64  `json:"database_bytes"`
}

// EngineVersion is the Nominatim release the pinned engine image runs.
const EngineVersion = "5.3.2"

var (
	errEngine = errors.New("SEARCH_ENGINE_UNAVAILABLE")
	osmType   = map[string]string{"node": "N", "way": "W", "relation": "R"}
	// addressKeys maps Nominatim's address parts to the OSM address keys the browser labels. Parts not listed (country
	// codes, ISO subdivision codes) are not shown.
	addressKeys = map[string]string{"house_number": "addr:housenumber", "road": "addr:street", "neighbourhood": "addr:neighbourhood",
		"suburb": "addr:suburb", "city_district": "addr:city_district", "city": "addr:city", "town": "addr:city", "village": "addr:city",
		"state_district": "addr:district", "county": "addr:county", "state": "addr:state", "postcode": "addr:postcode", "country": "addr:country"}
)

func validSearch(c SearchConfig) bool {
	u, e := url.Parse(c.EngineURL)
	return e == nil && u.Scheme == "http" && u.Host != "" && u.Path == "" && u.User == nil && u.RawQuery == "" &&
		absolute(c.Manifest) && digestPattern.MatchString(c.ManifestSHA)
}

// geocoder answers address, place and POI search from the national Nominatim engine in the browser's search page
// shape (apps/web/src/map/discovery.ts checkSearchPage).
type geocoder struct {
	engine   *url.URL
	client   *http.Client
	manifest SearchManifest
	release  discovery.Release
}

func openGeocoder(ctx context.Context, c SearchConfig, sourceSHA string) (*geocoder, error) {
	raw, e := os.ReadFile(c.Manifest)
	if e != nil || len(raw) > 65536 || digest.Hex(raw) != c.ManifestSHA {
		return nil, ErrInvalid
	}
	var m SearchManifest
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&m) != nil || m.Version != 1 || m.SourceSHA != sourceSHA || !digestPattern.MatchString(m.RecipeSHA) || m.EngineVersion != EngineVersion || m.PlacexRows < 1 || m.SearchRows < 1 {
		return nil, ErrInvalid
	}
	u, _ := url.Parse(c.EngineURL)
	transport := &http.Transport{Proxy: nil, DialContext: (&net.Dialer{Timeout: time.Second}).DialContext, MaxIdleConnsPerHost: 8,
		ResponseHeaderTimeout: 5 * time.Second, MaxResponseHeaderBytes: 16384}
	g := &geocoder{engine: u, manifest: m, client: &http.Client{Transport: transport, Timeout: 6 * time.Second,
		CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}}
	id := uuidOf(c.ManifestSHA)
	g.release = discovery.Release{ID: id, Index: "sha256:" + c.ManifestSHA, SourceID: "osm-india-261018-nominatim", SourceSHA: sourceSHA,
		PreparedSHA: c.ManifestSHA, Coverage: uuidOf(sourceSHA)}
	// The engine starts after its database (deploy/nominatim-serve.sh); wait for it within the startup deadline.
	for {
		if e = g.Check(ctx); e == nil {
			return g, nil
		}
		select {
		case <-ctx.Done():
			return nil, errEngine
		case <-time.After(2 * time.Second):
		}
	}
}

func (g *geocoder) get(ctx context.Context, path string, q url.Values, dst any) error {
	u := *g.engine
	u.Path, u.RawQuery = path, q.Encode()
	req, e := http.NewRequestWithContext(ctx, "GET", u.String(), nil)
	if e != nil {
		return errEngine
	}
	res, e := g.client.Do(req)
	if e != nil {
		return errEngine
	}
	defer res.Body.Close()
	raw, e := io.ReadAll(io.LimitReader(res.Body, discovery.ResponseBytes+1))
	if e != nil || len(raw) > discovery.ResponseBytes || res.StatusCode != 200 || !strings.HasPrefix(res.Header.Get("Content-Type"), "application/json") {
		return errEngine
	}
	if json.Unmarshal(raw, dst) != nil {
		return errEngine
	}
	return nil
}

// Check is the engine's own readiness: Nominatim /status with the pinned version.
func (g *geocoder) Check(ctx context.Context) error {
	var s struct {
		Status  *int   `json:"status"`
		Version string `json:"software_version"`
	}
	if g.get(ctx, "/status", url.Values{"format": {"json"}}, &s) != nil || s.Status == nil || *s.Status != 0 || s.Version != EngineVersion {
		return errEngine
	}
	return nil
}

type place struct {
	OSMType  string            `json:"osm_type"`
	OSMID    int64             `json:"osm_id"`
	Lat      string            `json:"lat"`
	Lon      string            `json:"lon"`
	Category string            `json:"category"`
	Type     string            `json:"type"`
	Name     string            `json:"name"`
	Display  string            `json:"display_name"`
	Address  map[string]string `json:"address"`
	Error    string            `json:"error"`
	// Extratags is asked for by Lookup only. Its values are whatever OSM import kept, so they are not assumed text.
	Extratags map[string]any `json:"extratags"`
}

func (g *geocoder) page(rows []place, limit int) (discovery.Page, error) {
	p := discovery.Page{Release: g.release, Features: []discovery.Feature{}, Interpretation: &discovery.Interpretation{
		Method: "openstreetmap_nominatim", Confidence: "unassessed", Ambiguity: "not_resolved", CoverageRule: "full_canonical_geometry"}}
	seen := map[string]bool{}
	for _, r := range rows {
		f, ok, e := feature(r)
		if e != nil {
			return p, e
		}
		if !ok || seen[f.ID] {
			continue
		}
		seen[f.ID] = true
		p.Features = append(p.Features, f)
	}
	if len(p.Features) > limit {
		p.Features = p.Features[:limit]
	}
	return p, nil
}

// feature maps one Nominatim row. A row without an OSM identity (Nominatim's own country or postcode fallbacks) is
// skipped, never given an invented identity; a malformed row fails the whole answer.
func feature(r place) (discovery.Feature, bool, error) {
	if r.OSMType == "" && r.OSMID == 0 {
		return discovery.Feature{}, false, nil
	}
	if osmType[r.OSMType] == "" || r.OSMID < 1 {
		return discovery.Feature{}, false, errEngine
	}
	lon, e1 := strconv.ParseFloat(r.Lon, 64)
	lat, e2 := strconv.ParseFloat(r.Lat, 64)
	if e1 != nil || e2 != nil || math.Abs(lon) > 180 || math.Abs(lat) > 90 {
		return discovery.Feature{}, false, errEngine
	}
	osmID := strconv.FormatInt(r.OSMID, 10)
	f := discovery.Feature{ID: "osm:" + r.OSMType + ":" + osmID, OSMType: r.OSMType, OSMID: osmID, Names: map[string]string{}, Address: map[string]string{}}
	if r.Name != "" {
		name := r.Name
		f.Name = &name
	}
	if r.Category != "" && r.Type != "" {
		category := r.Category + ":" + r.Type
		f.Category, f.Group = &category, suggest.Group(category)
	}
	for k, v := range r.Address {
		if key := addressKeys[k]; key != "" && v != "" {
			if _, set := f.Address[key]; !set {
				f.Address[key] = v
			}
		}
	}
	text := r.Display
	if text == "" && f.Name != nil {
		text = *f.Name
	}
	if text == "" {
		text = f.ID
	}
	if len(text) > 4096 {
		text = text[:4096]
	}
	f.Label = &discovery.Label{Text: text, Basis: "openstreetmap_nominatim_display_name"}
	if india(lon, lat) {
		f.Geometry, _ = json.Marshal(map[string]any{"type": "Point", "coordinates": [2]float64{lon, lat}})
		f.GeometryStatus, f.Supported = "available", true
	} else {
		f.Geometry, f.GeometryStatus = json.RawMessage("null"), "outside_coverage"
	}
	return f, true, nil
}

var (
	phoneNumber = regexp.MustCompile(`^\+?\(?[0-9]([ .()-]*[0-9])*$`)
	// webAddress admits no user info and no escaped or punctuated host. The browser applies the same expression
	// (apps/web/src/map/discovery.ts), so what is served here is never refused there.
	webAddress = regexp.MustCompile(`^https://[\p{L}\p{M}\p{N}_-]+(\.[\p{L}\p{M}\p{N}_-]+)*\.?(:[0-9]{1,5})?([/?#].*)?$`)
)

// spaceOrMark is white space, with the byte order mark that JavaScript also treats as space.
func spaceOrMark(r rune) bool { return unicode.IsSpace(r) || r == '\ufeff' }

// detailText trims one OSM value and holds it to 1..256 bytes of text without control characters. The JSON decoder
// turns invalid UTF-8 into U+FFFD, so that is refused too.
func detailText(v string) (string, bool) {
	v = strings.TrimFunc(v, spaceOrMark)
	return v, v != "" && len(v) <= 256 && utf8.ValidString(v) && !strings.ContainsRune(v, utf8.RuneError) && strings.IndexFunc(v, unicode.IsControl) < 0
}

// phone is the first valid number of a `;` separated list.
func phone(v string) (string, bool) {
	for _, part := range strings.Split(v, ";") {
		part, ok := detailText(part)
		digits := 0
		for _, c := range part {
			if c >= '0' && c <= '9' {
				digits++
			}
		}
		if ok && digits >= 6 && digits <= 15 && phoneNumber.MatchString(part) {
			return part, true
		}
	}
	return "", false
}

func website(v string) (string, bool) {
	v, ok := detailText(v)
	if !ok || !webAddress.MatchString(v) || strings.ContainsRune(v, '\\') || strings.IndexFunc(v, spaceOrMark) >= 0 {
		return "", false
	}
	u, e := url.Parse(v)
	return v, e == nil && u.Host != "" && u.User == nil
}

func wheelchair(v string) (string, bool) {
	v, _ = detailText(v)
	return v, v == "yes" || v == "no" || v == "limited" || v == "designated"
}

// details keeps the facts that pass their rule and drops the rest without a word: the values are not logged.
func details(tags map[string]any) map[string]string {
	var out map[string]string
	for _, d := range []struct {
		key, fallback string
		check         func(string) (string, bool)
	}{{key: "opening_hours", check: detailText}, {"phone", "contact:phone", phone}, {"website", "contact:website", website},
		{key: "wheelchair", check: wheelchair}, {key: "cuisine", check: detailText}, {key: "brand", check: detailText}, {key: "operator", check: detailText}} {
		for _, tag := range []string{d.key, d.fallback} {
			raw, _ := tags[tag].(string)
			if v, ok := d.check(raw); ok {
				if out == nil {
					out = map[string]string{}
				}
				out[d.key] = v
				break
			}
		}
	}
	return out
}

func haversine(lon1, lat1, lon2, lat2 float64) float64 {
	const r = 6371008.8
	p1, p2 := lat1*math.Pi/180, lat2*math.Pi/180
	dp, dl := p2-p1, (lon2-lon1)*math.Pi/180
	a := math.Sin(dp/2)*math.Sin(dp/2) + math.Cos(p1)*math.Cos(p2)*math.Sin(dl/2)*math.Sin(dl/2)
	return 2 * r * math.Asin(math.Min(1, math.Sqrt(a)))
}

func language(lang string) string {
	if lang == "" {
		return "en"
	}
	return lang
}

func (g *geocoder) Search(ctx context.Context, q, lang string, limit int) (discovery.Page, error) {
	var rows []place
	if e := g.get(ctx, "/search", url.Values{"q": {q}, "format": {"jsonv2"}, "addressdetails": {"1"}, "countrycodes": {"in"},
		"limit": {strconv.Itoa(limit)}, "accept-language": {language(lang)}}, &rows); e != nil || len(rows) > limit {
		return discovery.Page{}, errEngine
	}
	return g.page(rows, limit)
}

func (g *geocoder) Lookup(ctx context.Context, id, lang string) (discovery.Page, error) {
	parts := strings.Split(id, ":")
	if len(parts) != 3 || parts[0] != "osm" || osmType[parts[1]] == "" {
		return discovery.Page{}, errEngine
	}
	var rows []place
	if e := g.get(ctx, "/lookup", url.Values{"osm_ids": {osmType[parts[1]] + parts[2]}, "format": {"jsonv2"}, "addressdetails": {"1"},
		"extratags": {"1"}, "accept-language": {language(lang)}}, &rows); e != nil || len(rows) > 1 {
		return discovery.Page{}, errEngine
	}
	p, e := g.page(rows, 1)
	if e == nil && len(p.Features) == 1 && p.Features[0].ID != id {
		return discovery.Page{}, errEngine
	}
	if e == nil && len(p.Features) == 1 {
		p.Features[0].Details = details(rows[0].Extratags)
	}
	return p, e
}

// lookupAll is the engine's cards of these OpenStreetMap ids; an id it does not hold is not among them.
func (g *geocoder) lookupAll(ctx context.Context, ids []string, lang string) ([]discovery.Feature, error) {
	asked := []string{}
	for _, id := range ids {
		parts := strings.Split(id, ":")
		if len(parts) != 3 || parts[0] != "osm" || osmType[parts[1]] == "" {
			return nil, errEngine
		}
		asked = append(asked, osmType[parts[1]]+parts[2])
	}
	var rows []place
	if e := g.get(ctx, "/lookup", url.Values{"osm_ids": {strings.Join(asked, ",")}, "format": {"jsonv2"}, "addressdetails": {"1"},
		"accept-language": {language(lang)}}, &rows); e != nil || len(rows) > len(ids) {
		return nil, errEngine
	}
	p, e := g.page(rows, len(ids))
	return p.Features, e
}

func (g *geocoder) Reverse(ctx context.Context, lon, lat float64, lang string) (discovery.Page, error) {
	var row place
	if e := g.get(ctx, "/reverse", url.Values{"lat": {coord(lat)}, "lon": {coord(lon)}, "format": {"jsonv2"}, "addressdetails": {"1"},
		"zoom": {"18"}, "accept-language": {language(lang)}}, &row); e != nil {
		return discovery.Page{}, errEngine
	}
	if row.Error != "" {
		return g.page(nil, 1)
	}
	return g.page([]place{row}, 1)
}

func coord(v float64) string { return strconv.FormatFloat(v, 'f', 7, 64) }
