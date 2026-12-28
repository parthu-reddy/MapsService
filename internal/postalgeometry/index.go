// Package postalgeometry indexes exact original postal feature byte ranges.
// Structural source checks are distinct from topology, rights and admission.
package postalgeometry

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"math/big"
	"os"
	"path/filepath"
	"regexp"
	"sort"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/postal"
)

const SourceLimit = 128 << 20
const IndexLimit = 16 << 20
const FeatureLimit = 5_000_000

var ErrInvalid = errors.New("POSTAL_SOURCE_INVALID")
var ErrUnavailable = errors.New("POSTAL_GEOMETRY_UNAVAILABLE")
var digestPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)

type Row struct {
	Code        string     `json:"postal_code"`
	Offset      int64      `json:"offset"`
	Bytes       int        `json:"bytes"`
	SHA         string     `json:"feature_sha256"`
	GeometrySHA string     `json:"geometry_sha256"`
	Bounds      [4]float64 `json:"bounds"`
	Vertices    int        `json:"vertices"`
}
type Manifest struct {
	Version     int    `json:"version"`
	Scope       string `json:"scope"`
	SourceSHA   string `json:"source_sha256"`
	SourceBytes int64  `json:"source_bytes"`
	Rows        []Row  `json:"rows"`
	Vertices    int    `json:"coordinate_positions"`
	Production  bool   `json:"production_admitted"`
}
type Config struct {
	Source   string `json:"source"`
	Index    string `json:"index"`
	IndexSHA string `json:"index_sha256"`
}
type Source struct {
	Config          Config
	Manifest        Manifest
	file            *os.File
	info, indexInfo os.FileInfo
	rows            map[string]Row
}
type Feature struct {
	Type       string                     `json:"type"`
	Properties map[string]json.RawMessage `json:"properties"`
	Geometry   json.RawMessage            `json:"geometry"`
}

func canonical(path string) (os.FileInfo, error) {
	resolved, e := filepath.EvalSymlinks(path)
	if e != nil || !filepath.IsAbs(path) || resolved != path {
		return nil, ErrInvalid
	}
	info, e := os.Lstat(path)
	if e != nil || !info.Mode().IsRegular() {
		return nil, ErrInvalid
	}
	return info, nil
}
func same(path string, info os.FileInfo) bool {
	now, e := os.Lstat(path)
	return e == nil && now.Mode().IsRegular() && os.SameFile(now, info) && now.Size() == info.Size() && now.ModTime().Equal(info.ModTime())
}
func hashFile(ctx context.Context, file *os.File) (string, error) {
	if _, e := file.Seek(0, io.SeekStart); e != nil {
		return "", e
	}
	h := sha256.New()
	buffer := make([]byte, 65536)
	for {
		if ctx.Err() != nil {
			return "", ctx.Err()
		}
		n, e := file.Read(buffer)
		if n > 0 {
			h.Write(buffer[:n])
		}
		if e == io.EOF {
			return hex.EncodeToString(h.Sum(nil)), nil
		}
		if e != nil {
			return "", e
		}
	}
}
func decodeFeature(raw []byte) (Feature, [4]float64, int, string, error) {
	var f Feature
	bounds := [4]float64{180, 90, -180, -90}
	if ingestion.ValidateSourceJSON(raw) != nil || json.Unmarshal(raw, &f) != nil || f.Type != "Feature" {
		return f, bounds, 0, "", ErrInvalid
	}
	var code string
	if json.Unmarshal(f.Properties["Pincode"], &code) != nil || !postal.ValidCode(code) {
		return f, bounds, 0, "", ErrInvalid
	}
	var geometry struct {
		Type        string          `json:"type"`
		Coordinates json.RawMessage `json:"coordinates"`
	}
	if json.Unmarshal(f.Geometry, &geometry) != nil {
		return f, bounds, 0, "", ErrInvalid
	}
	var parts [][][][]float64
	if geometry.Type == "Polygon" {
		var poly [][][]float64
		if json.Unmarshal(geometry.Coordinates, &poly) != nil {
			return f, bounds, 0, "", ErrInvalid
		}
		parts = append(parts, poly)
	} else if geometry.Type != "MultiPolygon" || json.Unmarshal(geometry.Coordinates, &parts) != nil {
		return f, bounds, 0, "", ErrInvalid
	}
	if len(parts) < 1 || len(parts) > 2048 {
		return f, bounds, 0, "", ErrInvalid
	}
	vertices := 0
	for _, part := range parts {
		if len(part) < 1 || len(part) > 2048 {
			return f, bounds, 0, "", ErrInvalid
		}
		for _, ring := range part {
			if len(ring) < 4 {
				return f, bounds, 0, "", ErrInvalid
			}
			for _, point := range ring {
				vertices++
				if vertices > 500000 || len(point) != 2 || math.IsNaN(point[0]) || math.IsNaN(point[1]) || math.IsInf(point[0], 0) || math.IsInf(point[1], 0) || point[0] < -180 || point[0] > 180 || point[1] < -90 || point[1] > 90 {
					return f, bounds, 0, "", ErrInvalid
				}
				bounds[0] = math.Min(bounds[0], point[0])
				bounds[1] = math.Min(bounds[1], point[1])
				bounds[2] = math.Max(bounds[2], point[0])
				bounds[3] = math.Max(bounds[3], point[1])
			}
			first, last := ring[0], ring[len(ring)-1]
			if first[0] != last[0] || first[1] != last[1] {
				return f, bounds, 0, "", ErrInvalid
			}
		}
	}
	return f, bounds, vertices, code, nil
}

// Inspect scans only the selected source and creates an in-memory range plan.
// It does not write an index, repair geometry, admit data or change serving.
func Inspect(ctx context.Context, path, want string) (Manifest, error) {
	m := Manifest{Version: 1, Scope: "unadmitted_original_postal_feature_ranges", SourceSHA: want, Rows: []Row{}}
	info, e := canonical(path)
	if e != nil || info.Size() < 1 || info.Size() > SourceLimit || !digestPattern.MatchString(want) {
		return m, ErrInvalid
	}
	m.SourceBytes = info.Size()
	file, e := os.Open(path)
	if e != nil {
		return m, ErrInvalid
	}
	defer file.Close()
	actual, e := hashFile(ctx, file)
	if e != nil || actual != want {
		return m, ErrInvalid
	}
	file.Seek(0, io.SeekStart)
	dec := json.NewDecoder(io.LimitReader(file, SourceLimit+1))
	token, e := dec.Token()
	if e != nil || token != json.Delim('{') {
		return m, ErrInvalid
	}
	keys, seen := map[string]bool{}, map[string]bool{}
	collectionType := ""
	features := false
	for dec.More() {
		if ctx.Err() != nil {
			return m, ctx.Err()
		}
		key, e := dec.Token()
		name, ok := key.(string)
		if e != nil || !ok || keys[name] {
			return m, ErrInvalid
		}
		keys[name] = true
		switch name {
		case "type":
			if dec.Decode(&collectionType) != nil {
				return m, ErrInvalid
			}
		case "name":
			var name string
			if dec.Decode(&name) != nil {
				return m, ErrInvalid
			}
		case "crs":
			var crs struct {
				Type       string `json:"type"`
				Properties struct {
					Name string `json:"name"`
				} `json:"properties"`
			}
			if dec.Decode(&crs) != nil || crs.Type != "name" || crs.Properties.Name != "urn:ogc:def:crs:OGC:1.3:CRS84" {
				return m, ErrInvalid
			}
		case "features":
			features = true
			token, e = dec.Token()
			if e != nil || token != json.Delim('[') {
				return m, ErrInvalid
			}
			for dec.More() {
				if ctx.Err() != nil {
					return m, ctx.Err()
				}
				var raw json.RawMessage
				if dec.Decode(&raw) != nil || len(raw) > FeatureLimit || len(m.Rows) >= 25000 {
					return m, ErrInvalid
				}
				f, bounds, vertices, code, e := decodeFeature(raw)
				if e != nil || seen[code] {
					return m, ErrInvalid
				}
				seen[code] = true
				var canonicalGeometry any
				json.Unmarshal(f.Geometry, &canonicalGeometry)
				encoded, _ := json.Marshal(canonicalGeometry)
				m.Rows = append(m.Rows, Row{Code: code, Offset: dec.InputOffset() - int64(len(raw)), Bytes: len(raw), SHA: digest.Hex(raw), GeometrySHA: digest.Hex(encoded), Bounds: bounds, Vertices: vertices})
				m.Vertices += vertices
				if m.Vertices > 5000000 {
					return m, ErrInvalid
				}
			}
			if token, e = dec.Token(); e != nil || token != json.Delim(']') {
				return m, ErrInvalid
			}
		default:
			return m, ErrInvalid
		}
	}
	if token, e = dec.Token(); e != nil || token != json.Delim('}') || !features || !keys["crs"] || collectionType != "FeatureCollection" || len(m.Rows) < 1 {
		return m, ErrInvalid
	}
	if _, e = dec.Token(); e != io.EOF {
		return m, ErrInvalid
	}
	actual, e = hashFile(ctx, file)
	if e != nil || actual != want || !same(path, info) {
		return m, ErrInvalid
	}
	sort.Slice(m.Rows, func(i, j int) bool { return m.Rows[i].Code < m.Rows[j].Code })
	return m, nil
}

func Valid(c Config) bool {
	return filepath.IsAbs(c.Source) && filepath.Clean(c.Source) == c.Source && filepath.IsAbs(c.Index) && filepath.Clean(c.Index) == c.Index && c.Source != c.Index && digestPattern.MatchString(c.IndexSHA)
}
func Open(ctx context.Context, c Config) (*Source, error) {
	if !Valid(c) {
		return nil, ErrInvalid
	}
	indexInfo, e := canonical(c.Index)
	if e != nil || indexInfo.Size() > IndexLimit {
		return nil, ErrInvalid
	}
	raw, e := os.ReadFile(c.Index)
	if e != nil || digest.Hex(raw) != c.IndexSHA || ingestion.ValidateSourceJSON(raw) != nil {
		return nil, ErrInvalid
	}
	var m Manifest
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&m) != nil || m.Version != 1 || m.Scope != "unadmitted_original_postal_feature_ranges" || m.Production || !digestPattern.MatchString(m.SourceSHA) || m.SourceBytes < 1 || m.SourceBytes > SourceLimit || len(m.Rows) < 1 || len(m.Rows) > 25000 {
		return nil, ErrInvalid
	}
	info, e := canonical(c.Source)
	if e != nil || info.Size() != m.SourceBytes {
		return nil, ErrInvalid
	}
	file, e := os.Open(c.Source)
	if e != nil {
		return nil, ErrInvalid
	}
	s := &Source{Config: c, Manifest: m, file: file, info: info, indexInfo: indexInfo, rows: map[string]Row{}}
	fail := func() (*Source, error) { file.Close(); return nil, ErrInvalid }
	actual, e := hashFile(ctx, file)
	if e != nil || actual != m.SourceSHA {
		return fail()
	}
	vertices := 0
	for _, r := range m.Rows {
		if !postal.ValidCode(r.Code) || !digestPattern.MatchString(r.SHA) || !digestPattern.MatchString(r.GeometrySHA) || r.Offset < 0 || r.Bytes < 1 || r.Bytes > FeatureLimit || r.Offset+int64(r.Bytes) > m.SourceBytes || r.Vertices < 4 || r.Vertices > 500000 {
			return fail()
		}
		if _, ok := s.rows[r.Code]; ok {
			return fail()
		}
		for _, v := range r.Bounds {
			if math.IsNaN(v) || math.IsInf(v, 0) {
				return fail()
			}
		}
		if r.Bounds[0] < -180 || r.Bounds[1] < -90 || r.Bounds[2] > 180 || r.Bounds[3] > 90 || r.Bounds[0] > r.Bounds[2] || r.Bounds[1] > r.Bounds[3] {
			return fail()
		}
		s.rows[r.Code] = r
		vertices += r.Vertices
	}
	if vertices != m.Vertices || s.Check(ctx) != nil {
		return fail()
	}
	return s, nil
}
func (s *Source) Close() {
	if s != nil && s.file != nil {
		s.file.Close()
	}
}
func (s *Source) Check(ctx context.Context) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if s == nil || !same(s.Config.Source, s.info) || !same(s.Config.Index, s.indexInfo) {
		return ErrUnavailable
	}
	return nil
}
func (s *Source) Has(code string) bool        { _, ok := s.rows[code]; return ok }
func (s *Source) Row(code string) (Row, bool) { row, ok := s.rows[code]; return row, ok }
func (s *Source) Read(ctx context.Context, code string) (json.RawMessage, error) {
	if e := s.Check(ctx); e != nil {
		return nil, e
	}
	row, ok := s.rows[code]
	if !ok {
		return nil, ErrUnavailable
	}
	raw := make([]byte, row.Bytes)
	if _, e := s.file.ReadAt(raw, row.Offset); e != nil || digest.Hex(raw) != row.SHA {
		return nil, ErrUnavailable
	}
	f, bounds, vertices, found, e := decodeFeature(raw)
	if e != nil || code != found || bounds != row.Bounds || vertices != row.Vertices || s.Check(ctx) != nil {
		return nil, ErrUnavailable
	}
	return append(json.RawMessage{}, f.Geometry...), nil
}

// Contains reports whether a GeoJSON Polygon or MultiPolygon holds the point and
// whether the point lies on one of its rings. Orientation is exact binary
// arithmetic, so no tolerance invents a postal contact.
func Contains(geometry json.RawMessage, lon, lat float64) (inside, boundary bool) {
	var g struct {
		Type        string          `json:"type"`
		Coordinates json.RawMessage `json:"coordinates"`
	}
	if json.Unmarshal(geometry, &g) != nil {
		return false, false
	}
	var polygons [][][][]float64
	if g.Type == "Polygon" {
		var polygon [][][]float64
		if json.Unmarshal(g.Coordinates, &polygon) != nil {
			return false, false
		}
		polygons = append(polygons, polygon)
	} else if g.Type != "MultiPolygon" || json.Unmarshal(g.Coordinates, &polygons) != nil {
		return false, false
	}
	for _, polygon := range polygons {
		if in, border := insidePolygon(lon, lat, polygon); in {
			return true, border
		}
	}
	return false, false
}

func insidePolygon(lon, lat float64, rings [][][]float64) (bool, bool) {
	if len(rings) == 0 {
		return false, false
	}
	in, border := insideRing(lon, lat, rings[0])
	if !in {
		return false, false
	}
	for _, ring := range rings[1:] {
		hole, edge := insideRing(lon, lat, ring)
		if edge {
			return true, true
		}
		if hole {
			return false, false
		}
	}
	return true, border
}

func orientation(a, b []float64, lon, lat float64) int {
	rat := func(f float64) *big.Rat { return new(big.Rat).SetFloat64(f) }
	dx := new(big.Rat).Sub(rat(b[0]), rat(a[0]))
	dy := new(big.Rat).Sub(rat(b[1]), rat(a[1]))
	px := new(big.Rat).Sub(rat(lon), rat(a[0]))
	py := new(big.Rat).Sub(rat(lat), rat(a[1]))
	return new(big.Rat).Sub(new(big.Rat).Mul(dx, py), new(big.Rat).Mul(dy, px)).Sign()
}

func insideRing(lon, lat float64, ring [][]float64) (bool, bool) {
	inside := false
	if len(ring) < 4 {
		return false, false
	}
	for i := 1; i < len(ring); i++ {
		a, b := ring[i-1], ring[i]
		if len(a) != 2 || len(b) != 2 {
			return false, false
		}
		cross := orientation(a, b, lon, lat)
		if cross == 0 && lon >= math.Min(a[0], b[0]) && lon <= math.Max(a[0], b[0]) && lat >= math.Min(a[1], b[1]) && lat <= math.Max(a[1], b[1]) {
			return true, true
		}
		if (a[1] > lat) != (b[1] > lat) && ((b[1] > a[1] && cross > 0) || (b[1] < a[1] && cross < 0)) {
			inside = !inside
		}
	}
	return inside, false
}

// Codes lists every PIN of the index in ascending order.
func (s *Source) Codes() []string {
	codes := make([]string, 0, len(s.Manifest.Rows))
	for _, r := range s.Manifest.Rows {
		codes = append(codes, r.Code)
	}
	return codes
}
