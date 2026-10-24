// Package roads owns durable road/section identity and release-pinned selection.
// It does not infer identities from names, proximity or intersecting geometry.
package roads

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"regexp"
	"slices"
	"strconv"
)

const (
	FractionScale         = 1000000 // Exact canonical-edge millionths, not engine precision.
	MaxEdges              = 1024
	MaxSpans              = 128
	MaxDocumentBytes      = 65536
	AnchorToleranceMetres = 2.0
	MaxShapeVertices      = 256
	MaxCatalogVertices    = 8192
)

var (
	ErrInput   = errors.New("INVALID_ROAD_SELECTION")
	ErrGraph   = errors.New("ROAD_GRAPH_CONTEXT_UNAVAILABLE")
	ErrReview  = errors.New("BINDING_REVIEW_REQUIRED")
	ErrComplex = errors.New("ROAD_SELECTION_TOO_COMPLEX")
	uuid       = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
	id         = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$`)
)

type Point [2]float64

// Edge identity includes a graph-local physical segment key; reverse directed
// edges share that key only when explicitly established in the trusted catalog.
// Geometry is in canonical physical-segment order, even for a reverse edge.
// Shape, when present, retains the canonical native polyline. Geometry keeps the
// endpoint contract and legacy two-point catalogue bytes remain unchanged.
type Edge struct {
	ID          string    `json:"edge_id"`
	Segment     string    `json:"segment_id"`
	RoadID      string    `json:"road_id"`
	Forward     bool      `json:"forward"`
	Carriageway string    `json:"carriageway"`
	Level       int       `json:"level"`
	OSMWay      string    `json:"osm_way_id,omitempty"`
	Geometry    [2]Point  `json:"geometry"`
	Nodes       [2]string `json:"node_ids"`
	Shape       []Point   `json:"shape,omitempty"`
}

type CatalogDocument struct {
	Schema       int    `json:"schema_version"`
	Graph        string `json:"graph_release"`
	Profile      string `json:"profile_release"`
	SourceSHA256 string `json:"source_sha256"`
	Edges        []Edge `json:"edges"`
}

// Catalog is constructed only from trusted, configured graph evidence. It is
// immutable after construction. Browser JSON cannot manufacture this capability.
type Catalog struct {
	doc   CatalogDocument
	raw   []byte
	hash  string
	edges map[string]Edge
}

func digest(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }
func decimalID(s string) bool {
	n, e := strconv.ParseUint(s, 10, 64)
	return e == nil && n > 0 && strconv.FormatUint(n, 10) == s
}
func validPoint(p Point) bool {
	return !math.IsNaN(p[0]) && !math.IsNaN(p[1]) && !math.IsInf(p[0], 0) && !math.IsInf(p[1], 0) && math.Abs(p[0]) <= 180 && math.Abs(p[1]) <= 90
}

func NewCatalog(d CatalogDocument) (*Catalog, error) {
	if len(d.Edges) > MaxEdges {
		return nil, ErrComplex
	}
	if d.Schema != 1 || !id.MatchString(d.Graph) || !id.MatchString(d.Profile) || !regexp.MustCompile(`^[0-9a-f]{64}$`).MatchString(d.SourceSHA256) || len(d.Edges) == 0 {
		return nil, ErrInput
	}
	c := &Catalog{edges: map[string]Edge{}}
	segments := map[string]Edge{}
	directions := map[string]bool{}
	vertices := 0
	for _, e := range d.Edges {
		if !decimalID(e.ID) || !id.MatchString(e.Nodes[0]) || !id.MatchString(e.Nodes[1]) || !id.MatchString(e.Segment) || !uuid.MatchString(e.RoadID) || !id.MatchString(e.Carriageway) || e.Level < -10 || e.Level > 10 || (e.OSMWay != "" && !decimalID(e.OSMWay)) || !validPoint(e.Geometry[0]) || !validPoint(e.Geometry[1]) {
			return nil, ErrInput
		}
		vertices += max(2, len(e.Shape))
		if len(e.Shape) > MaxShapeVertices || vertices > MaxCatalogVertices {
			return nil, ErrComplex
		}
		if len(e.Shape) != 0 {
			if len(e.Shape) < 2 || e.Shape[0] != e.Geometry[0] || e.Shape[len(e.Shape)-1] != e.Geometry[1] {
				return nil, ErrInput
			}
			for i, p := range e.Shape {
				if !validPoint(p) || i > 0 && (p == e.Shape[i-1] || math.Abs(p[0]-e.Shape[i-1][0]) > 180) {
					return nil, ErrInput
				}
			}
		}
		closed := e.Geometry[0] == e.Geometry[1]
		if (e.Nodes[0] == e.Nodes[1]) != closed {
			return nil, ErrInput
		}
		if closed {
			vertices := map[Point]bool{}
			for _, p := range e.Shape {
				vertices[p] = true
			}
			if len(e.Shape) < 4 || len(vertices) < 3 {
				return nil, ErrInput
			}
		}
		e.Shape = slices.Clone(e.Shape)
		if _, exists := c.edges[e.ID]; exists || directions[fmt.Sprintf("%s:%t", e.Segment, e.Forward)] {
			return nil, ErrInput
		}
		if old, ok := segments[e.Segment]; ok {
			if old.Forward == e.Forward || old.RoadID != e.RoadID || old.Carriageway != e.Carriageway || old.Level != e.Level || old.Geometry != e.Geometry || old.Nodes != e.Nodes || old.OSMWay != e.OSMWay || !slices.Equal(old.Shape, e.Shape) {
				return nil, ErrInput
			}
		}
		directions[fmt.Sprintf("%s:%t", e.Segment, e.Forward)] = true
		segments[e.Segment] = e
		c.edges[e.ID] = e
	}
	c.raw, _ = json.Marshal(d)
	c.hash = digest(c.raw)
	// Clone every caller-owned slice before retaining it.
	if json.Unmarshal(c.raw, &c.doc) != nil {
		return nil, ErrInput
	}
	return c, nil
}
func (c *Catalog) JSON() []byte {
	if c == nil {
		return nil
	}
	return bytes.Clone(c.raw)
}
func (c *Catalog) Hash() string {
	if c == nil {
		return ""
	}
	return c.hash
}

type Span struct {
	EdgeID string `json:"edge_id"`
	From   int    `json:"from_ppm"`
	To     int    `json:"to_ppm"`
}
type Request struct {
	RoadID     string   `json:"road_id"`
	Scope      string   `json:"scope"`               // section, point, interval, whole_road
	Direction  string   `json:"direction"`           // selected or both
	Method     string   `json:"method"`              // selected_edges, noisy_trace
	Confidence int      `json:"confidence_permille"` // descriptive; never approval
	Spans      []Span   `json:"spans"`
	Anchors    [2]Point `json:"anchors"`
}
type boundSpan struct {
	Span
	Edge Edge `json:"edge"`
}
type bindingDocument struct {
	Schema        int         `json:"schema_version"`
	Graph         string      `json:"graph_release"`
	Profile       string      `json:"profile_release"`
	CatalogSHA256 string      `json:"catalog_sha256"`
	State         string      `json:"state"`
	Reason        string      `json:"review_reason,omitempty"`
	Request       Request     `json:"selection"`
	Bindings      []boundSpan `json:"bindings"`
}

// Selection has no exported mutable state. Resolve is the only constructor.
type Selection struct {
	raw []byte
	doc bindingDocument
}

func (s Selection) JSON() []byte   { return bytes.Clone(s.raw) }
func (s Selection) State() string  { return s.doc.State }
func (s Selection) Graph() string  { return s.doc.Graph }
func (s Selection) RoadID() string { return s.doc.Request.RoadID }

func pointAt(e Edge, fraction int) Point {
	f := float64(fraction) / FractionScale
	if len(e.Shape) > 0 {
		if fraction == 0 {
			return e.Shape[0]
		}
		if fraction == FractionScale {
			return e.Shape[len(e.Shape)-1]
		}
		total := 0.0
		for i := 1; i < len(e.Shape); i++ {
			total += distance(e.Shape[i-1], e.Shape[i])
		}
		remaining := f * total
		for i := 1; i < len(e.Shape); i++ {
			a, b := e.Shape[i-1], e.Shape[i]
			n := distance(a, b)
			if remaining <= n || i == len(e.Shape)-1 {
				k := remaining / n
				return Point{a[0] + k*(b[0]-a[0]), a[1] + k*(b[1]-a[1])}
			}
			remaining -= n
		}
	}
	return Point{e.Geometry[0][0] + f*(e.Geometry[1][0]-e.Geometry[0][0]), e.Geometry[0][1] + f*(e.Geometry[1][1]-e.Geometry[0][1])}
}
func continuous(a Edge, af int, b Edge, bf int) bool {
	if a.Segment == b.Segment && af == bf {
		return true
	}
	if (af != 0 && af != FractionScale) || (bf != 0 && bf != FractionScale) {
		return false
	}
	ai, bi := 0, 0
	if af == FractionScale {
		ai = 1
	}
	if bf == FractionScale {
		bi = 1
	}
	return a.Nodes[ai] == b.Nodes[bi] && a.Geometry[ai] == b.Geometry[bi]
}
func distance(a, b Point) float64 {
	const rad = math.Pi / 180
	x := (b[1] - a[1]) * rad
	y := (b[0] - a[0]) * rad
	h := math.Sin(x/2)*math.Sin(x/2) + math.Cos(a[1]*rad)*math.Cos(b[1]*rad)*math.Sin(y/2)*math.Sin(y/2)
	return 6371008.8 * 2 * math.Asin(math.Sqrt(math.Min(1, h)))
}
func spanValid(s Span, e Edge, point bool) bool {
	if s.From < 0 || s.To < 0 || s.From > FractionScale || s.To > FractionScale {
		return false
	}
	if point {
		return s.From == s.To
	}
	return (e.Forward && s.From < s.To) || (!e.Forward && s.From > s.To)
}

func (c *Catalog) Resolve(r Request) (Selection, error) {
	if c == nil {
		return Selection{}, ErrGraph
	}
	if len(r.Spans) > MaxSpans {
		return Selection{}, ErrComplex
	}
	if !uuid.MatchString(r.RoadID) || len(r.Spans) == 0 || !validPoint(r.Anchors[0]) || !validPoint(r.Anchors[1]) || (r.Direction != "selected" && r.Direction != "both") || (r.Method != "selected_edges" && r.Method != "noisy_trace") || r.Confidence < 0 || r.Confidence > 1000 {
		return Selection{}, ErrInput
	}
	if r.Scope != "point" && r.Scope != "interval" && r.Scope != "section" && r.Scope != "whole_road" {
		return Selection{}, ErrInput
	}
	if r.Scope == "point" && len(r.Spans) != 1 {
		return Selection{}, ErrInput
	}
	d := bindingDocument{Schema: 1, Graph: c.doc.Graph, Profile: c.doc.Profile, CatalogSHA256: c.hash, State: "matched", Request: r}
	seen := map[string]bool{}
	for i, s := range r.Spans {
		e, ok := c.edges[s.EdgeID]
		if !ok || e.RoadID != r.RoadID || !spanValid(s, e, r.Scope == "point") {
			return Selection{}, ErrInput
		}
		if r.Scope == "whole_road" {
			if min(s.From, s.To) != 0 || max(s.From, s.To) != FractionScale || seen[e.Segment] {
				return Selection{}, ErrInput
			}
			seen[e.Segment] = true
		}
		if i > 0 && r.Scope != "whole_road" {
			prev := d.Bindings[i-1]
			// Equality is intentional. A nearby flyover is never continuity.
			if !continuous(prev.Edge, prev.To, e, s.From) {
				return Selection{}, ErrInput
			}
		}
		d.Bindings = append(d.Bindings, boundSpan{s, e})
	}
	if r.Scope == "whole_road" {
		for _, e := range c.doc.Edges {
			if e.RoadID == r.RoadID && !seen[e.Segment] {
				return Selection{}, ErrInput
			}
		}
	}
	first, last := d.Bindings[0], d.Bindings[len(d.Bindings)-1]
	if r.Method == "noisy_trace" {
		d.State = "review_required"
		d.Reason = "NOISY_OR_AMBIGUOUS_MATCH"
	}
	if distance(r.Anchors[0], pointAt(first.Edge, first.From)) > AnchorToleranceMetres || distance(r.Anchors[1], pointAt(last.Edge, last.To)) > AnchorToleranceMetres {
		d.State = "review_required"
		d.Reason = "ANCHOR_MISMATCH"
	}
	raw, e := json.Marshal(d)
	if e != nil {
		return Selection{}, ErrInput
	}
	if len(raw) > MaxDocumentBytes {
		return Selection{}, ErrComplex
	}
	// Decode a clone so later caller mutations cannot alter matching/persistence.
	if json.Unmarshal(raw, &d) != nil {
		return Selection{}, ErrInput
	}
	return Selection{raw, d}, nil
}

func (c *Catalog) restore(raw []byte) (Selection, error) {
	if len(raw) > MaxDocumentBytes {
		return Selection{}, ErrComplex
	}
	var d bindingDocument
	if json.Unmarshal(raw, &d) != nil || c == nil || d.Graph != c.doc.Graph || d.Profile != c.doc.Profile || d.CatalogSHA256 != c.hash {
		return Selection{}, ErrGraph
	}
	s, e := c.Resolve(d.Request)
	if e != nil {
		return Selection{}, e
	}
	if !bytes.Equal(s.raw, raw) {
		return Selection{}, ErrInput
	}
	return s, nil
}

type Path struct {
	ID            string
	Revision      string
	Graph         string
	Profile       string
	CatalogSHA256 string
	Spans         []Span
}
type Occurrence struct {
	Sequence        int    `json:"sequence"`
	SectionSequence int    `json:"section_sequence"`
	EdgeID          string `json:"edge_id"`
	From            int    `json:"from_ppm"`
	To              int    `json:"to_ppm"`
}

// Match returns identity/interval occurrences only. Permission-filtered metadata
// enrichment belongs to W05. Intervals have positive measure; mere touching is
// not overlap. Points use canonical [lo,hi), with 1 included at the terminal end.
// A point has zero radius; noisy-location tolerance is review evidence only.
func (c *Catalog) Match(s Selection, p Path) ([]Occurrence, error) {
	s, e := c.restore(s.raw)
	if e != nil {
		return nil, e
	}
	if s.State() != "matched" {
		return nil, ErrReview
	}
	if !id.MatchString(p.ID) || !id.MatchString(p.Revision) || p.Graph != s.doc.Graph || p.Profile != s.doc.Profile || p.CatalogSHA256 != c.hash {
		return nil, ErrGraph
	}
	if len(p.Spans) == 0 {
		return nil, ErrInput
	}
	if len(p.Spans) > MaxSpans {
		return nil, ErrComplex
	}
	out := []Occurrence{}
	for i, ps := range p.Spans {
		pe, ok := c.edges[ps.EdgeID]
		if !ok || !spanValid(ps, pe, false) {
			return nil, ErrInput
		}
		if i > 0 {
			prev := p.Spans[i-1]
			if !continuous(c.edges[prev.EdgeID], prev.To, pe, ps.From) {
				return nil, ErrInput
			}
		}
		out = append(out, matchSpan(s, boundSpan{ps, pe}, i, false)...)
	}
	return out, nil
}

// MatchSelection intersects two explicitly selected scopes. A point has zero
// radius; a whole-road selection need not be a continuous path. Direction=both
// enumerates only actual catalogue directions on the selected physical segment.
func (c *Catalog) MatchSelection(record, target Selection) ([]Occurrence, error) {
	record, e := c.restore(record.raw)
	if e != nil {
		return nil, e
	}
	target, e = c.restore(target.raw)
	if e != nil {
		return nil, e
	}
	if record.State() != "matched" || target.State() != "matched" {
		return nil, ErrReview
	}
	out := []Occurrence{}
	for i, b := range target.doc.Bindings {
		out = append(out, matchSpan(record, b, i, target.doc.Request.Scope == "point")...)
		if target.doc.Request.Direction == "both" {
			for _, edge := range c.doc.Edges {
				if edge.Segment == b.Edge.Segment && edge.ID != b.Edge.ID {
					span := Span{edge.ID, b.To, b.From}
					out = append(out, matchSpan(record, boundSpan{span, edge}, i, target.doc.Request.Scope == "point")...)
				}
			}
		}
	}
	return out, nil
}

func containsFraction(from, to, f int) bool {
	return f >= min(from, to) && (f < max(from, to) || f == FractionScale && f == max(from, to))
}

func matchSpan(s Selection, target boundSpan, sequence int, point bool) []Occurrence {
	ps, pe := target.Span, target.Edge
	out := []Occurrence{}
	for j, b := range s.doc.Bindings {
		if pe.Segment != b.Edge.Segment || pe.Carriageway != b.Edge.Carriageway || pe.Level != b.Edge.Level || pe.RoadID != b.Edge.RoadID || (s.doc.Request.Direction == "selected" && pe.Forward != b.Edge.Forward) {
			continue
		}
		lo, hi := max(min(ps.From, ps.To), min(b.From, b.To)), min(max(ps.From, ps.To), max(b.From, b.To))
		if point {
			if s.doc.Request.Scope == "point" && ps.From != b.From || s.doc.Request.Scope != "point" && !containsFraction(b.From, b.To, ps.From) {
				continue
			}
			lo, hi = ps.From, ps.From
		} else if s.doc.Request.Scope == "point" {
			f := b.From
			if !containsFraction(ps.From, ps.To, f) {
				continue
			}
			lo, hi = f, f
		} else if lo >= hi {
			continue
		}
		from, to := lo, hi
		if !pe.Forward {
			from, to = hi, lo
		}
		out = append(out, Occurrence{sequence, j, ps.EdgeID, from, to})
	}
	return out
}
