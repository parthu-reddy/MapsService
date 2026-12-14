package areas

import (
	"bytes"
	"encoding/json"
	"fmt"
	"math"
)

// Inclusive adopted budgets count every coordinate, including ring closure,
// and all holes across all polygon parts, before any SQL/GEOS work.
const (
	GeometryVertices = 25000
	GeometryParts    = 100
	GeometryHoles    = 100
)

type GeometryIssue struct {
	Status   int         `json:"status"`
	Code     string      `json:"code"`
	Field    string      `json:"field"`
	Reason   string      `json:"reason"`
	Location *[2]float64 `json:"location,omitempty"`
}

func (e *GeometryIssue) Error() string { return e.Code }
func geometryIssue(status int, code, field, reason string) error {
	return &GeometryIssue{Status: status, Code: code, Field: field, Reason: reason}
}

type geometryInput struct {
	raw                    []byte
	parts, holes, vertices int
	// The exact bounding box of every submitted position.
	minX, minY, maxX, maxY float64
}

// preflight is deliberately linear and does no topology/repair. Decode already
// supplies byte, Unicode, duplicate-key, nesting and numeric-token limits.
func preflight(d Document) (geometryInput, error) {
	var envelope map[string]json.RawMessage
	if json.Unmarshal(d.raw, &envelope) != nil {
		return geometryInput{}, issue(400, "MALFORMED_REQUEST")
	}
	var g struct {
		Type        string `json:"type"`
		Coordinates any    `json:"coordinates"`
	}
	decoder := json.NewDecoder(bytes.NewReader(envelope["geometry"]))
	decoder.UseNumber()
	decoder.DisallowUnknownFields()
	if decoder.Decode(&g) != nil {
		return geometryInput{}, geometryIssue(400, "MALFORMED_REQUEST", "geometry", "Expected a 2D Polygon or MultiPolygon in EPSG:4326")
	}
	coords, ok := g.Coordinates.([]any)
	if !ok || g.Type != "Polygon" && g.Type != "MultiPolygon" {
		return geometryInput{}, geometryIssue(400, "MALFORMED_REQUEST", "geometry", "Expected Polygon or MultiPolygon coordinates")
	}
	parts := coords
	if g.Type == "Polygon" {
		parts = []any{coords}
	}
	result := geometryInput{raw: bytes.Clone(envelope["geometry"]), parts: len(parts), minX: math.Inf(1), minY: math.Inf(1), maxX: math.Inf(-1), maxY: math.Inf(-1)}
	invalid := func(field, reason string) (geometryInput, error) {
		return geometryInput{}, geometryIssue(422, "INVALID_GEOMETRY", field, reason)
	}
	complex := func() (geometryInput, error) {
		return geometryInput{}, geometryIssue(422, "TOO_COMPLEX", "geometry", "Geometry exceeds the adopted vertex, part or total-hole budget")
	}
	if len(parts) > GeometryParts {
		return complex()
	}
	if len(parts) == 0 {
		return invalid("geometry.coordinates", "Empty geometry")
	}
	// Count the complete submitted structure first; do not send over-budget
	// malformed/expensive topology to PostGIS or silently truncate it.
	for _, part := range parts {
		rings, ok := part.([]any)
		if !ok {
			return geometryInput{}, geometryIssue(400, "MALFORMED_REQUEST", "geometry.coordinates", "Expected polygon ring arrays")
		}
		if len(rings) > 0 {
			result.holes += len(rings) - 1
		}
		if result.holes > GeometryHoles {
			return complex()
		}
		for _, ring := range rings {
			points, ok := ring.([]any)
			if !ok {
				return geometryInput{}, geometryIssue(400, "MALFORMED_REQUEST", "geometry.coordinates", "Expected ring coordinate arrays")
			}
			result.vertices += len(points)
			if result.vertices > GeometryVertices {
				return complex()
			}
		}
	}
	for pi, part := range parts {
		rings := part.([]any)
		if len(rings) == 0 {
			return invalid(fmt.Sprintf("geometry.coordinates[%d]", pi), "Empty polygon part")
		}
		for ri, ring := range rings {
			field := fmt.Sprintf("geometry.coordinates[%d][%d]", pi, ri)
			points := ring.([]any)
			if len(points) < 4 {
				return invalid(field, "A closed ring needs at least four coordinates")
			}
			var first, previous [2]float64
			for vi, point := range points {
				position, ok := point.([]any)
				if !ok || len(position) != 2 {
					return geometryInput{}, geometryIssue(400, "MALFORMED_REQUEST", field, "Only [longitude,latitude] positions are supported")
				}
				var p [2]float64
				for axis := range p {
					n, ok := position[axis].(json.Number)
					if !ok {
						return geometryInput{}, geometryIssue(400, "MALFORMED_REQUEST", field, "Coordinates must be finite JSON numbers")
					}
					f, err := n.Float64()
					if err != nil || math.IsNaN(f) || math.IsInf(f, 0) || axis == 0 && math.Abs(f) > 180 || axis == 1 && math.Abs(f) > 90 {
						return invalid(field, "Coordinate outside EPSG:4326 longitude/latitude bounds")
					}
					p[axis] = f
				}
				result.minX, result.minY = math.Min(result.minX, p[0]), math.Min(result.minY, p[1])
				result.maxX, result.maxY = math.Max(result.maxX, p[0]), math.Max(result.maxY, p[1])
				if vi == 0 {
					first = p
				} else if math.Abs(p[0]-previous[0]) > 180 {
					return invalid(field, "Split antimeridian-crossing geometry into explicit parts before validation")
				}
				previous = p
			}
			if first != previous {
				return invalid(field, "Ring must be explicitly closed; no automatic closure or repair")
			}
		}
	}
	return result, nil
}
