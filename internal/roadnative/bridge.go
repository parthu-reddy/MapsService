// Package roadnative joins configured durable road groups to verified native
// topology. It is unmounted; explicit operator groups never come from names.
package roadnative

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"math"
	"slices"
	"sort"

	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
)

type Group struct {
	// Either direction may be omitted from the selected catalogue. The native
	// opposite must still uniquely prove physical topology; absence is not proof.
	ForwardID, ReverseID string
	RoadID, Carriageway  string
	Level                int
}
type Bridge struct {
	catalog        *roads.Catalog
	edges          map[string]roads.Edge
	graph, profile string
}

func (b *Bridge) Catalog() *roads.Catalog {
	if b == nil {
		return nil
	}
	return b.catalog
}

func Import(ctx context.Context, l routinggraph.Lease, opt routinggraph.ProfileOptions, samples []routinggraph.Point, groups []Group) (*Bridge, error) {
	if len(groups) == 0 || len(groups) > roads.MaxSpans/2 {
		return nil, roads.ErrInput
	}
	evidence, e := l.InspectRoadCatalog(ctx, samples, opt)
	if e != nil {
		return nil, e
	}
	graph, profile, source, edges := evidence.Values()
	return build(graph, profile, source, edges, groups)
}

// ImportInventory joins explicit operator road groups to a complete offline SDK
// inventory. Sampling is unnecessary; profile legality remains a separate gate.
// Neither native access masks nor OSM ways/names assign a durable road identity.
func ImportInventory(ctx context.Context, l routinggraph.Lease, opt routinggraph.ProfileOptions, raw []byte, seal routinggraph.RoadInventorySeal, groups []Group) (*Bridge, error) {
	if len(groups) == 0 || len(groups) > roads.MaxSpans/2 {
		return nil, roads.ErrInput
	}
	evidence, err := l.InspectRoadInventory(ctx, raw, seal)
	if err != nil {
		return nil, err
	}
	graph, _, source, edges := evidence.Values()
	profile, err := opt.Release(graph)
	if err != nil {
		return nil, err
	}
	return build(graph, profile, source, edges, groups)
}

// InventoryCompiler constructs the existing compiler from exact native/source
// eligibility, instead of an independently authored legality map. Support still
// comes from the trusted pinned engine capability proof. No rule is approved or
// made public; unknown restrictions retain the compiler's fail-closed behavior.
func InventoryCompiler(ctx context.Context, l routinggraph.Lease, opt routinggraph.ProfileOptions, raw []byte, seal routinggraph.RoadInventorySeal, groups []Group, support routingcontrols.Support) (*Bridge, *routingcontrols.Compiler, error) {
	if len(groups) == 0 || len(groups) > roads.MaxSpans/2 {
		return nil, nil, roads.ErrInput
	}
	evidence, err := l.InspectRoadInventory(ctx, raw, seal)
	if err != nil {
		return nil, nil, err
	}
	graph, _, source, edges := evidence.Values()
	profile, err := opt.Release(graph)
	if err != nil {
		return nil, nil, err
	}
	bridge, err := build(graph, profile, source, edges, groups)
	if err != nil {
		return nil, nil, err
	}
	compiler, err := routingcontrols.NewCompiler(bridge.Catalog(), support, evidence.PreferenceLegality())
	if err != nil {
		return nil, nil, err
	}
	return bridge, compiler, nil
}
func build(graph, profile, source string, native []routinggraph.NativeRoadEdge, groups []Group) (*Bridge, error) {
	found := map[string]routinggraph.NativeRoadEdge{}
	for _, e := range native {
		if _, ok := found[e.ID]; ok {
			return nil, roads.ErrInput
		}
		found[e.ID] = e
	}
	doc := roads.CatalogDocument{Schema: 1, Graph: graph, Profile: profile, SourceSHA256: source}
	used := map[string]bool{}
	for _, g := range groups {
		f, fok := found[g.ForwardID]
		r, rok := found[g.ReverseID]
		if g.ForwardID == "" && rok {
			f, fok = uniqueOpposite(r, native)
		}
		if g.ReverseID == "" && fok {
			r, rok = uniqueOpposite(f, native)
		}
		closed := len(f.Shape) >= 4 && f.Shape[0] == f.Shape[len(f.Shape)-1]
		if !fok || !rok || f.ID == r.ID || !f.Forward || r.Forward || f.Way != r.Way || (f.EndNode == r.EndNode) != closed || !slices.Equal(f.Shape, r.Shape) || len(f.Shape) < 2 {
			return nil, roads.ErrReview
		}
		shape := make([]roads.Point, len(f.Shape))
		for i, p := range f.Shape {
			shape[i] = roads.Point(p)
		}
		for _, v := range []routinggraph.NativeRoadEdge{f, r} {
			if v.ID != g.ForwardID && v.ID != g.ReverseID {
				continue
			}
			if used[v.ID] {
				return nil, roads.ErrReview
			}
			used[v.ID] = true
			doc.Edges = append(doc.Edges, roads.Edge{ID: v.ID, Segment: "native:" + f.ID + ":" + r.ID, RoadID: g.RoadID, Carriageway: g.Carriageway, Level: g.Level, Forward: v.Forward, OSMWay: v.Way, Geometry: [2]roads.Point{shape[0], shape[len(shape)-1]}, Nodes: [2]string{r.EndNode, f.EndNode}, Shape: shape})
		}
	}
	sort.Slice(doc.Edges, func(i, j int) bool { return doc.Edges[i].ID < doc.Edges[j].ID })
	c, e := roads.NewCatalog(doc)
	if e != nil {
		return nil, e
	}
	b := &Bridge{catalog: c, edges: map[string]roads.Edge{}, graph: graph, profile: profile}
	// Keep a separate clone: native and caller-owned slices cannot mutate the bridge.
	if json.Unmarshal(c.JSON(), &doc) != nil {
		return nil, roads.ErrInput
	}
	for _, v := range doc.Edges {
		b.edges[v.ID] = v
	}
	return b, nil
}

func uniqueOpposite(edge routinggraph.NativeRoadEdge, native []routinggraph.NativeRoadEdge) (routinggraph.NativeRoadEdge, bool) {
	var opposite routinggraph.NativeRoadEdge
	count := 0
	for _, candidate := range native {
		if candidate.ID != edge.ID && candidate.Forward != edge.Forward && candidate.Way == edge.Way && slices.Equal(candidate.Shape, edge.Shape) {
			opposite = candidate
			count++
		}
	}
	return opposite, count == 1
}

// Path preserves every occurrence and converts native directed fractions to
// canonical physical-edge millionths by nearest rounding. Sub-millionth spans
// that collapse are refused, never widened into another annotation's scope.
func (b *Bridge) Path(evidence routinggraph.RoadPathEvidence, id, revision string) (roads.Path, error) {
	if b == nil {
		return roads.Path{}, roads.ErrGraph
	}
	graph, profile, spans, geometry := evidence.Values()
	if graph != b.graph || profile != b.profile {
		return roads.Path{}, roads.ErrGraph
	}
	out := roads.Path{ID: id, Revision: revision, Graph: graph, Profile: profile, CatalogSHA256: b.catalog.Hash()}
	for _, v := range spans {
		edge, ok := b.edges[v.ID]
		if !ok || edge.OSMWay != v.Way || edge.Forward != v.Forward || v.Begin < 0 || v.End >= len(geometry) || v.End <= v.Begin {
			return roads.Path{}, roads.ErrGraph
		}
		from, to := v.From, v.To
		if !v.Forward {
			from, to = 1-from, 1-to
		}
		s := roads.Span{EdgeID: v.ID, From: int(math.Round(from * roads.FractionScale)), To: int(math.Round(to * roads.FractionScale))}
		if s.From == s.To {
			return roads.Path{}, roads.ErrComplex
		}
		sel, e := b.catalog.Resolve(roads.Request{RoadID: edge.RoadID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{s}, Anchors: [2]roads.Point{roads.Point(geometry[v.Begin]), roads.Point(geometry[v.End])}})
		if e != nil {
			return roads.Path{}, e
		}
		if sel.State() != "matched" {
			return roads.Path{}, roads.ErrReview
		}
		out.Spans = append(out.Spans, s)
	}
	if e := b.catalog.ValidatePath(out); e != nil {
		return roads.Path{}, e
	}
	return out, nil
}

// Direction maps an accepted calculation without asking the engine to calculate
// it again. Exact native trace evidence must agree with every retained directed
// edge, shape and profile. Missing catalogue coverage fails the whole projection.
func (b *Bridge) Direction(ctx context.Context, lease routinggraph.Lease, d routinggraph.Direction, options routinggraph.ProfileOptions) (roads.Path, error) {
	if b == nil || lease.GraphRelease != b.graph || d.GraphRelease != b.graph || d.ProfileRelease != b.profile || len(d.Legs) == 0 || len(d.Legs) != len(d.EdgeWalks) {
		return roads.Path{}, roads.ErrGraph
	}
	profile, err := options.Release(d.GraphRelease)
	if err != nil || profile != b.profile || options.Profile != d.Profile {
		return roads.Path{}, roads.ErrGraph
	}
	// Road path revisions use the catalogue identifier grammar. Hash the literal
	// timestamp so valid RFC3339 +00:00 clocks remain distinct and valid pins too.
	stamp := sha256.Sum256([]byte(d.ComputedAt))
	revision := "sha256:" + hex.EncodeToString(stamp[:])
	out := roads.Path{ID: d.ID, Revision: revision, Graph: b.graph, Profile: b.profile, CatalogSHA256: b.catalog.Hash()}
	for i, leg := range d.Legs {
		evidence, err := lease.InspectRoadPath(ctx, leg, options)
		if err != nil {
			return roads.Path{}, err
		}
		_, _, spans, _ := evidence.Values()
		if len(spans) != len(d.EdgeWalks[i]) {
			return roads.Path{}, roads.ErrGraph
		}
		for j, span := range spans {
			edge := d.EdgeWalks[i][j]
			if span.ID != edge.ID || span.Way != edge.Way || span.Forward != edge.Forward || span.Begin != edge.Begin || span.End != edge.End {
				return roads.Path{}, roads.ErrGraph
			}
		}
		path, err := b.Path(evidence, d.ID, revision)
		if err != nil {
			return roads.Path{}, err
		}
		out.Spans = append(out.Spans, path.Spans...)
		if len(out.Spans) > roads.MaxSpans {
			return roads.Path{}, roads.ErrComplex
		}
	}
	if err := b.catalog.ValidatePath(out); err != nil {
		return roads.Path{}, err
	}
	return out, nil
}
