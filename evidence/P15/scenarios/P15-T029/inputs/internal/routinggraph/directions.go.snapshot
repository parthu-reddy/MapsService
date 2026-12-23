package routinggraph

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"encoding/xml"
	"errors"
	"math"
	"strconv"
	"strings"
	"time"
)

// Directions retain each native alternative as a complete path/metrics/narrative
// unit. No alternate is synthesized by changing costing or optimizing stops.
var ErrLocationsTooClose = errors.New("LOCATIONS_TOO_CLOSE")
var ErrDirectionPath = errors.New("PATH_VERIFICATION_UNAVAILABLE")

type Direction struct {
	ProfileRoute
	EdgeWalks [][]ProfileEdge `json:"edge_walks"`
}

func (g *ProfileGate) Directions(parent context.Context, l Lease, points []Point, opt ProfileOptions) ([]Direction, error) {
	if g == nil || !g.Allows(opt.Profile) {
		return nil, ErrProfileLegality
	}
	if g.graph != l.GraphRelease {
		return nil, ErrStale
	}
	return l.directions(parent, points, opt)
}
func (l Lease) directions(parent context.Context, points []Point, opt ProfileOptions) ([]Direction, error) {
	return l.directionsConfigured(parent, points, opt, true)
}
func (l Lease) directionsConfigured(parent context.Context, points []Point, opt ProfileOptions, alternatives bool) ([]Direction, error) {
	costing, mode, kind, controls, e := opt.native()
	if e != nil || len(points) < 2 || len(points) > RouteLocationLimit {
		return nil, ErrInput
	}
	for i, p := range points {
		if !finite(p.Lon) || !finite(p.Lat) || math.Abs(p.Lon) > 180 || math.Abs(p.Lat) > 90 || i > 0 && p == points[i-1] {
			return nil, ErrInput
		}
	}
	for i := 1; i < len(points); i++ {
		if nearMetres([2]float64{points[i].Lon, points[i].Lat}, points[i-1], 5) {
			return nil, ErrLocationsTooClose
		}
	}
	ctx, cancel := context.WithTimeout(parent, l.operationTimeout(4*time.Second))
	defer cancel()
	if _, e = l.Check(ctx); e != nil {
		return nil, e
	}
	locations := make([]map[string]any, len(points))
	for i, p := range points {
		locations[i] = map[string]any{"lon": p.Lon, "lat": p.Lat, "type": "break", "radius": 50, "search_cutoff": 50, "minimum_reachability": 0}
	}
	alternates := 0
	if len(points) == 2 && alternatives {
		alternates = 2
	}
	body, _ := json.Marshal(map[string]any{"locations": locations, "costing": costing, "units": "kilometers", "language": "en-US", "shape_format": "polyline6", "costing_options": map[string]any{costing: controls}, "alternates": alternates})
	media := "application/json"
	if opt.policy != nil {
		body, e = controlledRequest(l.GraphRelease, points, opt, alternates)
		if e != nil {
			return nil, e
		}
		media = "application/x-protobuf"
	}
	if len(opt.sourceAvoid) > 0 {
		body, e = sourceAvoidRequest(points, opt)
		if e != nil {
			return nil, e
		}
		media = "application/x-protobuf"
	}
	var raw []byte
	select {
	case l.pool.gate <- struct{}{}:
		raw, e = l.profileCallMedia(ctx, "/route", body, media)
		<-l.pool.gate
	default:
		return nil, ErrBusy
	}
	if e != nil {
		// Once trusted source policy rejected a native path, a failed search
		// without those edges is an access refusal. Preserve that cause for
		// callers instead of reporting ordinary disconnected coverage.
		if len(opt.sourceAvoid) > 0 && errors.Is(e, ErrNoRoute) {
			return nil, ErrRouteAccess
		}
		return nil, e
	}
	var doc struct {
		Trip       json.RawMessage   `json:"trip"`
		Alternates []json.RawMessage `json:"alternates"`
	}
	if json.Unmarshal(raw, &doc) != nil || len(doc.Trip) == 0 || len(doc.Alternates) > alternates {
		return nil, ErrResponse
	}
	candidates := append([]json.RawMessage{raw}, doc.Alternates...)
	release, _ := opt.Release(l.GraphRelease)
	out := make([]Direction, 0, len(candidates))
	seen := map[string]bool{}
	for _, candidate := range candidates {
		route, ferry, modes, err := parseProfileCandidateLimit(candidate, points, mode, kind, l.vertexLimit())
		if err != nil {
			return nil, err
		}
		if opt.ExcludeFerries && ferry {
			return nil, ErrRouteAccess
		}
		walks, err := l.directionAccess(ctx, route, opt)
		if err != nil {
			var denied *sourceAccessError
			if l.pool.countryBudget && opt.sourceAttempts < 3 && errors.As(err, &denied) {
				added := false
				for _, id := range denied.edges {
					found := false
					for _, old := range opt.sourceAvoid {
						if id == old {
							found = true
						}
					}
					if !found {
						opt.sourceAvoid = append(opt.sourceAvoid, id)
						added = true
					}
				}
				if added && len(opt.sourceAvoid) <= 64 {
					opt.sourceAttempts++
					return l.directionsConfigured(ctx, points, opt, false)
				}
			}
			return nil, err
		}
		// Duplicated native paths are protocol errors, not extra choices.
		path, _ := json.Marshal(walks)
		if seen[string(path)] {
			return nil, ErrResponse
		}
		seen[string(path)] = true
		route.GraphRelease, route.ProfileRelease = l.GraphRelease, release
		route.Profile, route.ETAModel = opt.Profile, "static_model"
		route.Requested = append([]Point(nil), points...)
		d := Direction{ProfileRoute: ProfileRoute{Route: route, NativeMode: mode, NativeType: kind, UsesFerry: ferry, ManeuverModes: modes}, EdgeWalks: walks}
		identity, _ := json.Marshal(d)
		sum := sha256.Sum256(identity)
		d.ID = "sha256:" + hex.EncodeToString(sum[:])
		d.ComputedAt = time.Now().UTC().Format(time.RFC3339Nano)
		out = append(out, d)
	}
	return out, nil
}

// Keep the W04 source guard for every alternative, including destination-only
// endpoints and unsupported conditional access. Native penalties are preferences.
func (l Lease) directionAccess(ctx context.Context, route Route, opt ProfileOptions) ([][]ProfileEdge, error) {
	policy := map[string]string{}
	if l.pool.sourcePolicy != nil {
		// Disk-backed original-source policies are read for every returned edge.
	} else if l.pool.regionalAccess != nil {
		for id, tags := range l.pool.regionalAccess {
			policy[id] = sourceAccess(tags, opt.Profile)
		}
	} else {
		raw, e := Read(l.pool.root, "source.osm", 1<<20)
		if e != nil {
			return nil, ErrUnavailable
		}
		var source struct {
			Ways []struct {
				ID   int64 `xml:"id,attr"`
				Tags []struct {
					K string `xml:"k,attr"`
					V string `xml:"v,attr"`
				} `xml:"tag"`
			} `xml:"way"`
		}
		if xml.Unmarshal(raw, &source) != nil {
			return nil, ErrResponse
		}
		for _, w := range source.Ways {
			tags := map[string]string{}
			for _, t := range w.Tags {
				tags[t.K] = t.V
			}
			v := tags["access"]
			keys := []string{"vehicle", "motor_vehicle", "motorcar"}
			switch opt.Profile {
			case "truck":
				keys = []string{"vehicle", "motor_vehicle", "hgv"}
			case "bicycle":
				keys = []string{"vehicle", "bicycle"}
			case "pedestrian":
				keys = []string{"foot"}
			}
			for _, k := range keys {
				if x, ok := tags[k]; ok {
					v = x
				}
			}
			for k := range tags {
				if strings.HasSuffix(k, ":conditional") {
					v = "unsupported_conditional"
				}
			}
			policy[strconv.FormatInt(w.ID, 10)] = v
		}

	}
	out := make([][]ProfileEdge, len(route.Legs))
	var deniedAcrossLegs []uint64
	for i, leg := range route.Legs {
		edges, e := l.InspectProfilePath(ctx, leg, opt)
		if errors.Is(e, ErrResponse) {
			return nil, ErrDirectionPath
		}
		if e != nil {
			return nil, e
		}
		var denied []uint64
		for j, edge := range edges {
			v, ok := policy[edge.Way]
			if l.pool.sourcePolicy != nil {
				v, ok = l.pool.sourcePolicy(ctx, edge.Way, opt.Profile)
			}
			if !ok {
				return nil, ErrResponse
			}
			if v == "no" || v == "private" || v == "unsupported_conditional" || v == "destination" && j != 0 && j != len(edges)-1 {
				if l.pool.countryBudget {
					denied = append(denied, deniedEdgeID(edge))
					continue
				}
				return nil, ErrRouteAccess
			}
		}
		if len(denied) > 0 {
			// A multi-stop retry must avoid denied edges from every leg at
			// once. Returning on the first leg spends the bounded retry budget
			// rediscovering other legs' restrictions on successive attempts.
			deniedAcrossLegs = append(deniedAcrossLegs, denied...)
			continue
		}
		// InspectProfilePath indexes the compact walk. Publish indexes into
		// this original leg, keeping its duplicate vertices and instructions.
		original := make([]int, 0, len(leg.Geometry))
		for j, p := range leg.Geometry {
			if j == 0 || p != leg.Geometry[j-1] {
				original = append(original, j)
			}
		}
		for j := range edges {
			if edges[j].Begin >= len(original) || edges[j].End >= len(original) {
				return nil, ErrResponse
			}
			edges[j].Begin = original[edges[j].Begin]
			edges[j].End = original[edges[j].End]
		}
		out[i] = edges
	}
	if len(deniedAcrossLegs) > 0 {
		return nil, &sourceAccessError{edges: deniedAcrossLegs}
	}
	return out, nil
}
