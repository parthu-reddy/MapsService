package regionalmap

import (
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/routinggraph"
	"math/big"
	"net/http"
	"strconv"
	"strings"
)

type postalEntry struct {
	Geometry json.RawMessage
	Offices  []json.RawMessage
}

func (s *server) loadPostal() error {
	raw, e := read(s.root, "postal/adapter.json", 4<<20)
	if e != nil {
		return e
	}
	var input struct {
		Candidate struct {
			Directory struct {
				Offices []json.RawMessage `json:"offices"`
			} `json:"directory"`
			Boundaries struct {
				Features []struct {
					Properties struct {
						Code string `json:"postal_code"`
					} `json:"properties"`
					Geometry json.RawMessage `json:"geometry"`
				} `json:"features"`
			} `json:"boundaries"`
		} `json:"candidate"`
	}
	if json.Unmarshal(raw, &input) != nil || len(input.Candidate.Boundaries.Features) == 0 {
		return ErrInvalid
	}
	s.postal = map[string]postalEntry{}
	for _, f := range input.Candidate.Boundaries.Features {
		if !postal.ValidCode(f.Properties.Code) {
			return ErrInvalid
		}
		if _, ok := s.postal[f.Properties.Code]; ok {
			return ErrInvalid
		}
		s.postal[f.Properties.Code] = postalEntry{Geometry: f.Geometry, Offices: []json.RawMessage{}}
	}
	for _, raw := range input.Candidate.Directory.Offices {
		var o struct {
			Code string `json:"postal_code"`
		}
		if json.Unmarshal(raw, &o) != nil {
			return ErrInvalid
		}
		v, ok := s.postal[o.Code]
		if !ok {
			return ErrInvalid
		}
		v.Offices = append(v.Offices, raw)
		s.postal[o.Code] = v
	}
	return nil
}
func (s *server) postalRelease() postal.Release {
	sources := []postal.Source{}
	for _, role := range []string{"boundaries", "directory"} {
		sha := s.m.PostalParents[role]
		if role == "directory" && s.directory != nil {
			sha = s.directory.Config.SHA
		}
		if role == "boundaries" && s.geometry != nil {
			sha = s.geometry.Manifest.SourceSHA
		}
		sources = append(sources, postal.Source{Role: role, ID: "selected-" + role + "-development", SHA256: sha})
	}
	id, kind := PostalID, "unadmitted_actual_regional_sample"
	if s.directory != nil {
		id = "701ee84b-a125-4914-a7ff-c979c0308b3a"
		kind = "unadmitted_country_directory_regional_boundaries"
	}
	boundary := PostalID
	if s.geometry != nil {
		h := hash([]byte(s.geometry.Config.IndexSHA + ":" + s.directory.Config.SHA))
		id = h[:8] + "-" + h[8:12] + "-" + h[12:16] + "-" + h[16:20] + "-" + h[20:32]
		h = s.geometry.Manifest.SourceSHA
		boundary = h[:8] + "-" + h[8:12] + "-" + h[12:16] + "-" + h[16:20] + "-" + h[20:32]
		kind = "unadmitted_selected_original_geometry_directory"
	}
	return postal.Release{ID: id, Country: "IN", Kind: kind, Directory: id, Boundary: boundary, Coverage: CoverageID, DirectoryComplete: false, BoundaryComplete: false, Sources: sources}
}
func (s *server) code(code string) (postal.Code, error) {
	p, ok := s.postal[code]
	if s.directory != nil {
		rows, e := s.directory.Offices(context.Background(), code)
		if e != nil {
			return postal.Code{}, e
		}
		if len(rows) > 0 {
			p.Offices = rows
			ok = true
		}
	}
	if s.geometry != nil && s.geometry.Has(code) {
		ok = true
		if p.Offices == nil {
			p.Offices = []json.RawMessage{}
		}
	}
	if !ok || !postal.ValidCode(code) {
		return postal.Code{}, ErrInvalid
	}
	geometryAvailable := len(p.Geometry) > 0
	if s.geometry != nil {
		if e := s.geometry.Check(context.Background()); e != nil {
			return postal.Code{}, e
		}
		geometryAvailable = s.geometry.Has(code)
	}
	return postal.Code{Country: "IN", Code: code, Status: "unknown", DirectoryPresent: len(p.Offices) > 0, GeometryAvailable: geometryAvailable, DatasetComplete: false, State: "INCOMPLETE_DATASET", Offices: p.Offices, Release: s.postalRelease()}, nil
}
func (s *server) atPoint(p routinggraph.Point) postal.PointResult {
	v := postal.PointResult{State: "INCOMPLETE_DATASET", Supported: s.inside(p), Matches: []postal.Match{}, Release: s.postalRelease()}
	if !v.Supported {
		v.State = "OUT_OF_COVERAGE"
		return v
	}
	for code, b := range s.postal {
		var g struct {
			Type        string          `json:"type"`
			Coordinates json.RawMessage `json:"coordinates"`
		}
		if json.Unmarshal(b.Geometry, &g) != nil {
			continue
		}
		var polys [][][][]float64
		if g.Type == "Polygon" {
			var poly [][][]float64
			if json.Unmarshal(g.Coordinates, &poly) != nil {
				continue
			}
			polys = append(polys, poly)
		} else if json.Unmarshal(g.Coordinates, &polys) != nil {
			continue
		}
		for _, poly := range polys {
			inside, border := insidePolygon(p, poly)
			if inside {
				v.Matches = append(v.Matches, postal.Match{Country: "IN", Code: code, OnBoundary: border})
				break
			}
		}
	}
	v.Ambiguous = len(v.Matches) > 1
	if len(v.Matches) > 0 {
		v.State = "MATCH"
	}
	return v
}
func insidePolygon(p routinggraph.Point, rings [][][]float64) (bool, bool) {
	if len(rings) == 0 {
		return false, false
	}
	in, b := insideRing(p, rings[0])
	if !in {
		return false, false
	}
	for _, r := range rings[1:] {
		hole, border := insideRing(p, r)
		if border {
			return true, true
		}
		if hole {
			return false, false
		}
	}
	return true, b
}

// Exact binary orientation avoids a tolerance that invents postal contacts.
func orientation(a, b []float64, p routinggraph.Point) int {
	rat := func(f float64) *big.Rat { return new(big.Rat).SetFloat64(f) }
	dx := new(big.Rat).Sub(rat(b[0]), rat(a[0]))
	dy := new(big.Rat).Sub(rat(b[1]), rat(a[1]))
	px := new(big.Rat).Sub(rat(p.Lon), rat(a[0]))
	py := new(big.Rat).Sub(rat(p.Lat), rat(a[1]))
	return new(big.Rat).Sub(new(big.Rat).Mul(dx, py), new(big.Rat).Mul(dy, px)).Sign()
}
func insideRing(p routinggraph.Point, r [][]float64) (bool, bool) {
	inside := false
	if len(r) < 4 {
		return false, false
	}
	for i := 1; i < len(r); i++ {
		a, b := r[i-1], r[i]
		if len(a) != 2 || len(b) != 2 {
			return false, false
		}
		cross := orientation(a, b, p)
		if cross == 0 && p.Lon >= min(a[0], b[0]) && p.Lon <= max(a[0], b[0]) && p.Lat >= min(a[1], b[1]) && p.Lat <= max(a[1], b[1]) {
			return true, true
		}
		if (a[1] > p.Lat) != (b[1] > p.Lat) && ((b[1] > a[1] && cross > 0) || (b[1] < a[1] && cross < 0)) {
			inside = !inside
		}
	}
	return inside, false
}
func (s *server) postalHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" {
		issue(w, 405, "METHOD_NOT_ALLOWED")
		return
	}
	parts := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	allowed := map[string]bool{}
	if len(parts) == 1 && parts[0] == "at-point" {
		allowed["lon"] = true
		allowed["lat"] = true
	} else if len(parts) == 2 {
		allowed["release_id"] = true
		if parts[1] == "neighbors" {
			for _, k := range []string{"include_geometry", "format", "include_corners", "limit", "cursor"} {
				allowed[k] = true
			}
		}
	}
	for k, v := range r.URL.Query() {
		if !allowed[k] || len(v) != 1 {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
	}
	if len(parts) == 1 && parts[0] == "at-point" {
		x, e1 := number(r, "lon")
		y, e2 := number(r, "lat")
		if e1 != nil || e2 != nil {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
		reply(w, s.atPoint(routinggraph.Point{Lon: x, Lat: y}))
		return
	}
	if len(parts) < 1 || len(parts) > 2 {
		http.NotFound(w, r)
		return
	}
	code, e := s.code(parts[0])
	if e != nil {
		if !errors.Is(e, ErrInvalid) {
			issue(w, 503, "POSTAL_UNAVAILABLE")
			return
		}
		issue(w, 404, "UNKNOWN_POSTAL_CODE")
		return
	}
	if len(parts) == 1 {
		reply(w, code)
		return
	}
	if r.URL.Query().Get("release_id") != code.Release.ID {
		issue(w, 409, "RELEASE_MISMATCH")
		return
	}
	switch parts[1] {
	case "geometry":
		if !code.GeometryAvailable {
			issue(w, 422, "GEOMETRY_UNAVAILABLE")
			return
		}
		geometry := s.postal[parts[0]].Geometry
		if s.geometry != nil {
			if row, ok := s.geometry.Row(parts[0]); !ok || row.Vertices > 20000 {
				issue(w, 422, "TOO_COMPLEX")
				return
			}
			var err error
			geometry, err = s.geometry.Read(r.Context(), parts[0])
			if err != nil {
				issue(w, 503, "POSTAL_UNAVAILABLE")
				return
			}
			if len(geometry) > postal.OutputLimit-4096 {
				issue(w, 422, "TOO_COMPLEX")
				return
			}
		}
		reply(w, map[string]any{"type": "Feature", "id": "IN:" + parts[0], "properties": map[string]string{"country_iso": "IN", "postal_code": parts[0], "boundary_release_id": code.Release.Boundary}, "geometry": geometry})
	case "neighbors":
		issue(w, 422, "INCOMPLETE_DATASET")
	default:
		http.NotFound(w, r)
	}
}

func number(r *http.Request, k string) (float64, error) {
	return strconv.ParseFloat(r.URL.Query().Get(k), 64)
}
