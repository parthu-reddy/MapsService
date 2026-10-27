// Package routingcontrols owns typed, separately approved pre-pathfinding policy.
// Default product binaries do not mount this domain adapter.
package routingcontrols

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"math/big"
	"regexp"
	"strconv"
	"time"
	"unicode/utf8"
)

const MaxRules = 16
const MaxBytes = 65536

var (
	ErrInput        = errors.New("INVALID_ROUTING_CONTROL")
	ErrUnsupported  = errors.New("UNSUPPORTED_ROUTING_CONTROL")
	ErrConflict     = errors.New("CONTROL_CONFLICT")
	ErrGraph        = errors.New("CONTROL_GRAPH_INCOMPATIBLE")
	ErrLimit        = errors.New("CONTROL_TOO_COMPLEX")
	ErrAuthority    = errors.New("CONTROL_AUTHORITY_UNAVAILABLE")
	ErrSelfApproval = fmt.Errorf("CONTROL_SELF_APPROVAL_FORBIDDEN: %w", ErrAuthority)
	ErrValueRange   = fmt.Errorf("CONTROL_VALUE_OUT_OF_RANGE: %w", ErrInput)
	safeID          = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$`)
	uuid            = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
)

type Point [2]float64
type Rule struct {
	Schema          int     `json:"schema_version"`
	Graph           string  `json:"graph_release"`
	ProfileRelease  string  `json:"profile_release"`
	Profile         string  `json:"profile"`
	Kind            string  `json:"kind"`
	From            string  `json:"valid_from"`
	Until           string  `json:"valid_until"`
	Height          float64 `json:"height_metres,omitempty"`
	Polygon         []Point `json:"polygon,omitempty"`
	Section         string  `json:"section_id,omitempty"`
	SectionRevision int64   `json:"section_revision,omitempty"`
	Factor          float64 `json:"factor,omitempty"`
}

func hash(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }
func instant(s string) (time.Time, error) {
	t, e := time.Parse(time.RFC3339Nano, s)
	if e != nil || len(s) > 40 || t.Year() < 2000 || t.Year() > 2200 || t.Nanosecond()%1000 != 0 {
		return time.Time{}, ErrInput
	}
	return t.UTC(), nil
}
func profile(s string) bool { return s == "car" || s == "truck" || s == "bicycle" || s == "pedestrian" }
func finite(x float64) bool { return !math.IsNaN(x) && !math.IsInf(x, 0) }
func (r Rule) canonical() (Rule, []byte, error) {
	if r.Schema != 1 || !safeID.MatchString(r.Graph) || !safeID.MatchString(r.ProfileRelease) || !profile(r.Profile) {
		return Rule{}, nil, ErrInput
	}
	from, e := instant(r.From)
	if e != nil {
		return Rule{}, nil, e
	}
	until, e := instant(r.Until)
	if e != nil || !until.After(from) {
		return Rule{}, nil, ErrInput
	}
	r.From = from.Format(time.RFC3339Nano)
	r.Until = until.Format(time.RFC3339Nano)
	switch r.Kind {
	case "vehicle_constraints":
		if r.Profile != "truck" || !finite(r.Height) || r.Height < .1 || r.Height > 10 || len(r.Polygon) > 0 || r.Section != "" || r.SectionRevision != 0 || r.Factor != 0 {
			return Rule{}, nil, ErrInput
		}
	case "polygon_exclusion":
		if r.Height != 0 || r.Section != "" || r.SectionRevision != 0 || r.Factor != 0 {
			return Rule{}, nil, ErrInput
		}
		if len(r.Polygon) > 65 {
			return Rule{}, nil, ErrLimit
		}
		if !simple(r.Polygon) {
			return Rule{}, nil, ErrInput
		}
	case "road_preference":
		if r.Height != 0 || len(r.Polygon) > 0 || !uuid.MatchString(r.Section) || r.SectionRevision < 1 || r.SectionRevision > 9007199254740991 || !finite(r.Factor) || r.Factor < .1 || r.Factor > 100 {
			return Rule{}, nil, ErrInput
		}
	default:
		return Rule{}, nil, ErrUnsupported
	}
	b, e := json.Marshal(r)
	if e != nil {
		return Rule{}, nil, ErrInput
	}
	var out Rule
	_ = json.Unmarshal(b, &out)
	return out, b, nil
}

// DecodeRule rejects duplicate/unknown keys and non-JSON numbers before mutation.
func DecodeRule(input io.Reader) (Rule, error) {
	b, e := io.ReadAll(io.LimitReader(input, MaxBytes+1))
	if e != nil || !utf8.Valid(b) {
		return Rule{}, ErrInput
	}
	if len(b) > MaxBytes {
		return Rule{}, ErrLimit
	}
	d := json.NewDecoder(bytes.NewReader(b))
	d.UseNumber()
	if e = unique(d, 0); e != nil {
		return Rule{}, e
	}
	if _, e = d.Token(); e != io.EOF {
		return Rule{}, ErrInput
	}
	// Check exact decimal bounds before float64 conversion; values just outside
	// a bound must not round onto it and gain admission.
	var numbers map[string]json.RawMessage
	if json.Unmarshal(b, &numbers) != nil {
		return Rule{}, ErrInput
	}
	for _, bound := range []struct{ name, lo, hi string }{{"factor", "0.1", "100"}, {"height_metres", "0.1", "10"}} {
		raw, ok := numbers[bound.name]
		if !ok {
			continue
		}
		// Bound magnitude before arbitrary-precision parsing. A short exponent
		// such as 1e2147483647 must never allocate an enormous integer.
		f, err := strconv.ParseFloat(string(raw), 64)
		if err != nil || !finite(f) {
			return Rule{}, ErrInput
		}
		v, ok := new(big.Rat).SetString(string(raw))
		if !ok {
			return Rule{}, ErrInput
		}
		lo, _ := new(big.Rat).SetString(bound.lo)
		hi, _ := new(big.Rat).SetString(bound.hi)
		if v.Cmp(lo) < 0 || v.Cmp(hi) > 0 {
			return Rule{}, ErrValueRange
		}
	}
	d = json.NewDecoder(bytes.NewReader(b))
	d.DisallowUnknownFields()
	var r Rule
	if d.Decode(&r) != nil {
		return Rule{}, ErrInput
	}
	for _, name := range map[string][]string{"vehicle_constraints": {"polygon", "section_id", "section_revision", "factor"}, "polygon_exclusion": {"height_metres", "section_id", "section_revision", "factor"}, "road_preference": {"height_metres", "polygon"}}[r.Kind] {
		if _, ok := numbers[name]; ok {
			return Rule{}, ErrInput
		}
	}
	r, _, e = r.canonical()
	return r, e
}
func unique(d *json.Decoder, depth int) error {
	if depth > 8 {
		return ErrLimit
	}
	v, e := d.Token()
	if e != nil {
		return ErrInput
	}
	switch v {
	case json.Delim('{'):
		seen := map[string]bool{}
		for d.More() {
			v, e := d.Token()
			s, ok := v.(string)
			if e != nil || !ok || seen[s] {
				return ErrInput
			}
			seen[s] = true
			if e = unique(d, depth+1); e != nil {
				return e
			}
		}
		v, e = d.Token()
		if e != nil || v != json.Delim('}') {
			return ErrInput
		}
	case json.Delim('['):
		n := 0
		for d.More() {
			n++
			if n > 1024 {
				return ErrLimit
			}
			if e = unique(d, depth+1); e != nil {
				return e
			}
		}
		v, e = d.Token()
		if e != nil || v != json.Delim(']') {
			return ErrInput
		}
	}
	return nil
}
func simple(p []Point) bool {
	if len(p) < 4 || p[0] != p[len(p)-1] {
		return false
	}
	area := 0.0
	cross := func(a, b, c Point) float64 { return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]) }
	on := func(a, b, c Point) bool {
		return cross(a, b, c) == 0 && c[0] >= math.Min(a[0], b[0]) && c[0] <= math.Max(a[0], b[0]) && c[1] >= math.Min(a[1], b[1]) && c[1] <= math.Max(a[1], b[1])
	}
	for i, a := range p {
		if !finite(a[0]) || !finite(a[1]) || math.Abs(a[0]) > 180 || math.Abs(a[1]) > 90 {
			return false
		}
		if i == 0 {
			continue
		}
		b := p[i-1]
		if a == b || math.Abs(a[0]-b[0]) > 180 {
			return false
		}
		area += b[0]*a[1] - a[0]*b[1]
		for j := 1; j < i-1; j++ {
			if j == 1 && i == len(p)-1 {
				continue
			}
			c, d := p[j-1], p[j]
			x, y, z, w := cross(b, a, c), cross(b, a, d), cross(c, d, b), cross(c, d, a)
			if x*y < 0 && z*w < 0 || on(b, a, c) || on(b, a, d) || on(c, d, b) || on(c, d, a) {
				return false
			}
		}
	}
	return area != 0
}
