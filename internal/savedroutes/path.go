// Package savedroutes owns durable selected paths in the routing domain.
// It is an in-process trusted adapter; no product HTTP routes are mounted.
package savedroutes

import (
	"bytes"
	"encoding/json"
	"errors"
	"math"
	"regexp"
	"slices"
	"time"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/geodesy"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
)

const MaxPathBytes = 524288

// AnnotationBytes bounds an annotation request envelope, which embeds a
// metadata record. Every other saved-route write uses httpapi.ObjectBytes.
const AnnotationBytes = 400000
const MaxAnnotations = 100
const FractionScale = 1000000

var ErrInput = errors.New("INVALID_SAVED_ROUTE")
var ErrComplex = errors.New("SAVED_ROUTE_TOO_COMPLEX")
var ErrArchived = errors.New("SAVED_ROUTE_ARCHIVED")
var ErrPath = errors.New("PATH_REVISION_MISMATCH")
var uuid = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
var identifier = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$`)

// Context pins the complete response and the user's explicit alternative.
// Call Select with an accepted DirectionsCandidateHandler result, never with
// browser-authored geometry. Content hashes establish integrity, not admission.
type Context struct {
	SetID          string `json:"set_id"`
	Alternative    int    `json:"selected_alternative"`
	ProfileGate    string `json:"profile_gate"`
	Coverage       string `json:"coverage_snapshot"`
	CoverageSource string `json:"coverage_source_release_id"`
}
type roadBindingDocument struct {
	CatalogSHA256 string       `json:"catalog_sha256"`
	Spans         []roads.Span `json:"spans"`
}

type pathDocument struct {
	Schema      int                         `json:"schema_version"`
	Engine      string                      `json:"engine_image"`
	Context     Context                     `json:"selection"`
	Options     routinggraph.ProfileOptions `json:"options"`
	Direction   routinggraph.Direction      `json:"direction"`
	Snapped     [][2]float64                `json:"snapped_locations"`
	RoadBinding *roadBindingDocument        `json:"road_binding,omitempty"`
}
type Path struct {
	raw []byte
	doc pathDocument
}

func (p Path) JSON() []byte   { return bytes.Clone(p.raw) }
func (p Path) SHA256() string { return digest.Hex(p.raw) }

// Native returns an independent copy of the accepted calculation for trusted
// post-calculation adapters. Mutating it cannot alter the durable/staged path.
func (p Path) Native() (routinggraph.Direction, routinggraph.ProfileOptions) {
	var doc pathDocument
	_ = json.Unmarshal(p.raw, &doc)
	return doc.Direction, doc.Options
}

func metric(v float64) bool { return !math.IsNaN(v) && !math.IsInf(v, 0) && v >= 0 }

// Select pins the calculated direction, after checking that it is whole and unchanged.
func Select(d routinggraph.Direction, o routinggraph.ProfileOptions, c Context) (Path, error) {
	if !c.valid() || !calculated(d, o) || !requested(d, c) || !identified(d) {
		return Path{}, ErrInput
	}
	snapped, err := joinLegs(d)
	if err != nil {
		return Path{}, err
	}
	doc := pathDocument{Schema: 1, Engine: routinggraph.EngineImage, Context: c, Options: o, Direction: d, Snapped: snapped}
	raw, err := json.Marshal(doc)
	if err != nil {
		return Path{}, ErrInput
	}
	if len(raw) > MaxPathBytes {
		return Path{}, ErrComplex
	}
	if json.Unmarshal(raw, &doc) != nil {
		return Path{}, ErrInput
	}
	return Path{raw, doc}, nil
}

func (c Context) valid() bool {
	return identifier.MatchString(c.SetID) && c.Alternative >= 0 && c.Alternative <= 2 && identifier.MatchString(c.ProfileGate) && identifier.MatchString(c.Coverage) && identifier.MatchString(c.CoverageSource)
}

// calculated says whether the engine made this direction for this profile, and its coverage was checked.
func calculated(d routinggraph.Direction, o routinggraph.ProfileOptions) bool {
	if !identifier.MatchString(d.GraphRelease) || !identifier.MatchString(d.ID) || !d.DetailsValid() || !d.CoverageValidated || d.ProductionAdmitted || d.ETAModel != "static_model" {
		return false
	}
	release, err := o.Release(d.GraphRelease)
	if err != nil || release != d.ProfileRelease || d.Profile != o.Profile || o.ExcludeFerries && d.UsesFerry {
		return false
	}
	at, err := time.Parse(time.RFC3339Nano, d.ComputedAt)
	_, offset := at.Zone()
	return err == nil && offset == 0
}

// requested checks the stops: one leg between each two, and alternatives for two stops only.
func requested(d routinggraph.Direction, c Context) bool {
	stops := len(d.Requested)
	if stops < 2 || stops > routinggraph.RouteLocationLimit || stops > 2 && c.Alternative != 0 || len(d.Legs) != stops-1 || len(d.EdgeWalks) != len(d.Legs) || len(d.ManeuverModes) != len(d.Legs) {
		return false
	}
	for i, p := range d.Requested {
		if !geodesy.Valid([2]float64{p.Lon, p.Lat}) || i > 0 && p == d.Requested[i-1] {
			return false
		}
	}
	return true
}

// identified verifies the native directions identity using precisely its pre-ID shape.
func identified(d routinggraph.Direction) bool {
	id := d.ID
	d.ID, d.ComputedAt, d.CoverageValidated = "", "", false
	raw, err := json.Marshal(d)
	return err == nil && id == "sha256:"+digest.Hex(raw)
}

// joinLegs checks that every leg goes on where the one before it ended, and gives the start, the joins and the end.
func joinLegs(d routinggraph.Direction) ([][2]float64, error) {
	vertices, distance, duration := 0, 0.0, 0.0
	snapped := make([][2]float64, 0, len(d.Requested))
	for i, l := range d.Legs {
		vertices += len(l.Geometry)
		if vertices > routinggraph.RouteVertexLimit {
			return nil, ErrComplex
		}
		if l.Index != i || len(d.ManeuverModes[i]) != len(l.Maneuvers) || !legValid(l, d.EdgeWalks[i]) {
			return nil, ErrInput
		}
		if i == 0 {
			snapped = append(snapped, l.Geometry[0])
		} else if l.Geometry[0] != snapped[i] {
			return nil, ErrInput
		}
		snapped = append(snapped, l.Geometry[len(l.Geometry)-1])
		distance += l.Distance
		duration += l.Duration
	}
	// Match the owning native route contract: each kilometre summary is
	// independently rounded to three decimals. Preserve both returned values.
	if !metric(d.Distance) || !metric(d.Duration) || math.Abs(distance-d.Distance) > float64(len(d.Legs)+1) || math.Abs(duration-d.Duration) > .01*float64(len(d.Legs)+1) {
		return nil, ErrInput
	}
	return snapped, nil
}

// legValid wants edges that cover the geometry without a gap, and manoeuvres inside it.
func legValid(l routinggraph.Leg, walk []routinggraph.ProfileEdge) bool {
	last := len(l.Geometry) - 1
	if last < 1 || !metric(l.Distance) || !metric(l.Duration) || len(l.Maneuvers) == 0 || len(l.Maneuvers) > routinggraph.RouteVertexLimit || len(walk) == 0 || len(walk) > routinggraph.RouteVertexLimit {
		return false
	}
	for _, p := range l.Geometry {
		if !geodesy.Valid(p) {
			return false
		}
	}
	end := 0
	for _, edge := range walk {
		if !roads.DecimalID(edge.ID) || !roads.DecimalID(edge.Way) || edge.Begin != end || edge.End <= edge.Begin || edge.End > last {
			return false
		}
		end = edge.End
	}
	for _, m := range l.Maneuvers {
		if m.Begin < 0 || m.End < m.Begin || m.End > last || !metric(m.Distance) || !metric(m.Duration) || len(m.Instruction) > 16384 {
			return false
		}
	}
	return end == last
}

func restore(raw []byte) (Path, error) {
	if len(raw) > MaxPathBytes {
		return Path{}, ErrComplex
	}
	var d pathDocument
	if json.Unmarshal(raw, &d) != nil || d.Schema != 1 || d.Engine != routinggraph.EngineImage {
		return Path{}, ErrInput
	}
	p, e := Select(d.Direction, d.Options, d.Context)
	if e != nil {
		return Path{}, ErrInput
	}
	if d.RoadBinding != nil {
		p, e = p.withRoadBinding(d.RoadBinding)
	}
	if e != nil || !bytes.Equal(p.raw, raw) {
		return Path{}, ErrInput
	}
	return p, nil
}

// WithRoadBinding retains the output of the worker's verified native trace.
// Only the trusted publisher calls it. A browser selection contains no binding.
func (p Path) WithRoadBinding(binding roads.Path) (Path, error) {
	d := p.doc.Direction
	if binding.ID != d.ID || binding.Graph != d.GraphRelease || binding.Profile != d.ProfileRelease || binding.Revision != roadBindingRevision(d) {
		return Path{}, ErrInput
	}
	return p.withRoadBinding(&roadBindingDocument{CatalogSHA256: binding.CatalogSHA256, Spans: binding.Spans})
}

func roadBindingRevision(direction routinggraph.Direction) string {
	return "sha256:" + digest.Hex([]byte(direction.ComputedAt))
}

func (p Path) withRoadBinding(binding *roadBindingDocument) (Path, error) {
	if !roadCatalogDigest.MatchString(binding.CatalogSHA256) || len(binding.Spans) == 0 || len(binding.Spans) > roads.MaxSpans {
		return Path{}, ErrInput
	}
	next := 0
	for _, leg := range p.doc.Direction.EdgeWalks {
		for _, edge := range leg {
			if next >= len(binding.Spans) {
				return Path{}, ErrInput
			}
			span := binding.Spans[next]
			if span.EdgeID != edge.ID || span.From < 0 || span.From > roads.FractionScale ||
				span.To < 0 || span.To > roads.FractionScale || span.From == span.To ||
				(span.From < span.To) != edge.Forward {
				return Path{}, ErrInput
			}
			next++
		}
	}
	if next != len(binding.Spans) {
		return Path{}, ErrInput
	}
	p.doc.RoadBinding = &roadBindingDocument{CatalogSHA256: binding.CatalogSHA256, Spans: slices.Clone(binding.Spans)}
	raw, err := json.Marshal(p.doc)
	if err != nil || len(raw) > MaxPathBytes {
		return Path{}, ErrComplex
	}
	p.raw = raw
	return p, nil
}

var roadCatalogDigest = regexp.MustCompile(`^[a-f0-9]{64}$`)

// RoadBinding is independently copied and still requires the exact configured
// catalogue and current metadata publication checks before projection.
func (p Path) RoadBinding() (roads.Path, bool) {
	binding := p.doc.RoadBinding
	if binding == nil {
		return roads.Path{}, false
	}
	d := p.doc.Direction
	return roads.Path{
		ID: d.ID, Revision: roadBindingRevision(d), Graph: d.GraphRelease, Profile: d.ProfileRelease,
		CatalogSHA256: binding.CatalogSHA256, Spans: slices.Clone(binding.Spans),
	}, true
}

// Position is on an exact segment of a saved leg's polyline, in integer ppm.
// These are path geometry fractions, NOT native edge fractions or road facts.
type Position struct {
	Leg      int `json:"leg"`
	Segment  int `json:"segment"`
	Fraction int `json:"fraction_ppm"`
}
type Scope struct {
	Kind  string    `json:"kind"`
	Start *Position `json:"start,omitempty"`
	End   *Position `json:"end,omitempty"`
}

func (p Path) anchor(x Position) ([2]float64, error) {
	if x.Leg < 0 || x.Leg >= len(p.doc.Direction.Legs) {
		return [2]float64{}, ErrInput
	}
	g := p.doc.Direction.Legs[x.Leg].Geometry
	if x.Segment < 0 || x.Segment >= len(g)-1 || x.Fraction < 0 || x.Fraction > FractionScale || x.Fraction == FractionScale && x.Segment != len(g)-2 {
		return [2]float64{}, ErrInput
	}
	a, b := g[x.Segment], g[x.Segment+1]
	if a == b {
		return [2]float64{}, ErrInput
	}
	f := float64(x.Fraction) / FractionScale
	return [2]float64{a[0] + (b[0]-a[0])*f, a[1] + (b[1]-a[1])*f}, nil
}
func before(a, b Position) bool {
	return a.Leg < b.Leg || a.Leg == b.Leg && (a.Segment < b.Segment || a.Segment == b.Segment && a.Fraction < b.Fraction)
}

func (p Path) offset(x Position) int64 {
	n := 0
	for i := 0; i < x.Leg; i++ {
		n += len(p.doc.Direction.Legs[i].Geometry) - 1
	}
	return int64(n+x.Segment)*FractionScale + int64(x.Fraction)
}
func (p Path) anchors(s Scope) ([][2]float64, error) {
	if s.Kind == "whole_route" && s.Start == nil && s.End == nil {
		return [][2]float64{}, nil
	}
	if s.Start == nil || s.Kind != "point" && s.Kind != "segment" || s.Kind == "point" && s.End != nil {
		return nil, ErrInput
	}
	a, e := p.anchor(*s.Start)
	if e != nil {
		return nil, e
	}
	if s.Kind == "point" {
		return [][2]float64{a}, nil
	}
	if s.End == nil || !before(*s.Start, *s.End) {
		return nil, ErrInput
	}
	b, e := p.anchor(*s.End)
	if e != nil {
		return nil, e
	}
	if p.offset(*s.End) <= p.offset(*s.Start) {
		return nil, ErrInput
	}
	return [][2]float64{a, b}, nil
}
