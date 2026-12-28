package nationalrelease

import (
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"math"
	"net/http"
	"os"
	"sort"
	"strconv"
	"strings"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/postalgeometry"
)

// Adjacency is the exact-contact table: two PINs are EDGE_NEIGHBOURs when their
// rings share at least one identical segment, POINT_CONTACTs when they share a
// vertex but no segment. Shared border length is the sum of the shared segments'
// great-circle lengths in metres.
type Adjacency struct {
	Version     int                       `json:"version"`
	Algorithm   string                    `json:"algorithm"`
	SourceSHA   string                    `json:"source_sha256"`
	IndexSHA    string                    `json:"index_sha256"`
	Contacts    map[string][]Contact      `json:"contacts"`
	contactSets map[string]map[string]int `json:"-"`
}
type Contact struct {
	Code     string  `json:"postal_code"`
	Relation string  `json:"relation"`
	BorderM  float64 `json:"shared_border_m"`
}

const AdjacencyAlgorithm = "exact-shared-segment-v1"
const maxContacts = 128

// pageBytes keeps a neighbour page under the browser's 1 MiB postal read.
const pageBytes = 900 << 10

type postalService struct {
	geometry  *postalgeometry.Source
	adjacency Adjacency
	file      string
	info      os.FileInfo
	release   postal.Release
	adjacent  string
	key       []byte
}

// uuidOf derives a stable RFC 4122 version-4 form from a hex digest: version nibble 4 and variant 10xx, the shape the
// browser requires of every release id. Until 3 Dec 2026 it copied the digest verbatim, so the directions
// coverage_source_release_id (ac4a79b5-4db8-f4b1-e8fe-...) failed the browser's check and every route was refused as
// inconsistent.
func uuidOf(h string) string {
	variant := "89ab"[strings.IndexByte("0123456789abcdef", h[16])&3]
	return h[:8] + "-" + h[8:12] + "-4" + h[13:16] + "-" + string(variant) + h[17:20] + "-" + h[20:32]
}

func openPostal(ctx context.Context, c PostalConfig) (*postalService, error) {
	g, e := postalgeometry.Open(ctx, c.Geometry)
	if e != nil {
		return nil, e
	}
	p := &postalService{geometry: g, file: c.Adjacency}
	fail := func() (*postalService, error) { g.Close(); return nil, ErrInvalid }
	info, e := os.Lstat(c.Adjacency)
	if e != nil || !info.Mode().IsRegular() || info.Size() > 32<<20 {
		return fail()
	}
	raw, e := os.ReadFile(c.Adjacency)
	if e != nil || digest.Hex(raw) != c.AdjacencySHA {
		return fail()
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&p.adjacency) != nil || d.Decode(new(any)) != io.EOF {
		return fail()
	}
	a := &p.adjacency
	if a.Version != 1 || a.Algorithm != AdjacencyAlgorithm || a.SourceSHA != g.Manifest.SourceSHA || a.IndexSHA != c.Geometry.IndexSHA {
		return fail()
	}
	a.contactSets = map[string]map[string]int{}
	for code, list := range a.Contacts {
		if !g.Has(code) || len(list) > maxContacts {
			return fail()
		}
		set := map[string]int{}
		for i, contact := range list {
			if !g.Has(contact.Code) || contact.Code == code || set[contact.Code] != 0 || math.IsNaN(contact.BorderM) || math.IsInf(contact.BorderM, 0) ||
				!(contact.Relation == "EDGE_NEIGHBOUR" && contact.BorderM > 0 || contact.Relation == "POINT_CONTACT" && contact.BorderM == 0) {
				return fail()
			}
			if i > 0 && list[i-1].Code >= contact.Code {
				return fail()
			}
			set[contact.Code] = i + 1
		}
		a.contactSets[code] = set
	}
	// Contacts are symmetric: a one-sided record means the table was not built from these polygons.
	for code, set := range a.contactSets {
		for other, n := range set {
			back, ok := a.contactSets[other][code]
			if !ok || a.Contacts[other][back-1].Relation != a.Contacts[code][n-1].Relation {
				return fail()
			}
		}
	}
	p.info = info
	h := digest.Hex([]byte(c.Geometry.IndexSHA + ":" + c.AdjacencySHA))
	p.adjacent = uuidOf(digest.Hex([]byte("adjacency:" + c.AdjacencySHA)))
	p.release = postal.Release{ID: uuidOf(h), Country: "IN", Kind: "original_postal_boundaries", Directory: uuidOf(h), Boundary: uuidOf(g.Manifest.SourceSHA),
		Coverage: uuidOf(g.Manifest.SourceSHA), DirectoryComplete: false, BoundaryComplete: true,
		Sources: []postal.Source{{Role: "boundaries", ID: "kaggle-all-india-pincode-boundary-v1", SHA256: g.Manifest.SourceSHA}}}
	p.key = []byte(h)
	return p, nil
}

func (p *postalService) Close() { p.geometry.Close() }
func (p *postalService) Check(ctx context.Context) error {
	if e := p.geometry.Check(ctx); e != nil {
		return e
	}
	now, e := os.Lstat(p.file)
	if e != nil || !os.SameFile(now, p.info) || now.Size() != p.info.Size() || !now.ModTime().Equal(p.info.ModTime()) {
		return ErrInvalid
	}
	return nil
}

// code reports a PIN of this release. The boundary dataset is complete for the
// release (every polygon of the pinned source); no office directory is served.
func (p *postalService) code(code string) (postal.Code, bool) {
	if !postal.ValidCode(code) || !p.geometry.Has(code) {
		return postal.Code{}, false
	}
	return postal.Code{Country: "IN", Code: code, Status: "unknown", DirectoryPresent: false, GeometryAvailable: true, DatasetComplete: true,
		State: "AVAILABLE", Offices: []json.RawMessage{}, Release: p.release}, true
}

func india(lon, lat float64) bool {
	return !math.IsNaN(lon) && !math.IsNaN(lat) && !math.IsInf(lon, 0) && !math.IsInf(lat, 0) && lon >= 67 && lon <= 99 && lat >= 5 && lat <= 38
}

func (p *postalService) atPoint(ctx context.Context, lon, lat float64) (postal.PointResult, error) {
	v := postal.PointResult{State: "OUT_OF_COVERAGE", Supported: india(lon, lat), Complete: false, Matches: []postal.Match{}, Release: p.release}
	if !v.Supported {
		return v, nil
	}
	v.Complete = true
	for _, code := range p.geometry.Codes() {
		row, _ := p.geometry.Row(code)
		if lon < row.Bounds[0] || lon > row.Bounds[2] || lat < row.Bounds[1] || lat > row.Bounds[3] {
			continue
		}
		geometry, e := p.geometry.Read(ctx, code)
		if e != nil {
			return v, e
		}
		if inside, border := postalgeometry.Contains(geometry, lon, lat); inside {
			v.Matches = append(v.Matches, postal.Match{Country: "IN", Code: code, OnBoundary: border})
		}
	}
	v.Ambiguous = len(v.Matches) > 1
	switch len(v.Matches) {
	case 0:
		v.State = "COMPLETE_EMPTY"
	case 1:
		v.State = "MATCH"
	default:
		v.State = "AMBIGUOUS_MATCH"
	}
	return v, nil
}

func (p *postalService) cursor(code string, corners bool, offset int) string {
	m := hmac.New(sha256.New, p.key)
	m.Write([]byte(code + ":" + strconv.FormatBool(corners) + ":" + strconv.Itoa(offset)))
	return strconv.Itoa(offset) + "." + hex.EncodeToString(m.Sum(nil))[:24]
}
func (p *postalService) offset(raw, code string, corners bool) (int, bool) {
	if raw == "" {
		return 0, true
	}
	head, _, ok := strings.Cut(raw, ".")
	n, e := strconv.Atoi(head)
	if !ok || e != nil || n < 1 || n > maxContacts || !hmac.Equal([]byte(raw), []byte(p.cursor(code, corners, n))) {
		return 0, false
	}
	return n, true
}

func (p *postalService) feature(ctx context.Context, code string, extra map[string]any) (json.RawMessage, error) {
	geometry, e := p.geometry.Read(ctx, code)
	if e != nil {
		return nil, e
	}
	properties := map[string]any{"country_iso": "IN", "postal_code": code, "boundary_release_id": p.release.Boundary}
	for k, v := range extra {
		properties[k] = v
	}
	return json.Marshal(map[string]any{"type": "Feature", "id": "IN:" + code, "properties": properties, "geometry": geometry})
}

func (p *postalService) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" {
		issue(w, 405, "METHOD_NOT_ALLOWED")
		return
	}
	parts := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	allowed := map[string]bool{}
	switch {
	case len(parts) == 1 && parts[0] == "at-point":
		allowed["lon"], allowed["lat"] = true, true
	case len(parts) == 2 && parts[1] == "neighbors":
		for _, k := range []string{"release_id", "include_geometry", "format", "include_corners", "limit", "cursor"} {
			allowed[k] = true
		}
	case len(parts) == 2:
		allowed["release_id"] = true
	}
	q := r.URL.Query()
	for k, v := range q {
		if !allowed[k] || len(v) != 1 {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
	}
	if e := p.Check(r.Context()); e != nil {
		issue(w, 503, "POSTAL_UNAVAILABLE")
		return
	}
	if len(parts) == 1 && parts[0] == "at-point" {
		lon, e1 := strconv.ParseFloat(q.Get("lon"), 64)
		lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
		if e1 != nil || e2 != nil {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
		v, e := p.atPoint(r.Context(), lon, lat)
		if e != nil {
			issue(w, 503, "POSTAL_UNAVAILABLE")
			return
		}
		httpapi.Reply(w, v)
		return
	}
	if len(parts) < 1 || len(parts) > 2 {
		http.NotFound(w, r)
		return
	}
	code, ok := p.code(parts[0])
	if !ok {
		issue(w, 404, "UNKNOWN_POSTAL_CODE")
		return
	}
	if len(parts) == 1 {
		httpapi.Reply(w, code)
		return
	}
	if q.Get("release_id") != p.release.ID {
		issue(w, 409, "RELEASE_MISMATCH")
		return
	}
	switch parts[1] {
	case "geometry":
		raw, e := p.feature(r.Context(), parts[0], nil)
		if e != nil {
			issue(w, 503, "POSTAL_UNAVAILABLE")
			return
		}
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write(append(raw, '\n'))
	case "neighbors":
		p.neighbours(w, r, code)
	default:
		http.NotFound(w, r)
	}
}

func (p *postalService) neighbours(w http.ResponseWriter, r *http.Request, target postal.Code) {
	q := r.URL.Query()
	corners := q.Get("include_corners") == "true"
	limit := 16
	if q.Has("limit") {
		var e error
		if limit, e = strconv.Atoi(q.Get("limit")); e != nil || limit < 1 || limit > 50 {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
	}
	if q.Has("include_corners") && !corners && q.Get("include_corners") != "false" || q.Has("include_geometry") && q.Get("include_geometry") != "true" || q.Has("format") && q.Get("format") != "geojson" {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	start, ok := p.offset(q.Get("cursor"), target.Code, corners)
	if !ok {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	selected := []Contact{}
	for _, c := range p.adjacency.Contacts[target.Code] {
		if c.Relation == "EDGE_NEIGHBOUR" || corners {
			selected = append(selected, c)
		}
	}
	sort.SliceStable(selected, func(i, j int) bool {
		if selected[i].Relation != selected[j].Relation {
			return selected[i].Relation == "EDGE_NEIGHBOUR"
		}
		return selected[i].Code < selected[j].Code
	})
	if start > len(selected) {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	features, size, end := []json.RawMessage{}, 0, start
	for end < len(selected) && len(features) < limit {
		c := selected[end]
		raw, e := p.feature(r.Context(), c.Code, map[string]any{"relation": c.Relation, "shared_border_m": c.BorderM})
		if e != nil {
			issue(w, 503, "POSTAL_UNAVAILABLE")
			return
		}
		if len(features) > 0 && size+len(raw) > pageBytes {
			break
		}
		features, size, end = append(features, raw), size+len(raw), end+1
	}
	var next *string
	if end < len(selected) {
		v := p.cursor(target.Code, corners, end)
		next = &v
	}
	state := "COMPLETE"
	if len(selected) == 0 {
		state = "COMPLETE_EMPTY"
	}
	httpapi.Reply(w, map[string]any{"type": "FeatureCollection", "target": target, "state": state, "complete": true, "adjacency_release_id": p.adjacent,
		"algorithm_version": AdjacencyAlgorithm, "total_count": len(selected), "returned_count": len(features), "next_cursor": next, "features": features})
}
