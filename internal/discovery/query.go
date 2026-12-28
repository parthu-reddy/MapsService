// Package discovery implements an inactive, public-only maps search candidate.
// It never publishes a release or queries private resource projections.
package discovery

import (
	"encoding/json"
	"math"
	"regexp"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"

	"mapsservice.local/maps/internal/postal"
)

const QueryBytes = 128
const PageLimit = 50
const RadiusM = 25000
const ResponseBytes = 1 << 20

type Issue struct {
	Status int
	Code   string
}

func (e *Issue) Error() string              { return e.Code }
func problem(status int, code string) error { return &Issue{status, code} }

type Parsed struct {
	Kind string  `json:"kind"`
	Text string  `json:"text,omitempty"`
	Lon  float64 `json:"lon,omitempty"`
	Lat  float64 `json:"lat,omitempty"`
}

var decimal = regexp.MustCompile(`^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$`)
var featureID = regexp.MustCompile(`^osm:(node|way|relation):[1-9][0-9]{0,18}$`)

// ValidFeatureID reports whether id is a public OSM feature identity (osm:node|way|relation:N).
func ValidFeatureID(id string) bool { return featureID.MatchString(id) }

var releaseID = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
var digestPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)

func point(lon, lat float64) bool {
	return !math.IsNaN(lon) && !math.IsNaN(lat) && !math.IsInf(lon, 0) && !math.IsInf(lat, 0) && lon >= -180 && lon <= 180 && lat >= -90 && lat <= 90
}

// Coordinate order must be explicit. Bare comma pairs are diagnosed, never
// guessed or swapped. PINs are ASCII text and preserve leading zeroes.
func Parse(raw string) (Parsed, error) {
	if len(raw) > QueryBytes {
		return Parsed{}, problem(422, "TOO_COMPLEX")
	}
	if !utf8.ValidString(raw) {
		return Parsed{}, problem(400, "INVALID_QUERY")
	}
	for _, r := range raw {
		if unicode.IsControl(r) {
			return Parsed{}, problem(400, "INVALID_QUERY")
		}
	}
	s := strings.TrimSpace(raw)
	if s == "" {
		return Parsed{}, problem(400, "INVALID_QUERY")
	}
	for _, prefix := range []string{"lonlat:", "latlon:"} {
		if strings.HasPrefix(s, prefix) {
			parts := strings.Split(strings.TrimPrefix(s, prefix), ",")
			if len(parts) != 2 {
				return Parsed{}, problem(400, "INVALID_COORDINATES")
			}
			var v [2]float64
			for i, p := range parts {
				p = strings.TrimSpace(p)
				if !decimal.MatchString(p) {
					return Parsed{}, problem(400, "INVALID_COORDINATES")
				}
				var e error
				v[i], e = strconv.ParseFloat(p, 64)
				if e != nil {
					return Parsed{}, problem(400, "INVALID_COORDINATES")
				}
			}
			if prefix == "latlon:" {
				v[0], v[1] = v[1], v[0]
			}
			if !point(v[0], v[1]) {
				return Parsed{}, problem(422, "INVALID_COORDINATES")
			}
			return Parsed{Kind: "coordinate", Lon: v[0], Lat: v[1]}, nil
		}
	}
	if strings.Contains(s, ",") {
		parts := strings.Split(s, ",")
		if len(parts) == 2 && decimal.MatchString(strings.TrimSpace(parts[0])) && decimal.MatchString(strings.TrimSpace(parts[1])) {
			return Parsed{}, problem(400, "AMBIGUOUS_COORDINATES")
		}
	}
	if strings.HasPrefix(s, "pin:") {
		s = strings.TrimSpace(strings.TrimPrefix(s, "pin:"))
		if !postal.ValidCode(s) {
			return Parsed{}, problem(400, "INVALID_PIN")
		}
		return Parsed{Kind: "pin", Text: s}, nil
	}
	if postal.ValidCode(s) {
		return Parsed{Kind: "pin", Text: s}, nil
	}
	digits := true
	for _, r := range s {
		if !unicode.IsDigit(r) {
			digits = false
		}
	}
	if digits {
		return Parsed{}, problem(400, "INVALID_PIN")
	}
	for _, k := range []string{"content", "place", "address"} {
		if strings.HasPrefix(s, k+":") {
			q := strings.TrimSpace(strings.TrimPrefix(s, k+":"))
			if q == "" {
				return Parsed{}, problem(400, "INVALID_QUERY")
			}
			return Parsed{Kind: k, Text: q}, nil
		}
	}
	// Reject malformed explicit coordinate syntax rather than sending it to a
	// fuzzy place engine. Ordinary addresses may still contain commas.
	if strings.Contains(s, ":") && (strings.HasPrefix(s, "lon") || strings.HasPrefix(s, "lat")) {
		return Parsed{}, problem(400, "INVALID_COORDINATES")
	}
	return Parsed{Kind: "place", Text: s}, nil
}

type POIQuery struct {
	Language string      `json:"language,omitempty"`
	Category string      `json:"category"`
	BBox     *[4]float64 `json:"bbox,omitempty"`
	Center   *[2]float64 `json:"center,omitempty"`
	Radius   float64     `json:"radius_m,omitempty"`
	Limit    int         `json:"limit"`
	Cursor   string      `json:"-"`
}

var categories = map[string]bool{"amenity:cafe": true, "amenity:library": true, "amenity:hospital": true, "amenity:school": true, "amenity:pharmacy": true, "shop:supermarket": true, "tourism:museum": true, "leisure:park": true}

func (q POIQuery) validate() error {
	if langs, e := Languages(q.Language); e != nil {
		return e
	} else if strings.Join(langs, ",") != q.Language {
		return problem(400, "INVALID_LANGUAGE")
	}
	if !categories[q.Category] {
		return problem(400, "UNSUPPORTED_CATEGORY")
	}
	if q.Limit < 1 || q.Limit > PageLimit {
		return problem(422, "TOO_COMPLEX")
	}
	if (q.BBox == nil) == (q.Center == nil) {
		return problem(400, "INVALID_POI_QUERY")
	}
	if q.BBox != nil {
		b := q.BBox
		if q.Radius != 0 || !point(b[0], b[1]) || !point(b[2], b[3]) || b[0] >= b[2] || b[1] >= b[3] {
			return problem(400, "INVALID_POI_QUERY")
		}
		if b[2]-b[0] > 1 || b[3]-b[1] > 1 {
			return problem(422, "TOO_COMPLEX")
		}
	}
	if q.Center != nil && (!point(q.Center[0], q.Center[1]) || math.IsNaN(q.Radius) || math.IsInf(q.Radius, 0) || q.Radius <= 0) {
		return problem(400, "INVALID_POI_QUERY")
	}
	if q.Radius > RadiusM {
		return problem(422, "TOO_COMPLEX")
	}
	if len(q.Cursor) > 2048 {
		return problem(400, "INVALID_CURSOR")
	}
	return nil
}
func (q POIQuery) identity() []byte { b, _ := json.Marshal(q); return b }
