// Package relations implements bounded read-only spatial domain analysis.
// Its candidate HTTP handler stays unmounted in the product until identity integration.
package relations

import (
	"bytes"
	"encoding/json"
	"io"
	"math"
	"strconv"

	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/postalgraph"
)

const ByteLimit = 1 << 20
const VertexLimit = 25000
const PartLimit = 100
const HoleLimit = 100
const CandidateLimit = 128
const PageLimit = 32

type Issue struct {
	Status int
	Code   string
}

func (e *Issue) Error() string              { return e.Code }
func problem(status int, code string) error { return &Issue{status, code} }

// Actor is trusted application context, never a request body field. A fixed
// actor in an integration test does not establish authenticated HTTP acceptance.
type Actor struct {
	ID       string
	Approved bool
}
type Shape struct {
	ID       string          `json:"id"`
	Geometry json.RawMessage `json:"geometry"`
}
type Selection struct {
	Source   string   `json:"source"`
	Country  string   `json:"country_iso"`
	Release  string   `json:"release_id"`
	Boundary string   `json:"boundary_release_id"`
	Codes    []string `json:"postal_codes"`
}

// Area references are resolved only by the current-principal adapter. Geometry
// and approval never come from this selector's caller.
type AreaReference struct {
	ID       string `json:"id"`
	Revision int64  `json:"revision"`
}
type PrivateSelection struct {
	Target     AreaReference   `json:"target"`
	Candidates []AreaReference `json:"candidates"`
}
type Request struct {
	Private    *PrivateSelection `json:"private_selection,omitempty"`
	CRS        string            `json:"crs"`
	Target     Shape             `json:"target"`
	Candidates []Shape           `json:"candidates,omitempty"`
	Selection  *Selection        `json:"selection,omitempty"`
	Limit      int               `json:"limit"`
	Inline     bool              `json:"include_geometry"`
	Cursor     string            `json:"cursor,omitempty"`
}

func strict(raw []byte, v any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(v) != nil {
		return problem(400, "MALFORMED_REQUEST")
	}
	var extra any
	if d.Decode(&extra) != io.EOF {
		return problem(400, "MALFORMED_REQUEST")
	}
	return nil
}

// Decode bounds bytes before JSON allocation. Compressed transport is not
// accepted here; a future transport adapter must independently bound expansion.
func Decode(r io.Reader) (Request, error) {
	var q Request
	raw, err := io.ReadAll(io.LimitReader(r, ByteLimit+1))
	if err != nil {
		return q, problem(400, "MALFORMED_REQUEST")
	}
	if len(raw) > ByteLimit {
		return q, problem(413, "PAYLOAD_TOO_LARGE")
	}
	if err = strict(raw, &q); err != nil {
		return q, err
	}
	return q, q.validate()
}

type complexity struct{ vertices, parts, holes int }

func (c complexity) check() error {
	if c.vertices > VertexLimit || c.parts > PartLimit || c.holes > HoleLimit {
		return problem(422, "TOO_COMPLEX")
	}
	return nil
}
func geometry(raw []byte, budget *complexity) error {
	// Vertices bound the whole analysis; multipart/hole limits apply per
	// geometry so the independent 128-candidate budget remains usable.
	budget.parts, budget.holes = 0, 0
	var g struct {
		Type        string          `json:"type"`
		Coordinates json.RawMessage `json:"coordinates"`
	}
	if err := strict(raw, &g); err != nil {
		return err
	}
	if g.Type != "Polygon" && g.Type != "MultiPolygon" {
		return problem(400, "MALFORMED_REQUEST")
	}
	d := json.NewDecoder(bytes.NewReader(g.Coordinates))
	d.UseNumber()
	var tree any
	if d.Decode(&tree) != nil {
		return problem(400, "MALFORMED_REQUEST")
	}
	polygons, ok := tree.([]any)
	if !ok {
		return problem(400, "MALFORMED_REQUEST")
	}
	if g.Type == "Polygon" {
		polygons = []any{polygons}
	}
	if len(polygons) == 0 {
		return problem(422, "INVALID_GEOMETRY")
	}
	budget.parts += len(polygons)
	if err := budget.check(); err != nil {
		return err
	}
	for _, poly := range polygons {
		rings, ok := poly.([]any)
		if !ok {
			return problem(400, "MALFORMED_REQUEST")
		}
		if len(rings) == 0 {
			return problem(422, "INVALID_GEOMETRY")
		}
		budget.holes += len(rings) - 1
		if err := budget.check(); err != nil {
			return err
		}
		for _, ring := range rings {
			positions, ok := ring.([]any)
			if !ok {
				return problem(400, "MALFORMED_REQUEST")
			}
			budget.vertices += len(positions)
			if err := budget.check(); err != nil {
				return err
			}
			if len(positions) < 4 {
				return problem(422, "INVALID_GEOMETRY")
			}
			var first, last [2]float64
			for i, pos := range positions {
				xy, ok := pos.([]any)
				if !ok || len(xy) != 2 {
					return problem(400, "MALFORMED_REQUEST")
				}
				var p [2]float64
				for j, n := range xy {
					v, ok := n.(json.Number)
					if !ok {
						return problem(400, "MALFORMED_REQUEST")
					}
					f, e := strconv.ParseFloat(v.String(), 64)
					if e != nil || math.IsInf(f, 0) || math.IsNaN(f) {
						return problem(422, "UNSAFE_NUMBER")
					}
					p[j] = f
				}
				if p[0] < -180 || p[0] > 180 || p[1] < -90 || p[1] > 90 {
					return problem(422, "INVALID_GEOMETRY")
				}
				if i == 0 {
					first = p
				}
				last = p
			}
			if first != last {
				return problem(422, "INVALID_GEOMETRY")
			}
		}
	}
	return nil
}
func validID(id string) bool {
	if len(id) < 1 || len(id) > 64 {
		return false
	}
	for _, c := range id {
		if !(c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c >= '0' && c <= '9' || c == '_' || c == '-') {
			return false
		}
	}
	return true
}
func (q Request) validate() error {
	raw, err := json.Marshal(q)
	if err != nil {
		return problem(400, "MALFORMED_REQUEST")
	}
	if len(raw) > ByteLimit {
		return problem(413, "PAYLOAD_TOO_LARGE")
	}
	if q.CRS != "EPSG:4326" {
		return problem(400, "UNSUPPORTED_CRS")
	}
	if q.Private != nil {
		if q.Target.ID != "" || len(q.Target.Geometry) != 0 || len(q.Candidates) != 0 || q.Selection != nil || q.Limit < 1 || q.Limit > PageLimit || len(q.Cursor) > 2048 {
			return problem(400, "MALFORMED_REQUEST")
		}
		if len(q.Private.Candidates) < 1 || len(q.Private.Candidates) > 48 {
			return problem(422, "TOO_COMPLEX")
		}
		seen := map[string]bool{}
		for _, ref := range append([]AreaReference{q.Private.Target}, q.Private.Candidates...) {
			if !postalgraph.ValidRelease(ref.ID) || ref.Revision < 1 || seen[ref.ID] {
				return problem(400, "MALFORMED_REQUEST")
			}
			seen[ref.ID] = true
		}
		return nil
	}
	if !validID(q.Target.ID) || q.Limit < 1 || q.Limit > PageLimit || len(q.Cursor) > 2048 {
		return problem(400, "MALFORMED_REQUEST")
	}
	if (q.Selection == nil) == (len(q.Candidates) == 0) {
		return problem(400, "MALFORMED_REQUEST")
	}
	if len(q.Candidates) > CandidateLimit {
		return problem(422, "TOO_COMPLEX")
	}
	b := complexity{}
	if err = geometry(q.Target.Geometry, &b); err != nil {
		return err
	}
	seen := map[string]bool{q.Target.ID: true}
	for _, s := range q.Candidates {
		if !validID(s.ID) || seen[s.ID] {
			return problem(400, "MALFORMED_REQUEST")
		}
		seen[s.ID] = true
		if err = geometry(s.Geometry, &b); err != nil {
			return err
		}
	}
	if s := q.Selection; s != nil {
		// Unknown/private selectors use one nondisclosing answer and never reach SQL.
		if s.Source != "postal" || s.Country != "IN" {
			return problem(404, "SOURCE_UNAVAILABLE")
		}
		if !postalgraph.ValidRelease(s.Release) || !postalgraph.ValidRelease(s.Boundary) {
			return problem(400, "MALFORMED_REQUEST")
		}
		if len(s.Codes) > CandidateLimit {
			return problem(422, "TOO_COMPLEX")
		}
		if len(s.Codes) == 0 {
			return problem(422, "TOO_COMPLEX")
		}
		for _, code := range s.Codes {
			if !postal.ValidCode(code) || seen[code] {
				return problem(400, "MALFORMED_REQUEST")
			}
			seen[code] = true
		}
	}
	return nil
}
