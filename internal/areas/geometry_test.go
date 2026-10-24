package areas

import (
	"bytes"
	"context"
	"encoding/binary"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"strings"
	"testing"
)

func geometryDocument(t *testing.T, geometry string) Document {
	t.Helper()
	d, e := Decode(strings.NewReader(`{"name":"Owned validation fixture","attributes":{"zero":0,"null":null},"geometry":` + geometry + `}`))
	if e != nil {
		t.Fatal(e)
	}
	return d
}

func requireGeometryError(t *testing.T, err error, status int, code string) {
	t.Helper()
	var g *GeometryIssue
	var p *Issue
	if errors.As(err, &g) && g.Status == status && g.Code == code && g.Field != "" && g.Reason != "" {
		return
	}
	if errors.As(err, &p) && p.Status == status && p.Code == code {
		return
	}
	t.Fatalf("want %d %s, got %v", status, code, err)
}

func rectangle(x, y, w float64) [][2]float64 {
	return [][2]float64{{x, y}, {x + w, y}, {x + w, y + w}, {x, y + w}, {x, y}}
}

func complexityGeometry(kind string, n int) string {
	var g any
	switch kind {
	case "vertices":
		points := make([][2]float64, n)
		for i := 0; i < n-1; i++ {
			a := 2 * math.Pi * float64(i) / float64(n-1)
			points[i] = [2]float64{76.3 + .01*math.Cos(a), 12.3 + .01*math.Sin(a)}
		}
		points[n-1] = points[0]
		g = struct {
			Type        string         `json:"type"`
			Coordinates [][][2]float64 `json:"coordinates"`
		}{"Polygon", [][][2]float64{points}}
	case "parts":
		parts := make([][][][2]float64, n)
		for i := range parts {
			parts[i] = [][][2]float64{rectangle(76.2+float64(i%10)*.002, 12.2+float64(i/10)*.002, .001)}
		}
		g = struct {
			Type        string           `json:"type"`
			Coordinates [][][][2]float64 `json:"coordinates"`
		}{"MultiPolygon", parts}
	case "holes":
		rings := [][][2]float64{rectangle(76.2, 12.2, .1)}
		for i := 0; i < n; i++ {
			rings = append(rings, rectangle(76.201+float64(i%10)*.002, 12.201+float64(i/10)*.002, .001))
		}
		g = struct {
			Type        string         `json:"type"`
			Coordinates [][][2]float64 `json:"coordinates"`
		}{"Polygon", rings}
	}
	raw, _ := json.Marshal(g)
	return string(raw)
}

func TestAreaGeometryPreflight(t *testing.T) {
	for _, c := range []struct {
		raw    string
		status int
		code   string
	}{
		{`{"type":"Polygon","coordinates":[]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"MultiPolygon","coordinates":[[]]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Polygon","coordinates":[[]]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Polygon","coordinates":[[[1,1],[2,1],[1,1]]]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Polygon","coordinates":[[[1,1],[2,1],[2,2],[1,2]]]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Polygon","coordinates":[[[1,1,9],[2,1,9],[2,2,9],[1,1,9]]]}`, 400, "MALFORMED_REQUEST"},
		{`{"type":"Polygon","coordinates":[[["1",1],[2,1],[2,2],["1",1]]]}`, 400, "MALFORMED_REQUEST"},
		{`{"type":"Polygon","coordinates":[[[1,null],[2,1],[2,2],[1,null]]]}`, 400, "MALFORMED_REQUEST"},
		{`{"type":"Polygon","coordinates":[[[181,1],[2,1],[2,2],[181,1]]]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Polygon","coordinates":[[[1,91],[2,1],[2,2],[1,91]]]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Polygon","coordinates":[[[179,1],[-179,1],[-179,2],[179,1]]]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Polygon","coordinates":[1]}`, 400, "MALFORMED_REQUEST"},
		{`{"type":"Polygon","coordinates":[[1,2,3,4]]}`, 400, "MALFORMED_REQUEST"},
	} {
		d := geometryDocument(t, c.raw)
		_, err := (*Validator)(nil).Validate(context.Background(), d)
		requireGeometryError(t, err, c.status, c.code)
	}
	for _, bad := range []string{`{"type":"LineString","coordinates":[[1,1],[2,2]]}`, `{"type":"Polygon","crs":"EPSG:3857","coordinates":[]}`, `{"type":"Polygon","coordinates":[[[NaN,0]]]}`, `{"type":"Polygon","coordinates":[[[1e309,0]]]}`} {
		if _, e := Decode(strings.NewReader(`{"name":"x","attributes":{},"geometry":` + bad + `}`)); e == nil {
			t.Fatal("malformed geometry accepted")
		}
	}
	_, e := (*Validator)(nil).Validate(context.Background(), Document{})
	requireGeometryError(t, e, 400, "MALFORMED_REQUEST")
	_, e = (*Validator)(nil).Validate(context.Background(), geometryDocument(t, shape))
	requireGeometryError(t, e, 503, "VALIDATION_UNAVAILABLE")
}

func TestAreaGeometryInclusiveBudgets(t *testing.T) {
	for kind, limit := range map[string]int{"vertices": 25000, "parts": 100, "holes": 100} {
		for _, delta := range []int{-1, 0, 1} {
			t.Run(fmt.Sprintf("%s_%d", kind, delta), func(t *testing.T) {
				d := geometryDocument(t, complexityGeometry(kind, limit+delta))
				g, e := preflight(d)
				if delta == 1 {
					requireGeometryError(t, e, 422, "TOO_COMPLEX")
					return
				}
				if e != nil {
					t.Fatal(e)
				}
				if kind == "vertices" && g.vertices != limit+delta || kind == "parts" && g.parts != limit+delta || kind == "holes" && g.holes != limit+delta {
					t.Fatal("count mismatch")
				}
			})
		}
	}
	// Hole budget is global, rather than repeated independently for each part.
	raw := `{"type":"MultiPolygon","coordinates":[` + strings.TrimSuffix(strings.TrimPrefix(complexityGeometry("holes", 51), `{"type":"Polygon","coordinates":`), `}`) + `,` + strings.TrimSuffix(strings.TrimPrefix(complexityGeometry("holes", 50), `{"type":"Polygon","coordinates":`), `}`) + `]}`
	_, e := preflight(geometryDocument(t, raw))
	requireGeometryError(t, e, 422, "TOO_COMPLEX")
}

func TestAreaEWKBExactFloatExport(t *testing.T) {
	var b bytes.Buffer
	b.WriteByte(1)
	_ = binary.Write(&b, binary.LittleEndian, uint32(0x20000003))
	_ = binary.Write(&b, binary.LittleEndian, uint32(4326))
	_ = binary.Write(&b, binary.LittleEndian, uint32(1))
	_ = binary.Write(&b, binary.LittleEndian, uint32(4))
	points := [][2]float64{{math.SmallestNonzeroFloat64, 0}, {1e-20, 1e-20}, {77.20000000012345, 12.20000000023456}, {math.SmallestNonzeroFloat64, 0}}
	for _, p := range points {
		for _, f := range p {
			_ = binary.Write(&b, binary.LittleEndian, f)
		}
	}
	raw := b.Bytes()
	g, e := geometryFromEWKB(raw)
	if e != nil {
		t.Fatal(e)
	}
	var exported struct {
		Coordinates [][][2]float64 `json:"coordinates"`
	}
	if json.Unmarshal(g, &exported) != nil {
		t.Fatal("invalid JSON")
	}
	for i, p := range points {
		for axis, f := range p {
			if math.Float64bits(exported.Coordinates[0][i][axis]) != math.Float64bits(f) {
				t.Fatal("float changed")
			}
		}
	}
	for _, broken := range [][]byte{nil, raw[:8], append(bytes.Clone(raw), 0), raw[:len(raw)-1]} {
		if _, e := geometryFromEWKB(broken); e == nil {
			t.Fatal("broken EWKB accepted")
		}
	}
	changed := bytes.Clone(raw)
	changed[0] = 0
	if _, e := geometryFromEWKB(changed); e == nil {
		t.Fatal("unexpected byte order")
	}
}
