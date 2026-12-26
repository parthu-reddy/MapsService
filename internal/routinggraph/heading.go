package routinggraph

import (
	"encoding/json"

	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
)

// RouteStop is a stop of a directions request. Only the first one may say a heading: the way a car is driving there, in
// whole degrees clockwise from north. The engine then prefers the side of the road that goes that way (within 60 degrees)
// and falls back to any road beside the stop. It takes 400 without an error, so the limits are kept here.
type RouteStop struct {
	Point
	Heading *int `json:"heading,omitempty"`
}

func validHeading(heading *int) bool { return heading == nil || *heading >= 0 && *heading < 360 }

// RouteStops separates the heading from the places, so that nothing that compares or repeats a stop carries it.
func RouteStops(stops []RouteStop) ([]Point, *int, error) {
	points := make([]Point, len(stops))
	for i, stop := range stops {
		if i > 0 && stop.Heading != nil || !validHeading(stop.Heading) {
			return nil, nil, ErrInput
		}
		points[i] = stop.Point
	}
	if len(stops) == 0 {
		return points, nil, nil
	}
	return points, stops[0].Heading, nil
}

// routeStops and engineStops are the stops of a search in the engine's two request formats. Every route search uses one
// of them, so a heading cannot be lost on one path only.
func routeStops(points []Point, heading *int) []map[string]any {
	out := make([]map[string]any, len(points))
	for i, p := range points {
		out[i] = map[string]any{"lon": p.Lon, "lat": p.Lat, "type": "break", "radius": 50, "search_cutoff": 50, "minimum_reachability": 0}
	}
	if heading != nil {
		out[0]["heading"] = *heading
	}
	return out
}

func engineStops(points []Point, heading *int) []*enginepb.Location {
	out := make([]*enginepb.Location, len(points))
	for i, p := range points {
		out[i] = controlledLocation(p)
	}
	if heading != nil {
		out[0].HasHeading = &enginepb.Location_Heading{Heading: uint32(*heading)}
	}
	return out
}

// TakeHeading removes the heading from the first of a request's stops, for a decoder that allows no other member there.
func TakeHeading(locations json.RawMessage) (json.RawMessage, *int, error) {
	var stops []map[string]json.RawMessage
	if json.Unmarshal(locations, &stops) != nil || len(stops) == 0 || stops[0]["heading"] == nil {
		return locations, nil, nil
	}
	var heading *int
	if json.Unmarshal(stops[0]["heading"], &heading) != nil || heading == nil || !validHeading(heading) {
		return nil, nil, ErrInput
	}
	delete(stops[0], "heading")
	rest, err := json.Marshal(stops)
	return rest, heading, err
}
