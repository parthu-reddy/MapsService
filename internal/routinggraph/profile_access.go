package routinggraph

import (
	"context"
	"encoding/xml"
	"errors"
	"strconv"
	"strings"
)

var ErrRouteAccess = errors.New("ROUTE_ACCESS_REJECTED")

func (l Lease) guardedProfileRoute(ctx context.Context, points []Point, opt ProfileOptions) (ProfileRoute, []ProfileEdge, error) {
	return l.guardedProfileRouteReady(ctx, points, opt, false)
}
func (l Lease) guardedProfileRouteReady(ctx context.Context, points []Point, opt ProfileOptions, ready bool) (ProfileRoute, []ProfileEdge, error) {
	route, e := l.routeProfileCandidate(ctx, points, opt, !ready)
	if e != nil {
		return ProfileRoute{}, nil, e
	}
	// This is a conservative source-access postcondition, not permission to use
	// private roads. Native penalties are preferences and cannot establish access.
	raw, e := Read(l.pool.root, "source.osm", 1<<20)
	if e != nil {
		return ProfileRoute{}, nil, ErrUnavailable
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
		return ProfileRoute{}, nil, ErrResponse
	}
	policy := map[string]string{}
	for _, way := range source.Ways {
		tags := map[string]string{}
		for _, tag := range way.Tags {
			tags[tag.K] = tag.V
		}
		value := tags["access"]
		keys := []string{"vehicle", "motor_vehicle", "motorcar"}
		if opt.Profile == "truck" {
			keys = []string{"vehicle", "motor_vehicle", "hgv"}
		}
		if opt.Profile == "bicycle" {
			keys = []string{"vehicle", "bicycle"}
		}
		if opt.Profile == "pedestrian" {
			keys = []string{"foot"}
		}
		for _, k := range keys {
			if v, ok := tags[k]; ok {
				value = v
			}
		}
		// Time-conditional access cannot masquerade as unconditional static routing.
		for k := range tags {
			if strings.HasSuffix(k, ":conditional") {
				value = "unsupported_conditional"
			}
		}
		policy[strconv.FormatInt(way.ID, 10)] = value
	}
	all := []ProfileEdge{}
	for _, leg := range route.Legs {
		edges, e := l.inspectProfilePath(ctx, leg, opt, !ready, !ready)
		if e != nil {
			return ProfileRoute{}, nil, e
		}
		for j, edge := range edges {
			value, ok := policy[edge.Way]
			if !ok {
				return ProfileRoute{}, nil, ErrResponse
			}
			switch value {
			case "no", "private", "unsupported_conditional":
				return ProfileRoute{}, edges, ErrRouteAccess
			case "destination":
				// Destination-only access is accepted only on the first/last traversed
				// way of a leg ending/starting there. No ordinary through traversal.
				if j != 0 && j != len(edges)-1 {
					return ProfileRoute{}, edges, ErrRouteAccess
				}
			}
		}
		all = append(all, edges...)
	}
	return route, all, nil
}
func (g *ProfileGate) Route(ctx context.Context, l Lease, points []Point, opt ProfileOptions) (ProfileRoute, error) {
	if !g.Allows(opt.Profile) {
		return ProfileRoute{}, ErrProfileLegality
	}
	if g.graph != l.GraphRelease {
		return ProfileRoute{}, ErrStale
	}
	route, _, e := l.guardedProfileRoute(ctx, points, opt)
	return route, e
}
