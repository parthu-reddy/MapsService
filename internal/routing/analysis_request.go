package routing

import (
	"bytes"
	"encoding/json"
	"math"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routinganalysis"
	"mapsservice.local/maps/internal/routinggraph"
)

type analysisRequest struct {
	Profile          string                     `json:"profile"`
	Vehicle          *routinggraph.Vehicle      `json:"vehicle,omitempty"`
	ExcludeFerries   bool                       `json:"exclude_ferries,omitempty"`
	GraphRelease     string                     `json:"graph_release,omitempty"`
	ProfileRelease   string                     `json:"profile_release,omitempty"`
	ProfileGate      string                     `json:"profile_gate,omitempty"`
	CoverageSnapshot string                     `json:"coverage_snapshot,omitempty"`
	Sources          []httpapi.Coordinate       `json:"sources,omitempty"`
	Targets          []httpapi.Coordinate       `json:"targets,omitempty"`
	Stops            []httpapi.Coordinate       `json:"stops,omitempty"`
	EndpointPolicy   string                     `json:"endpoint_policy,omitempty"`
	Trace            []routinggraph.TracePoint  `json:"trace,omitempty"`
	Origin           *httpapi.Coordinate        `json:"origin,omitempty"`
	Metric           string                     `json:"metric,omitempty"`
	Cutoffs          []float64                  `json:"cutoffs,omitempty"`
	Geometry         []routinganalysis.Position `json:"geometry,omitempty"`
	Spacing          float64                    `json:"spacing_m,omitempty"`
	Unit             string                     `json:"elevation_unit,omitempty"`
	Interpolation    string                     `json:"interpolation,omitempty"`
	DEMRelease       string                     `json:"dem_release,omitempty"`
	present          map[string]json.RawMessage
}

func (q *analysisRequest) UnmarshalJSON(raw []byte) error {
	var fields map[string]json.RawMessage
	if json.Unmarshal(raw, &fields) != nil || fields == nil {
		return routinggraph.ErrInput
	}
	for _, v := range fields {
		if bytes.Equal(bytes.TrimSpace(v), []byte("null")) {
			return routinggraph.ErrInput
		}
	}
	type plain analysisRequest
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode((*plain)(q)) != nil {
		return routinggraph.ErrInput
	}
	q.present = fields
	base := map[string]json.RawMessage{"locations": json.RawMessage(`[]`)}
	for _, name := range []string{"profile", "vehicle", "exclude_ferries", "graph_release", "profile_release", "profile_gate", "coverage_snapshot"} {
		if v, ok := fields[name]; ok {
			base[name] = v
		}
	}
	b, _ := json.Marshal(base)
	var profile ProfileCandidateRequest
	if profile.UnmarshalJSON(b) != nil {
		return routinggraph.ErrInput
	}
	for _, name := range []string{"sources", "targets", "stops", "trace"} {
		if fields[name] == nil {
			continue
		}
		var values []map[string]json.RawMessage
		if json.Unmarshal(fields[name], &values) != nil {
			return routinggraph.ErrInput
		}
		for _, v := range values {
			if e := analysisCoordinate(v, name == "trace"); e != nil {
				return e
			}
		}
	}
	if fields["origin"] != nil {
		var v map[string]json.RawMessage
		if json.Unmarshal(fields["origin"], &v) != nil {
			return routinggraph.ErrInput
		}
		if e := analysisCoordinate(v, false); e != nil {
			return e
		}
	}
	if fields["geometry"] != nil {
		var v [][]json.RawMessage
		if json.Unmarshal(fields["geometry"], &v) != nil {
			return routinggraph.ErrInput
		}
		for _, p := range v {
			if len(p) != 2 || bytes.Equal(bytes.TrimSpace(p[0]), []byte("null")) || bytes.Equal(bytes.TrimSpace(p[1]), []byte("null")) {
				return routinggraph.ErrInput
			}
		}
	}
	if q.DEMRelease != "" && !releasePattern.MatchString(q.DEMRelease) {
		return routinggraph.ErrInput
	}
	return nil
}
func analysisCoordinate(v map[string]json.RawMessage, trace bool) error {
	if len(v) < 2 || len(v) > 2 && (!trace || len(v) != 3) || v["lon"] == nil || v["lat"] == nil {
		return routinggraph.ErrInput
	}
	for k, x := range v {
		if k != "lon" && k != "lat" && !(trace && k == "time") || bytes.Equal(bytes.TrimSpace(x), []byte("null")) {
			return routinggraph.ErrInput
		}
	}
	return nil
}
func pointsOf(values []httpapi.Coordinate) ([]routinggraph.Point, error) {
	points := make([]routinggraph.Point, len(values))
	for i, v := range values {
		if !v.Valid() {
			return nil, routinggraph.ErrInput
		}
		points[i] = routinggraph.Point{Lon: *v.Longitude, Lat: *v.Latitude}
	}
	return points, nil
}
func (q analysisRequest) options() routinggraph.ProfileOptions {
	return routinggraph.ProfileOptions{Profile: q.Profile, Vehicle: q.Vehicle, ExcludeFerries: q.ExcludeFerries}
}
func (q analysisRequest) elevation() routinganalysis.ElevationRequest {
	return routinganalysis.ElevationRequest{Geometry: q.Geometry, Spacing: q.Spacing, Unit: q.Unit, Interpolation: q.Interpolation, Graph: q.GraphRelease, DEMRelease: q.DEMRelease}
}
func (q analysisRequest) validate(kind string) error {
	allowed := map[string]bool{}
	if kind != "elevation" {
		if q.Profile == "transit" || q.Profile == "motorcycle" {
			return routinggraph.ErrProfileLegality
		}
		for _, n := range []string{"profile", "vehicle", "exclude_ferries", "graph_release", "profile_release", "profile_gate", "coverage_snapshot"} {
			allowed[n] = true
		}
		if _, e := q.options().Release(q.GraphRelease); e != nil {
			return e
		}
	}
	keys := map[string][]string{"matrix": {"sources", "targets"}, "optimise": {"stops", "endpoint_policy"}, "match": {"trace"}, "isochrones": {"origin", "metric", "cutoffs"}, "elevation": {"geometry", "spacing_m", "elevation_unit", "interpolation", "graph_release", "dem_release"}}
	for _, n := range keys[kind] {
		allowed[n] = true
	}
	for n := range q.present {
		if !allowed[n] {
			return routinggraph.ErrInput
		}
	}
	switch kind {
	case "matrix":
		if len(q.Sources) < 1 || len(q.Targets) < 1 || len(q.Sources) > routinganalysis.MatrixLimit || len(q.Targets) > routinganalysis.MatrixLimit {
			return routinganalysis.ErrInput
		}
		if _, e := pointsOf(q.Sources); e != nil {
			return e
		}
		if _, e := pointsOf(q.Targets); e != nil {
			return e
		}
	case "optimise":
		if len(q.Stops) < 2 || len(q.Stops) > routinganalysis.StopLimit || q.EndpointPolicy != "fixed_start_fixed_end" && q.EndpointPolicy != "fixed_start_roundtrip" {
			return routinganalysis.ErrInput
		}
		if _, e := pointsOf(q.Stops); e != nil {
			return e
		}
	case "match":
		if len(q.Trace) < 2 || len(q.Trace) > routinganalysis.TraceLimit {
			return routinganalysis.ErrInput
		}
		for i, v := range q.Trace {
			if math.IsNaN(v.Lon) || math.IsNaN(v.Lat) || math.IsInf(v.Lon, 0) || math.IsInf(v.Lat, 0) || math.Abs(v.Lon) > 180 || math.Abs(v.Lat) > 90 || (v.Time == nil) != (q.Trace[0].Time == nil) || v.Time != nil && (*v.Time < 0 || *v.Time > 4102444800) || i > 0 && v.Time != nil && *v.Time <= *q.Trace[i-1].Time {
				return routinggraph.ErrInput
			}
		}
	case "isochrones":
		if q.Origin == nil || !q.Origin.Valid() || q.Metric != "time_s" && q.Metric != "distance_m" || len(q.Cutoffs) < 1 || len(q.Cutoffs) > routinganalysis.ContourLimit {
			return routinganalysis.ErrInput
		}
		limit := 3600.0
		if q.Metric == "distance_m" {
			limit = 20000
		}
		for i, v := range q.Cutoffs {
			if math.IsNaN(v) || math.IsInf(v, 0) || v <= 0 || v > limit || i > 0 && v <= q.Cutoffs[i-1] {
				return routinganalysis.ErrInput
			}
		}
	case "elevation":
		if !releasePattern.MatchString(q.GraphRelease) {
			return routinggraph.ErrInput
		}
		return q.elevation().Validate()
	default:
		return routinggraph.ErrInput
	}
	return nil
}
