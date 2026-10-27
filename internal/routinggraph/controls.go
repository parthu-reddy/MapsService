package routinggraph

import (
	"encoding/json"
	"strconv"

	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/proto"
	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
	"mapsservice.local/maps/internal/routingcontrols"
)

// WithControls accepts only the compiler's opaque immutable acceptance token.
// Neither public JSON nor descriptive metadata can construct this engine input.
func (o ProfileOptions) WithControls(a routingcontrols.Accepted) (ProfileOptions, error) {
	if a.CacheKey() == "" || a.Policy().Profile != o.Profile {
		return ProfileOptions{}, ErrInput
	}
	copy := a
	o.policy = &copy
	if _, e := o.Release(a.Policy().Graph); e != nil {
		return ProfileOptions{}, e
	}
	return o, nil
}

// The pinned HMM matcher ignores polygon exclusions. Do not send an essential
// policy to a computation that cannot enforce it, including direct gate calls.
func (o ProfileOptions) AnalysisSupport(operation string) error {
	if operation == "match" && o.policy != nil && len(o.policy.Policy().Revisions) > 0 {
		return routingcontrols.ErrUnsupported
	}
	return nil
}

func controlledRequest(graph string, points []Point, opt ProfileOptions, alternates int) ([]byte, error) {
	options, e := controlledOptions(graph, opt)
	if e != nil {
		return nil, e
	}
	options.HasAlternates = &enginepb.Options_Alternates{Alternates: uint32(alternates)}
	for _, p := range points {
		options.Locations = append(options.Locations, controlledLocation(p))
	}
	return marshalControlled(options, MetadataLimit)
}

func controlledLocation(p Point) *enginepb.Location {
	return &enginepb.Location{Ll: &enginepb.LatLng{HasLat: &enginepb.LatLng_Lat{Lat: p.Lat}, HasLng: &enginepb.LatLng_Lng{Lng: p.Lon}}, HasMinimumReachability: &enginepb.Location_MinimumReachability{MinimumReachability: 0}, HasRadius: &enginepb.Location_Radius{Radius: 50}}
}

// Share only trusted costing/policy construction. Each operation still owns its
// input, action, output and resource contracts.
func controlledOptions(graph string, opt ProfileOptions) (*enginepb.Options, error) {
	if opt.policy == nil {
		return nil, ErrInput
	}
	if _, e := opt.Release(graph); e != nil {
		return nil, e
	}
	_, _, _, controls, e := opt.native()
	if e != nil {
		return nil, e
	}
	// Native JSON's empty speed_types is the protobuf's explicit zero flow mask.
	// Preserve all ordinary hard access/one-way/vehicle/ferry options.
	delete(controls, "speed_types")
	if t, ok := controls["type"]; ok {
		controls["transport_type"] = t
		delete(controls, "type")
	}
	if t, ok := controls["bicycle_type"]; ok {
		controls["transport_type"] = t
		delete(controls, "bicycle_type")
	}
	controls["flow_mask"] = 0
	policy := opt.policy.Policy()
	if policy.Payload.Height > 0 {
		height, _ := controls["height"].(float64)
		controls["height"] = max(height, policy.Payload.Height)
	}
	raw, _ := json.Marshal(controls)
	cost := new(enginepb.Costing_Options)
	if (protojson.UnmarshalOptions{DiscardUnknown: false}).Unmarshal(raw, cost) != nil {
		return nil, ErrInput
	}
	kind := enginepb.Costing_auto_
	switch opt.Profile {
	case "truck":
		kind = enginepb.Costing_truck
	case "bicycle":
		kind = enginepb.Costing_bicycle
	case "pedestrian":
		kind = enginepb.Costing_pedestrian
	}
	options := &enginepb.Options{Action: enginepb.Options_route, Format: enginepb.Options_json, Units: enginepb.Options_kilometers, CostingType: kind, Costings: map[int32]*enginepb.Costing{int32(kind): {Type: kind, HasOptions: &enginepb.Costing_Options_{Options: cost}}}, HasLanguage: &enginepb.Options_Language{Language: "en-US"}, HasShapeFormat: &enginepb.Options_ShapeFormat{ShapeFormat: enginepb.ShapeFormat_polyline6}}
	latlng := func(lon, lat float64) *enginepb.LatLng {
		return &enginepb.LatLng{HasLat: &enginepb.LatLng_Lat{Lat: lat}, HasLng: &enginepb.LatLng_Lng{Lng: lon}}
	}
	for _, ring := range policy.Payload.Polygons {
		r := new(enginepb.Ring)
		for _, p := range ring {
			r.Coords = append(r.Coords, latlng(p[0], p[1]))
		}
		options.ExcludePolygons = append(options.ExcludePolygons, r)
	}
	for _, f := range policy.Payload.Factors {
		id, e := strconv.ParseUint(f.Edge, 10, 64)
		if e != nil || id == 0 {
			return nil, ErrInput
		}
		cost.CostFactorEdges = append(cost.CostFactorEdges, &enginepb.CostFactorEdge{Id: id, Factor: f.Factor, Start: float64(min(f.From, f.To)) / 1000000, End: float64(max(f.From, f.To)) / 1000000, IgnoreAccessRestrictions: false})
	}
	return options, nil
}

func marshalControlled(options *enginepb.Options, limit int) ([]byte, error) {
	raw, e := (proto.MarshalOptions{Deterministic: true}).Marshal(&enginepb.Api{Options: options})
	if e != nil || len(raw) > limit {
		return nil, ErrInput
	}
	return raw, nil
}
