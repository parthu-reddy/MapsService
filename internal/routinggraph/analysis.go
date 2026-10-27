package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"encoding/xml"
	"errors"
	"io"
	"net/http"
	"strconv"
	"strings"
)

var ErrMatchUncertain = errors.New("TRACE_MATCH_UNCERTAIN")
var ErrAnalysisProof = errors.New("ANALYSIS_PATH_PROOF_UNAVAILABLE")

// AnalysisSession checks readiness once for one bounded request. Each native
// response still verifies the sealed graph and exact source/path postconditions.
// It does not cache a graph readiness decision across requests.
type AnalysisSession struct {
	ctx   context.Context
	gate  *ProfileGate
	lease Lease
}

func (g *ProfileGate) BeginAnalysis(ctx context.Context, l Lease) (*AnalysisSession, error) {
	if g == nil || g.graph != l.GraphRelease {
		return nil, ErrProfileLegality
	}
	if _, e := l.Check(ctx); e != nil {
		return nil, e
	}
	return &AnalysisSession{ctx, g, l}, nil
}
func (s *AnalysisSession) Route(points []Point, opt ProfileOptions) (ProfileRoute, error) {
	if e := s.ctx.Err(); e != nil {
		return ProfileRoute{}, e
	}
	if !s.gate.Allows(opt.Profile) {
		return ProfileRoute{}, ErrProfileLegality
	}
	v, _, e := s.lease.guardedProfileRouteReady(s.ctx, points, opt, true)
	return v, e
}

// SameEngine helps the composition refuse shared worker endpoints. The
// operator must still supervise distinct processes; aliases are not attestation.
func (p *Pool) SameEngine(q *Pool) bool { return p != nil && q != nil && p.base == q.base }

func (g *ProfileGate) analysisCall(ctx context.Context, l Lease, opt ProfileOptions, path string, fields map[string]any) ([]byte, error) {
	if g == nil || !g.Allows(opt.Profile) {
		return nil, ErrProfileLegality
	}
	if g.graph != l.GraphRelease {
		return nil, ErrStale
	}
	if path == "/trace_attributes" {
		if e := opt.AnalysisSupport("match"); e != nil {
			return nil, e
		}
	}
	costing, _, _, controls, e := opt.native()
	if e != nil {
		return nil, e
	}
	if _, e = l.Check(ctx); e != nil {
		return nil, e
	}
	fields["costing"], fields["units"], fields["costing_options"] = costing, "kilometers", map[string]any{costing: controls}
	raw, e := json.Marshal(fields)
	media := "application/json"
	if opt.policy != nil {
		raw, e = controlledAnalysisRequest(l.GraphRelease, opt, path, fields)
		media = "application/x-protobuf"
	}
	if e != nil || len(raw) > 1<<20 {
		return nil, ErrInput
	}
	select {
	case l.pool.gate <- struct{}{}:
		defer func() { <-l.pool.gate }()
	default:
		return nil, ErrBusy
	}
	// Advanced traces have their own measured envelope. The ordinary 64 KiB
	// native-route/metadata limits remain unchanged.
	req, _ := http.NewRequestWithContext(ctx, "POST", l.pool.base+path, bytes.NewReader(raw))
	req.Header.Set("Content-Type", media)
	response, e := l.pool.client.Do(req)
	if e != nil {
		return nil, ErrUnavailable
	}
	defer response.Body.Close()
	raw, e = io.ReadAll(io.LimitReader(response.Body, (2<<20)+1))
	if e != nil || len(raw) > 2<<20 {
		return nil, ErrResponse
	}
	m, e := Verify(ctx, l.pool.root)
	if e != nil || m.Release != l.GraphRelease || ctx.Err() != nil {
		return nil, ErrUnavailable
	}
	if response.StatusCode != 200 {
		var failure struct {
			Code int `json:"error_code"`
		}
		if response.StatusCode == 400 && json.Unmarshal(raw, &failure) == nil && path == "/trace_attributes" && (failure.Code == 442 || failure.Code == 443 || failure.Code == 444 || failure.Code == 172) {
			return nil, ErrMatchUncertain
		}
		return nil, ErrUnavailable
	}
	var warnings struct {
		Warnings []struct {
			Code int `json:"code"`
		} `json:"warnings"`
	}
	if json.Unmarshal(raw, &warnings) != nil {
		return nil, ErrResponse
	}
	for _, v := range warnings.Warnings {
		if v.Code == 500 {
			return nil, ErrResponse
		}
	}
	return raw, nil
}

// InspectAnalysisGeometry verifies an exact engine-generated path and the W04
// conservative source-access policy. HMM output never establishes road authority.
func (g *ProfileGate) InspectAnalysisGeometry(ctx context.Context, l Lease, opt ProfileOptions, shape [][2]float64) ([]ProfileEdge, error) {
	if g == nil || !g.Allows(opt.Profile) || g.graph != l.GraphRelease {
		return nil, ErrProfileLegality
	}
	if len(shape) < 2 || len(shape) > RouteVertexLimit {
		return nil, ErrAnalysisProof
	}
	walks, e := l.directionAccess(ctx, Route{Legs: []Leg{{Geometry: shape}}}, opt)
	if e != nil {
		return nil, e
	}
	return walks[0], nil
}

type TracePoint struct {
	Lon  float64 `json:"lon"`
	Lat  float64 `json:"lat"`
	Time *int64  `json:"time,omitempty"`
}
type MatchedPoint struct {
	Lon                *float64 `json:"lon"`
	Lat                *float64 `json:"lat"`
	Type               string   `json:"type"`
	Edge               *int     `json:"edge_index"`
	Distance           *float64 `json:"distance_from_trace_point"`
	BeginDiscontinuity bool     `json:"begin_route_discontinuity"`
	EndDiscontinuity   bool     `json:"end_route_discontinuity"`
}
type TraceMatch struct {
	Geometry        [][2]float64   `json:"geometry"`
	Edges           []ProfileEdge  `json:"edges"`
	Points          []MatchedPoint `json:"matched_points"`
	Confidence      *float64       `json:"native_relative_confidence"`
	Alternatives    int            `json:"alternative_count"`
	Quality         string         `json:"quality"`
	DurableBinding  bool           `json:"durable_road_binding"`
	Input           []TracePoint   `json:"input"`
	TimestampPolicy string         `json:"timestamp_policy"`
}

func (g *ProfileGate) Match(ctx context.Context, l Lease, opt ProfileOptions, points []TracePoint) (TraceMatch, error) {
	if len(points) < 2 || len(points) > 5000 {
		return TraceMatch{}, ErrInput
	}
	for i, p := range points {
		if !finite(p.Lon) || !finite(p.Lat) || p.Lon < -180 || p.Lon > 180 || p.Lat < -90 || p.Lat > 90 || (p.Time != nil && (*p.Time < 0 || *p.Time > 4102444800)) || (p.Time == nil) != (points[0].Time == nil) || i > 0 && p.Time != nil && *p.Time <= *points[i-1].Time {
			return TraceMatch{}, ErrInput
		}
	}
	attrs := []string{"shape", "edge.id", "edge.way_id", "edge.forward", "edge.begin_shape_index", "edge.end_shape_index", "edge.travel_mode", "matched.point", "matched.type", "matched.edge_index", "matched.distance_from_trace_point", "matched.begin_route_discontinuity", "matched.end_route_discontinuity"}
	raw, e := g.analysisCall(ctx, l, opt, "/trace_attributes", map[string]any{"shape": points, "shape_match": "map_snap", "shape_format": "polyline6", "alternates": 0, "use_timestamps": false, "trace_options": map[string]any{"search_radius": 50, "gps_accuracy": 10, "breakage_distance": 1000}, "filters": map[string]any{"action": "include", "attributes": attrs}})
	if e != nil {
		return TraceMatch{}, e
	}
	return g.parseMatch(ctx, l, opt, points, raw)
}
func (g *ProfileGate) parseMatch(ctx context.Context, l Lease, opt ProfileOptions, points []TracePoint, raw []byte) (TraceMatch, error) {
	var doc struct {
		Shape      string            `json:"shape"`
		Units      string            `json:"units"`
		Confidence *float64          `json:"confidence_score"`
		Alternates []json.RawMessage `json:"alternate_paths"`
		Points     []MatchedPoint    `json:"matched_points"`
		Edges      []struct {
			ID      json.Number `json:"id"`
			Way     json.Number `json:"way_id"`
			Forward *bool       `json:"forward"`
			Begin   *int        `json:"begin_shape_index"`
			End     *int        `json:"end_shape_index"`
			Mode    string      `json:"travel_mode"`
		} `json:"edges"`
	}
	if json.Unmarshal(raw, &doc) != nil || doc.Units != "kilometers" || doc.Confidence != nil && (!finite(*doc.Confidence) || *doc.Confidence < 0 || *doc.Confidence > 1) || len(doc.Points) != len(points) || len(doc.Edges) < 1 || len(doc.Edges) > RouteVertexLimit || len(doc.Alternates) > 1 {
		return TraceMatch{}, ErrResponse
	}
	shape, e := routeShape(doc.Shape)
	if e != nil {
		return TraceMatch{}, e
	}
	_, mode, _, _, _ := opt.native()
	edges := make([]ProfileEdge, 0, len(doc.Edges))
	last := 0
	for _, v := range doc.Edges {
		a, x := strconv.ParseUint(v.ID.String(), 10, 64)
		b, y := strconv.ParseUint(v.Way.String(), 10, 64)
		if x != nil || y != nil || a == 0 || b == 0 || v.Forward == nil || v.Begin == nil || v.End == nil || *v.Begin != last || *v.End <= *v.Begin || *v.End >= len(shape) || v.Mode != mode && !(mode == "bicycle" && v.Mode == "pedestrian") {
			return TraceMatch{}, ErrMatchUncertain
		}
		last = *v.End
		edges = append(edges, ProfileEdge{v.ID.String(), v.Way.String(), *v.Forward, *v.Begin, *v.End})
	}
	if last != len(shape)-1 {
		return TraceMatch{}, ErrMatchUncertain
	}
	previousEdge := -1
	for i, v := range doc.Points {
		if v.Type != "matched" && v.Type != "interpolated" || v.BeginDiscontinuity || v.EndDiscontinuity || v.Edge == nil || *v.Edge < previousEdge || *v.Edge >= len(edges) || *v.Edge < 0 || v.Lon == nil || v.Lat == nil || v.Distance == nil || !finite(*v.Distance) || *v.Distance < 0 || *v.Distance > 50 || !nearMetres([2]float64{*v.Lon, *v.Lat}, Point{points[i].Lon, points[i].Lat}, 51) {
			return TraceMatch{}, ErrMatchUncertain
		}
		previousEdge = *v.Edge
	}
	verified, e := g.InspectAnalysisGeometry(ctx, l, opt, shape)
	if e != nil {
		return TraceMatch{}, e
	}
	if len(verified) != len(edges) {
		return TraceMatch{}, ErrMatchUncertain
	}
	for i, v := range verified {
		if v.ID != edges[i].ID || v.Way != edges[i].Way || v.Forward != edges[i].Forward {
			return TraceMatch{}, ErrMatchUncertain
		}
	}
	return TraceMatch{Geometry: shape, Edges: edges, Points: doc.Points, Confidence: doc.Confidence, Alternatives: len(doc.Alternates), Quality: "approximate_match_ambiguity_possible", Input: append([]TracePoint(nil), points...), TimestampPolicy: "input_order_retained_timestamps_validated_static_costing_not_elapsed_time"}, nil
}

type NativeIsochrones struct {
	Contours  []json.RawMessage `json:"contours"`
	Traversal [][][2]float64    `json:"traversal"`
	Algorithm string            `json:"algorithm"`
}

// Isochrones retains every expanded edge, including beyond-cutoff expansions.
// The caller must verify coverage of all returned traversal geometry. A clipped
// picture is never a traversal proof. Oversized expansions fail closed.
func (g *ProfileGate) Isochrones(ctx context.Context, l Lease, opt ProfileOptions, origin Point, metric string, cutoffs []float64) (NativeIsochrones, error) {
	if len(cutoffs) < 1 || len(cutoffs) > 4 || !finite(origin.Lon) || !finite(origin.Lat) || origin.Lon < -180 || origin.Lon > 180 || origin.Lat < -90 || origin.Lat > 90 || metric != "time_s" && metric != "distance_m" {
		return NativeIsochrones{}, ErrInput
	}
	nativeKey, scale, limit := "time", 60.0, 3600.0
	if metric == "distance_m" {
		nativeKey, scale, limit = "distance", 1000, 20000
	}
	contours := make([]map[string]float64, len(cutoffs))
	for i, v := range cutoffs {
		if !finite(v) || v <= 0 || v > limit || i > 0 && v <= cutoffs[i-1] {
			return NativeIsochrones{}, ErrInput
		}
		contours[i] = map[string]float64{nativeKey: v / scale}
	}
	fields := map[string]any{"locations": []Point{origin}, "contours": contours, "polygons": true, "denoise": 0, "generalize": 0, "show_locations": false, "action": "isochrone", "dedupe": true, "skip_opposites": false, "expansion_properties": []string{}}
	raw, e := g.analysisCall(ctx, l, opt, "/expansion", fields)
	if e != nil {
		return NativeIsochrones{}, e
	}
	var expansion struct {
		Type     string `json:"type"`
		Features []struct {
			Type     string `json:"type"`
			Geometry struct {
				Type        string       `json:"type"`
				Coordinates [][2]float64 `json:"coordinates"`
			} `json:"geometry"`
		} `json:"features"`
		Properties struct {
			Algorithm string `json:"algorithm"`
		} `json:"properties"`
	}
	if json.Unmarshal(raw, &expansion) != nil || expansion.Type != "FeatureCollection" || expansion.Properties.Algorithm != "dijkstras" || len(expansion.Features) < 1 || len(expansion.Features) > 128 {
		return NativeIsochrones{}, ErrAnalysisProof
	}
	out := NativeIsochrones{Algorithm: expansion.Properties.Algorithm}
	vertices := 0
	for _, v := range expansion.Features {
		if v.Type != "Feature" || v.Geometry.Type != "LineString" {
			return NativeIsochrones{}, ErrAnalysisProof
		}
		shape := v.Geometry.Coordinates
		vertices += len(shape)
		if vertices > 4000 {
			return NativeIsochrones{}, ErrAnalysisProof
		}
		edges, proofErr := g.InspectAnalysisGeometry(ctx, l, opt, shape)
		if proofErr != nil {
			return NativeIsochrones{}, proofErr
		}
		// An expansion edge is not a trip endpoint. In particular, validating
		// destination-only access edge by edge must not authorise through travel.
		if e = rejectExpansionAccess(l, opt, edges); e != nil {
			return NativeIsochrones{}, e
		}
		out.Traversal = append(out.Traversal, shape)
	}
	delete(fields, "action")
	delete(fields, "dedupe")
	delete(fields, "skip_opposites")
	delete(fields, "expansion_properties")
	raw, e = g.analysisCall(ctx, l, opt, "/isochrone", fields)
	if e != nil {
		return NativeIsochrones{}, e
	}
	var doc struct {
		Type     string            `json:"type"`
		Features []json.RawMessage `json:"features"`
	}
	if json.Unmarshal(raw, &doc) != nil || doc.Type != "FeatureCollection" || len(doc.Features) != len(cutoffs) {
		return NativeIsochrones{}, ErrResponse
	}
	out.Contours = make([]json.RawMessage, len(cutoffs))
	seen := map[float64]bool{}
	for _, raw := range doc.Features {
		var v struct {
			Type       string          `json:"type"`
			Geometry   json.RawMessage `json:"geometry"`
			Properties struct {
				Contour *float64 `json:"contour"`
				Metric  string   `json:"metric"`
			} `json:"properties"`
		}
		if json.Unmarshal(raw, &v) != nil || v.Type != "Feature" || v.Properties.Contour == nil || v.Properties.Metric != nativeKey || seen[*v.Properties.Contour] {
			return NativeIsochrones{}, ErrResponse
		}
		found := false
		for i, x := range cutoffs {
			if *v.Properties.Contour == x/scale {
				out.Contours[i] = raw
				found = true
				break
			}
		}
		if !found {
			return NativeIsochrones{}, ErrResponse
		}
		seen[*v.Properties.Contour] = true
	}
	return out, nil
}

func rejectExpansionAccess(l Lease, opt ProfileOptions, edges []ProfileEdge) error {
	raw, e := Read(l.pool.root, "source.osm", 1<<20)
	if e != nil {
		return ErrUnavailable
	}
	var source struct {
		Ways []struct {
			ID   string `xml:"id,attr"`
			Tags []struct {
				K string `xml:"k,attr"`
				V string `xml:"v,attr"`
			} `xml:"tag"`
		} `xml:"way"`
	}
	if xml.Unmarshal(raw, &source) != nil {
		return ErrResponse
	}
	destination := map[string]bool{}
	heights := map[string]string{}
	for _, w := range source.Ways {
		for _, tag := range w.Tags {
			if tag.V == "destination" {
				destination[w.ID] = true
			}
			if tag.K == "maxheight" {
				heights[w.ID] = tag.V
			}
		}
	}
	for _, edge := range edges {
		if destination[edge.Way] {
			return ErrRouteAccess
		}
		// The pinned Dijkstra expansion can seed a restricted initial edge.
		// Never certify it merely because the native request carried the rule.
		// Reuse the inventory's conservative decimal-metre height admission.
		if opt.policy != nil && opt.policy.Policy().Payload.Height > 0 {
			if raw, ok := heights[edge.Way]; ok {
				if !inventoryHeight.MatchString(raw) {
					return ErrAnalysisProof
				}
				limit, err := strconv.ParseFloat(strings.TrimSuffix(raw, " m"), 64)
				if err != nil || !finite(limit) || limit <= 0 || limit > 100 {
					return ErrAnalysisProof
				}
				height := opt.policy.Policy().Payload.Height
				if opt.Vehicle != nil {
					height = max(height, opt.Vehicle.Height)
				}
				if height > limit {
					return ErrRouteAccess
				}
			}
		}
	}
	return nil
}
