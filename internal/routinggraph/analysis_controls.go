package routinggraph

import (
	"encoding/json"

	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
)

// This adapter accepts code-owned analysis fields, never caller-native options.
// Both isochrone calls receive the same immutable accepted policy.
func controlledAnalysisRequest(graph string, opt ProfileOptions, path string, fields map[string]any) ([]byte, error) {
	o, e := controlledOptions(graph, opt)
	if e != nil {
		return nil, e
	}
	raw, e := json.Marshal(fields)
	if e != nil || len(raw) > 1<<20 {
		return nil, ErrInput
	}
	var q struct {
		Shape     []TracePoint `json:"shape"`
		Locations []Point      `json:"locations"`
		Contours  []struct {
			Time     *float32 `json:"time"`
			Distance *float32 `json:"distance"`
		} `json:"contours"`
		Filters struct {
			Attributes []string `json:"attributes"`
		} `json:"filters"`
	}
	if json.Unmarshal(raw, &q) != nil {
		return nil, ErrInput
	}
	switch path {
	case "/trace_attributes":
		if len(q.Shape) < 2 || len(q.Shape) > 5000 || len(q.Filters.Attributes) == 0 {
			return nil, ErrInput
		}
		o.Action = enginepb.Options_trace_attributes
		o.ShapeMatch = enginepb.ShapeMatch_map_snap
		o.HasAlternates = &enginepb.Options_Alternates{Alternates: 0}
		o.HasGpsAccuracy = &enginepb.Options_GpsAccuracy{GpsAccuracy: 10}
		o.HasSearchRadius = &enginepb.Options_SearchRadius{SearchRadius: 50}
		o.HasBreakageDistance = &enginepb.Options_BreakageDistance{BreakageDistance: 1000}
		o.FilterAction, o.FilterAttributes = enginepb.FilterAction_include, q.Filters.Attributes
		for _, p := range q.Shape {
			v := controlledLocation(Point{Lon: p.Lon, Lat: p.Lat})
			if p.Time != nil {
				v.HasTime = &enginepb.Location_Time{Time: float64(*p.Time)}
			}
			o.Shape = append(o.Shape, v)
		}
	case "/expansion", "/isochrone":
		if len(q.Locations) != 1 || len(q.Contours) < 1 || len(q.Contours) > 4 {
			return nil, ErrInput
		}
		o.Action = enginepb.Options_isochrone
		if path == "/expansion" {
			o.Action = enginepb.Options_expansion
			o.HasExpansionAction = &enginepb.Options_ExpansionAction{ExpansionAction: enginepb.Options_isochrone}
			o.Dedupe = true
		}
		o.Locations = []*enginepb.Location{controlledLocation(q.Locations[0])}
		o.Polygons = true
		o.HasDenoise = &enginepb.Options_Denoise{Denoise: 0}
		o.HasGeneralize = &enginepb.Options_Generalize{Generalize: 0}
		for _, c := range q.Contours {
			v := new(enginepb.Contour)
			if (c.Time == nil) == (c.Distance == nil) {
				return nil, ErrInput
			}
			if c.Time != nil {
				v.HasTime = &enginepb.Contour_Time{Time: *c.Time}
			}
			if c.Distance != nil {
				v.HasDistance = &enginepb.Contour_Distance{Distance: *c.Distance}
			}
			o.Contours = append(o.Contours, v)
		}
	default:
		return nil, ErrInput
	}
	return marshalControlled(o, 1<<20)
}
