package routing

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"net/http"
	"strconv"
	"sync"
	"time"

	"google.golang.org/protobuf/proto"
	"mapsservice.local/p02-routing/enginepb"
)

var ErrControl = errors.New("invalid typed routing control")
var ErrControlDenied = errors.New("routing control denied or no longer current")
var ErrUnsupportedControl = errors.New("essential routing control unsupported")
var ErrControlLegality = errors.New("road preference conflicts with verified vehicle or access restrictions")

type ControlKind string

const (
	VehicleConstraint ControlKind = "vehicle_constraints"
	PolygonExclusion  ControlKind = "polygon_exclusion"
	RoadPreference    ControlKind = "road_preference"
)

type ControlRevision struct {
	ID, Revision, Graph string
	Profile             Profile
	Kind                ControlKind
	Approved            bool
	From, Until         time.Time
	HeightMetres        float64
	Polygon             []Point
	Selected            Selection
	Factor              float64
}
type ControlCapabilities struct{ Vehicle, Polygon, RoadPreference bool }
type ControlAuthoriser func(context.Context, string, string) bool
type ControlRegistry struct {
	mu           sync.RWMutex
	epoch        uint64
	rows         map[string]ControlRevision
	capabilities ControlCapabilities
	restrictions map[string]edgeRestrictions
}
type CompiledControls struct {
	graph       string
	profile     Profile
	epoch       uint64
	revisions   map[string]string
	options     *enginepb.Options
	fingerprint string
}

func (c CompiledControls) Fingerprint() string { return c.fingerprint }
func NewControlRegistry(capabilities ControlCapabilities) *ControlRegistry {
	return &ControlRegistry{rows: map[string]ControlRevision{}, capabilities: capabilities}
}
func (r *ControlRegistry) Install(control ControlRevision) error {
	if !safeID.MatchString(control.ID) || !safeID.MatchString(control.Revision) || !validGraph(control.Graph) || !control.Profile.valid() || control.From.IsZero() || !control.Until.After(control.From) {
		return ErrControl
	}
	switch control.Kind {
	case VehicleConstraint:
		if control.Profile != Truck || !finitePositive(control.HeightMetres) || control.HeightMetres < .1 || control.HeightMetres > 10 || len(control.Polygon) > 0 || control.Factor != 0 || len(control.Selected.walk.Edges) > 0 {
			return ErrControl
		}
	case PolygonExclusion:
		if !simpleExclusion(control.Polygon) || control.HeightMetres != 0 || control.Factor != 0 || len(control.Selected.walk.Edges) > 0 {
			return ErrControl
		}
	case RoadPreference:
		if !finitePositive(control.Factor) || control.Factor < .1 || control.Factor > 100 || control.HeightMetres != 0 || len(control.Polygon) > 0 || control.Selected.walk.Graph != control.Graph || len(control.Selected.walk.Edges) == 0 || len(control.Selected.walk.Edges) > 128 {
			return ErrControl
		}
	default:
		return ErrUnsupportedControl
	}
	control.Polygon = append([]Point(nil), control.Polygon...)
	copy := control.Selected.walk
	copy.Edges = append([]Edge(nil), copy.Edges...)
	control.Selected = Selection{copy}
	r.mu.Lock()
	defer r.mu.Unlock()
	if old, exists := r.rows[control.ID]; exists && old.Revision == control.Revision {
		return ErrConflict
	}
	r.rows[control.ID] = control
	r.epoch++
	return nil
}
func (r *ControlRegistry) Withdraw(id string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if c, ok := r.rows[id]; ok {
		c.Approved = false
		r.rows[id] = c
		r.epoch++
	}
}
func (r *ControlRegistry) eligible(ctx context.Context, c ControlRevision, graph string, p Profile, now time.Time, auth ControlAuthoriser) error {
	if c.Graph != graph {
		return ErrGraph
	}
	if c.Profile != p || !c.Approved || now.Before(c.From) || !now.Before(c.Until) || auth == nil || !auth(ctx, c.ID, c.Revision) {
		return ErrControlDenied
	}
	if c.Kind == VehicleConstraint && !r.capabilities.Vehicle || c.Kind == PolygonExclusion && !r.capabilities.Polygon || c.Kind == RoadPreference && !r.capabilities.RoadPreference {
		return ErrUnsupportedControl
	}
	return nil
}
func (r *ControlRegistry) Compile(ctx context.Context, graph string, p Profile, ids []string, now time.Time, auth ControlAuthoriser) (CompiledControls, error) {
	if !validGraph(graph) || !p.valid() || len(ids) == 0 || len(ids) > 16 {
		return CompiledControls{}, ErrControl
	}
	r.mu.RLock()
	defer r.mu.RUnlock()
	kind := enginepb.Costing_auto_
	switch p {
	case Truck:
		kind = enginepb.Costing_truck
	case Bicycle:
		kind = enginepb.Costing_bicycle
	case Pedestrian:
		kind = enginepb.Costing_pedestrian
	}
	cost := new(enginepb.Costing_Options)
	options := &enginepb.Options{Action: enginepb.Options_route, Format: enginepb.Options_pbf, Units: enginepb.Options_kilometers, CostingType: kind, Costings: map[int32]*enginepb.Costing{int32(kind): {Type: kind, HasOptions: &enginepb.Costing_Options_{Options: cost}}}}
	result := CompiledControls{graph: graph, profile: p, epoch: r.epoch, revisions: map[string]string{}, options: options}
	heightSet := false
	edgeSet := map[string]bool{}
	for _, id := range ids {
		if _, exists := result.revisions[id]; exists {
			return CompiledControls{}, ErrControl
		}
		c, ok := r.rows[id]
		if !ok {
			return CompiledControls{}, ErrControlDenied
		}
		if e := r.eligible(ctx, c, graph, p, now, auth); e != nil {
			return CompiledControls{}, e
		}
		result.revisions[id] = c.Revision
		switch c.Kind {
		case VehicleConstraint:
			if heightSet {
				return CompiledControls{}, ErrControl
			}
			heightSet = true
			cost.HasHeight = &enginepb.Costing_Options_Height{Height: float32(c.HeightMetres)}
		case PolygonExclusion:
			ring := new(enginepb.Ring)
			for _, point := range c.Polygon {
				ring.Coords = append(ring.Coords, latLng(point))
			}
			options.ExcludePolygons = append(options.ExcludePolygons, ring)
		case RoadPreference:
			for _, edge := range c.Selected.walk.Edges {
				if edge.Graph != graph || edgeSet[edge.ID] {
					return CompiledControls{}, ErrControl
				}
				edgeSet[edge.ID] = true
				id, e := strconv.ParseUint(edge.ID, 10, 64)
				if e != nil || id == 0 {
					return CompiledControls{}, ErrControl
				}
				cost.CostFactorEdges = append(cost.CostFactorEdges, &enginepb.CostFactorEdge{Id: id, Factor: c.Factor, Start: edge.From, End: edge.To, IgnoreAccessRestrictions: false})
			}
		}
	}
	// Native cost-factor paths can bypass a physical restriction on an initial
	// correlated edge. Verify every preferred edge before pathfinding, and reject
	// conflicting/unknown combinations rather than publishing an illegal path or
	// silently dropping a required control.
	height := 0.0
	if p == Truck {
		height = 4.11
	} else if p == Car {
		height = 1.9
	}
	if heightSet {
		height = float64(cost.GetHeight())
	}
	for _, edge := range cost.CostFactorEdges {
		finding, known := r.restrictions[restrictionKey(graph, p, strconv.FormatUint(edge.Id, 10))]
		if !known || finding.Unknown {
			return CompiledControls{}, ErrUnsupportedControl
		}
		if !finding.Allowed || finding.MaximumHeight > 0 && height > finding.MaximumHeight {
			return CompiledControls{}, ErrControlLegality
		}
	}
	// Deterministic protobuf and sorted JSON maps bind the exact pre-path payload.
	payload, e := (proto.MarshalOptions{Deterministic: true}).Marshal(options)
	if e != nil {
		return CompiledControls{}, e
	}
	contextBytes, _ := json.Marshal(struct {
		Graph     string
		Profile   Profile
		Epoch     uint64
		Revisions map[string]string
	}{graph, p, r.epoch, result.revisions})
	h := sha256.Sum256(append(contextBytes, payload...))
	result.fingerprint = hex.EncodeToString(h[:])
	return result, nil
}
func latLng(point Point) *enginepb.LatLng {
	return &enginepb.LatLng{HasLat: &enginepb.LatLng_Lat{Lat: point.Lat}, HasLng: &enginepb.LatLng_Lng{Lng: point.Lon}}
}

// Execute rechecks the current registry and authority immediately before work.
// Withdrawal waits for a bounded in-flight request; after acknowledgement an
// older compiled payload cannot be used. There is no stale decision cache.
func (r *ControlRegistry) Execute(ctx context.Context, c *Client, compiled CompiledControls, points []Point, now time.Time, auth ControlAuthoriser) (Route, error) {
	if c == nil || compiled.options == nil || compiled.graph != c.graph {
		return Route{}, ErrGraph
	}
	if len(points) < 2 || len(points) > 16 {
		return Route{}, ErrInput
	}
	r.mu.RLock()
	defer r.mu.RUnlock()
	if compiled.epoch != r.epoch {
		return Route{}, ErrControlDenied
	}
	for id, revision := range compiled.revisions {
		current, ok := r.rows[id]
		if !ok || current.Revision != revision {
			return Route{}, ErrControlDenied
		}
		if e := r.eligible(ctx, current, c.graph, compiled.profile, now, auth); e != nil {
			return Route{}, e
		}
	}
	options := proto.Clone(compiled.options).(*enginepb.Options)
	for _, point := range points {
		if !point.valid() {
			return Route{}, ErrInput
		}
		location := &enginepb.Location{Ll: latLng(point)}
		if c.fixture {
			location.HasMinimumReachability = &enginepb.Location_MinimumReachability{MinimumReachability: 0}
			location.HasRadius = &enginepb.Location_Radius{Radius: 10}
		}
		options.Locations = append(options.Locations, location)
	}
	raw, e := proto.Marshal(&enginepb.Api{Options: options})
	if e != nil || len(raw) > 65536 {
		return Route{}, ErrControl
	}
	request, e := http.NewRequestWithContext(ctx, "POST", c.base+"/route", bytes.NewReader(raw))
	if e != nil {
		return Route{}, ErrInput
	}
	request.Header.Set("Content-Type", "application/x-protobuf")
	response, e := c.http.Do(request)
	if e != nil {
		return Route{}, ErrUnavailable
	}
	defer response.Body.Close()
	body, e := io.ReadAll(io.LimitReader(response.Body, 2*1024*1024+1))
	if e != nil || len(body) > 2*1024*1024 {
		return Route{}, ErrResponse
	}
	if c.record != nil {
		c.record(Observation{"route_pbf", raw, body, response.StatusCode})
	}
	if response.StatusCode != 200 {
		return Route{}, ErrUnavailable
	}
	api := new(enginepb.Api)
	if e = (proto.UnmarshalOptions{RecursionLimit: 64}).Unmarshal(body, api); e != nil || len(api.GetDirections().GetRoutes()) == 0 {
		return Route{}, ErrResponse
	}
	result := Route{Graph: c.graph}
	for _, leg := range api.GetDirections().GetRoutes()[0].GetLegs() {
		summary := leg.GetSummary()
		if summary == nil || !finiteNonnegative(float64(summary.GetLength())) || !finiteNonnegative(summary.GetTime()) {
			return Route{}, ErrResponse
		}
		if _, e = DecodePolyline6(leg.GetShape()); e != nil {
			return Route{}, e
		}
		result.Metres += float64(summary.GetLength()) * 1000
		result.Seconds += summary.GetTime()
		result.Shapes = append(result.Shapes, leg.GetShape())
	}
	if len(result.Shapes) == 0 || !finiteNonnegative(result.Metres) || !finiteNonnegative(result.Seconds) {
		return Route{}, ErrResponse
	}
	return result, nil
}
func simpleExclusion(ring []Point) bool {
	if len(ring) < 4 || len(ring) > 65 || ring[0] != ring[len(ring)-1] {
		return false
	}
	area := 0.0
	for i, p := range ring {
		if !p.valid() {
			return false
		}
		if i > 0 {
			a := ring[i-1]
			if a == p || math.Abs(a.Lon-p.Lon) > 180 {
				return false
			}
			area += a.Lon*p.Lat - p.Lon*a.Lat
		}
	}
	if area == 0 {
		return false
	}
	orientation := func(a, b, c Point) float64 { return (b.Lon-a.Lon)*(c.Lat-a.Lat) - (b.Lat-a.Lat)*(c.Lon-a.Lon) }
	for i := 0; i < len(ring)-1; i++ {
		for j := i + 2; j < len(ring)-1; j++ {
			if i == 0 && j == len(ring)-2 {
				continue
			}
			a, b, c, d := ring[i], ring[i+1], ring[j], ring[j+1]
			x, y, z, w := orientation(a, b, c), orientation(a, b, d), orientation(c, d, a), orientation(c, d, b)
			if x*y <= 0 && z*w <= 0 && math.Max(math.Min(a.Lon, b.Lon), math.Min(c.Lon, d.Lon)) <= math.Min(math.Max(a.Lon, b.Lon), math.Max(c.Lon, d.Lon)) && math.Max(math.Min(a.Lat, b.Lat), math.Min(c.Lat, d.Lat)) <= math.Min(math.Max(a.Lat, b.Lat), math.Max(c.Lat, d.Lat)) {
				return false
			}
		}
	}
	return true
}
