package routinggraph

import (
	"encoding/json"
	"google.golang.org/protobuf/encoding/protojson"
	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
	"strconv"
)

type sourceAccessError struct{ edges []uint64 }

func (e *sourceAccessError) Error() string { return ErrRouteAccess.Error() }
func (e *sourceAccessError) Unwrap() error { return ErrRouteAccess }

// Only source-denied directed edges returned by the trusted native walk can
// populate this request. Ordinary access/one-way/vehicle controls remain strict.
func sourceAvoidRequest(points []Point, opt ProfileOptions) ([]byte, error) {
	_, _, _, controls, e := opt.native()
	if e != nil || opt.policy != nil || len(opt.sourceAvoid) > 64 {
		return nil, ErrInput
	}
	delete(controls, "speed_types")
	controls["flow_mask"] = 0
	if v, ok := controls["type"]; ok {
		controls["transport_type"] = v
		delete(controls, "type")
	}
	if v, ok := controls["bicycle_type"]; ok {
		controls["transport_type"] = v
		delete(controls, "bicycle_type")
	}
	raw, _ := json.Marshal(controls)
	cost := new(enginepb.Costing_Options)
	if (protojson.UnmarshalOptions{DiscardUnknown: false}).Unmarshal(raw, cost) != nil {
		return nil, ErrInput
	}
	for _, id := range opt.sourceAvoid {
		if id == 0 {
			return nil, ErrInput
		}
		cost.ExcludeEdges = append(cost.ExcludeEdges, &enginepb.AvoidEdge{HasId: &enginepb.AvoidEdge_Id{Id: id}})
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
	options := &enginepb.Options{Action: enginepb.Options_route, Format: enginepb.Options_json, Units: enginepb.Options_kilometers, CostingType: kind, Costings: map[int32]*enginepb.Costing{int32(kind): {Type: kind, HasOptions: &enginepb.Costing_Options_{Options: cost}}}, HasLanguage: &enginepb.Options_Language{Language: "en-US"}, HasShapeFormat: &enginepb.Options_ShapeFormat{ShapeFormat: enginepb.ShapeFormat_polyline6}, HasAlternates: &enginepb.Options_Alternates{Alternates: 0}}
	for _, p := range points {
		options.Locations = append(options.Locations, controlledLocation(p))
	}
	return marshalControlled(options, MetadataLimit)
}
func deniedEdgeID(edge ProfileEdge) uint64 { id, _ := strconv.ParseUint(edge.ID, 10, 64); return id }
