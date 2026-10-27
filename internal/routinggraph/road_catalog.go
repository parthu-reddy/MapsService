package routinggraph

import (
	"context"
	"encoding/json"
	"math"
	"slices"
	"strconv"
	"time"

	"google.golang.org/protobuf/proto"
	"mapsservice.local/maps/internal/nativevalhalla/enginepb"
	"mapsservice.local/maps/internal/routingcontrols"
)

// NativeRoadEdge is graph-local evidence, never a name/proximity association.
type NativeRoadEdge struct {
	ID, Way, EndNode string
	Forward          bool
	Shape            [][2]float64 // canonical edge-info order, also for the reverse edge
}
type RoadCatalogEvidence struct {
	graph, profile, source string
	edges                  []NativeRoadEdge
	eligibility            map[string]routingcontrols.Legality
}

// PreferenceLegality is conservative static compiler evidence, not permission
// to travel or a source-admission verdict. Unknown restrictions are absent and
// the existing compiler refuses required preferences without this evidence.
func (e RoadCatalogEvidence) PreferenceLegality() map[string]routingcontrols.Legality {
	out := make(map[string]routingcontrols.Legality, len(e.eligibility))
	for k, v := range e.eligibility {
		out[k] = v
	}
	return out
}

func (e RoadCatalogEvidence) Values() (string, string, string, []NativeRoadEdge) {
	out := slices.Clone(e.edges)
	for i := range out {
		out[i].Shape = slices.Clone(out[i].Shape)
	}
	return e.graph, e.profile, e.source, out
}
func nativeID(n json.Number) bool {
	v, e := strconv.ParseUint(n.String(), 10, 64)
	return e == nil && v > 0 && strconv.FormatUint(v, 10) == n.String()
}

// InspectRoadCatalog returns a bounded subset around operator-selected samples.
// Locate ignores one-way direction solely to inspect physical opposite topology.
// This option never reaches routing or path verification; topology is not legality.
func (l Lease) InspectRoadCatalog(parent context.Context, samples []Point, opt ProfileOptions) (RoadCatalogEvidence, error) {
	costing, _, _, controls, e := opt.native()
	if e != nil || len(samples) == 0 || len(samples) > 32 {
		return RoadCatalogEvidence{}, ErrInput
	}
	controls["ignore_oneways"] = true
	for _, p := range samples {
		if !finite(p.Lon) || !finite(p.Lat) || math.Abs(p.Lon) > 180 || math.Abs(p.Lat) > 90 {
			return RoadCatalogEvidence{}, ErrInput
		}
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	if _, e = l.Check(ctx); e != nil {
		return RoadCatalogEvidence{}, e
	}
	select {
	case l.pool.gate <- struct{}{}:
		defer func() { <-l.pool.gate }()
	default:
		return RoadCatalogEvidence{}, ErrBusy
	}
	out := RoadCatalogEvidence{graph: l.GraphRelease, source: l.pool.manifest.SourceSHA}
	out.profile, _ = opt.Release(l.GraphRelease)
	seen := map[string]NativeRoadEdge{}
	for _, p := range samples {
		body, _ := json.Marshal(map[string]any{"locations": []any{map[string]any{"lon": p.Lon, "lat": p.Lat, "radius": 10, "search_cutoff": 10, "minimum_reachability": 0}}, "costing": costing, "costing_options": map[string]any{costing: controls}, "verbose": true})
		raw, e := l.profileCall(ctx, "/locate", body)
		if e != nil {
			return RoadCatalogEvidence{}, e
		}
		type row struct {
			ID struct {
				Value json.Number `json:"value"`
			} `json:"edge_id"`
			Info struct {
				Way   json.Number `json:"way_id"`
				Shape string      `json:"shape"`
			} `json:"edge_info"`
			Edge struct {
				Forward *bool `json:"forward"`
				End     struct {
					Value json.Number `json:"value"`
				} `json:"end_node"`
			} `json:"edge"`
		}
		var doc []struct {
			Edges    []row `json:"edges"`
			Filtered []row `json:"filtered_edges"`
		}
		if json.Unmarshal(raw, &doc) != nil || len(doc) != 1 || len(doc[0].Edges)+len(doc[0].Filtered) > 128 {
			return RoadCatalogEvidence{}, ErrResponse
		}
		for _, v := range append(doc[0].Edges, doc[0].Filtered...) {
			shape, err := routeShape(v.Info.Shape)
			if err != nil || len(shape) > 256 || !nativeID(v.ID.Value) || !nativeID(v.Info.Way) || !nativeID(v.Edge.End.Value) || v.Edge.Forward == nil {
				return RoadCatalogEvidence{}, ErrResponse
			}
			edge := NativeRoadEdge{v.ID.Value.String(), v.Info.Way.String(), v.Edge.End.Value.String(), *v.Edge.Forward, shape}
			if old, ok := seen[edge.ID]; ok {
				if old.Way != edge.Way || old.EndNode != edge.EndNode || old.Forward != edge.Forward || !slices.Equal(old.Shape, edge.Shape) {
					return RoadCatalogEvidence{}, ErrResponse
				}
				continue
			}
			seen[edge.ID] = edge
			out.edges = append(out.edges, edge)
			if len(out.edges) > 128 {
				return RoadCatalogEvidence{}, ErrResponse
			}
		}
	}
	if len(out.edges) == 0 {
		return RoadCatalogEvidence{}, ErrResponse
	}
	return out, nil
}

type NativeRoadSpan struct {
	ID, Way    string
	Forward    bool
	From, To   float64
	Begin, End int
}
type RoadPathEvidence struct {
	graph, profile string
	spans          []NativeRoadSpan
	geometry       [][2]float64
}

func (e RoadPathEvidence) Values() (string, string, []NativeRoadSpan, [][2]float64) {
	return e.graph, e.profile, slices.Clone(e.spans), slices.Clone(e.geometry)
}

// InspectRoadPath cross-checks the unchanged strict directed JSON walk against
// the locked native protobuf walk. JSON rounds partial-edge percentages; only
// protobuf float32 values may establish the fraction bridge. No map_snap fallback.
func (l Lease) InspectRoadPath(parent context.Context, leg Leg, opt ProfileOptions) (RoadPathEvidence, error) {
	expected, e := l.InspectProfilePath(parent, leg, opt)
	if e != nil {
		return RoadPathEvidence{}, e
	}
	costing, _, _, controls, e := opt.native()
	if e != nil {
		return RoadPathEvidence{}, e
	}
	ctx, cancel := context.WithTimeout(parent, 3*time.Second)
	defer cancel()
	select {
	case l.pool.gate <- struct{}{}:
		defer func() { <-l.pool.gate }()
	default:
		return RoadPathEvidence{}, ErrBusy
	}
	shape := make([]Point, len(leg.Geometry))
	for i, p := range leg.Geometry {
		shape[i] = Point{p[0], p[1]}
	}
	body, _ := json.Marshal(map[string]any{"shape": shape, "shape_match": "edge_walk", "costing": costing, "costing_options": map[string]any{costing: controls}, "format": "pbf", "units": "kilometers"})
	raw, e := l.profileCall(ctx, "/trace_attributes", body)
	if e != nil {
		return RoadPathEvidence{}, e
	}
	return parseRoadPath(raw, expected, leg, l.GraphRelease, opt)
}
func parseRoadPath(raw []byte, expected []ProfileEdge, leg Leg, graph string, opt ProfileOptions) (RoadPathEvidence, error) {
	api := new(enginepb.Api)
	if (proto.UnmarshalOptions{RecursionLimit: 32}).Unmarshal(raw, api) != nil || api.GetTrip() == nil || len(api.GetTrip().GetRoutes()) != 1 || len(api.GetTrip().GetRoutes()[0].GetLegs()) != 1 {
		return RoadPathEvidence{}, ErrResponse
	}
	native := api.GetTrip().GetRoutes()[0].GetLegs()[0]
	decoded, e := routeShape(native.GetShape())
	if e != nil {
		return RoadPathEvidence{}, ErrResponse
	}
	compact := [][2]float64{}
	index := make([]int, len(decoded))
	for i, p := range decoded {
		if len(compact) == 0 || p != compact[len(compact)-1] {
			compact = append(compact, p)
		}
		index[i] = len(compact) - 1
	}
	want := [][2]float64{}
	for _, p := range leg.Geometry {
		if len(want) == 0 || p != want[len(want)-1] {
			want = append(want, p)
		}
	}
	if !slices.Equal(compact, want) {
		return RoadPathEvidence{}, ErrResponse
	}
	profile, e := opt.Release(graph)
	if e != nil {
		return RoadPathEvidence{}, e
	}
	out := RoadPathEvidence{graph: graph, profile: profile, geometry: slices.Clone(want)}
	for _, node := range native.GetNode() {
		edge := node.GetEdge()
		if edge == nil {
			continue
		}
		begin, end := int(edge.GetBeginShapeIndex()), int(edge.GetEndShapeIndex())
		if begin < 0 || end < begin || end >= len(index) {
			return RoadPathEvidence{}, ErrResponse
		}
		if index[begin] == index[end] {
			continue
		} // pinned zero-length terminal edge only
		from, to := float64(edge.GetSourceAlongEdge()), float64(edge.GetTargetAlongEdge())
		if !finite(from) || !finite(to) || from < 0 || to > 1 || from >= to || edge.GetLengthKm() <= 0 || !finite(float64(edge.GetLengthKm())) || len(out.spans) >= len(expected) {
			return RoadPathEvidence{}, ErrResponse
		}
		v := expected[len(out.spans)]
		if strconv.FormatUint(edge.GetId(), 10) != v.ID || strconv.FormatUint(edge.GetWayId(), 10) != v.Way || edge.GetForward() != v.Forward || index[begin] != v.Begin || index[end] != v.End {
			return RoadPathEvidence{}, ErrResponse
		}
		out.spans = append(out.spans, NativeRoadSpan{v.ID, v.Way, v.Forward, from, to, v.Begin, v.End})
	}
	if len(out.spans) == 0 || len(out.spans) != len(expected) {
		return RoadPathEvidence{}, ErrResponse
	}
	return out, nil
}
