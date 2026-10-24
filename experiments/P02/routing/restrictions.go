package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"strconv"
)

type edgeRestrictions struct {
	Allowed       bool
	MaximumHeight float64
	Unknown       bool
}
type RestrictionSnapshot struct {
	graph   string
	profile Profile
	edges   map[string]edgeRestrictions
}
type RestrictionFinding struct {
	EdgeID        string  `json:"edge_id"`
	Allowed       bool    `json:"mode_allowed"`
	MaximumHeight float64 `json:"maximum_height_m,omitempty"`
	Unknown       bool    `json:"unsupported_restrictions"`
}

func (s RestrictionSnapshot) Findings() []RestrictionFinding {
	out := []RestrictionFinding{}
	for id, f := range s.edges {
		out = append(out, RestrictionFinding{id, f.Allowed, f.MaximumHeight, f.Unknown})
	}
	return out
}
func restrictionKey(graph string, p Profile, id string) string {
	return graph + "/" + string(p) + "/" + id
}

// InspectRestrictions ties the selected directed IDs to actual native graph
// access/height facts. Unknown restriction kinds fail closed for preferences.
// This is not a substitute for future full native legality/coverage acceptance.
func (c *Client) InspectRestrictions(ctx context.Context, selection Selection, p Profile, points []Point) (RestrictionSnapshot, error) {
	if selection.walk.Graph != c.graph || len(selection.walk.Edges) == 0 || !p.valid() {
		return RestrictionSnapshot{}, ErrGraph
	}
	locations, e := c.locations(points, 2, 256)
	if e != nil {
		return RestrictionSnapshot{}, e
	}
	raw, e := c.call(ctx, "locate", map[string]any{"locations": locations, "costing": p, "verbose": true})
	if e != nil {
		return RestrictionSnapshot{}, e
	}
	var rows []struct {
		Edges []struct {
			ID struct {
				Value json.Number `json:"value"`
			} `json:"edge_id"`
			Info struct {
				WayID json.Number `json:"way_id"`
			} `json:"edge_info"`
			Edge struct {
				Access     map[string]bool `json:"access"`
				Restricted bool            `json:"access_restriction"`
			} `json:"edge"`
			Restrictions []struct {
				Type       string  `json:"type"`
				Value      float64 `json:"value"`
				Car        bool    `json:"car"`
				Truck      bool    `json:"truck"`
				Bicycle    bool    `json:"bicycle"`
				Pedestrian bool    `json:"pedestrian"`
			} `json:"access_restrictions"`
		} `json:"edges"`
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.UseNumber()
	if decoder.Decode(&rows) != nil || len(rows) != len(points) {
		return RestrictionSnapshot{}, ErrResponse
	}
	wanted := map[string]Edge{}
	for _, edge := range selection.walk.Edges {
		wanted[edge.ID] = edge
	}
	snapshot := RestrictionSnapshot{c.graph, p, map[string]edgeRestrictions{}}
	mode := map[Profile]string{Car: "car", Truck: "truck", Bicycle: "bicycle", Pedestrian: "pedestrian"}[p]
	for _, row := range rows {
		for _, candidate := range row.Edges {
			id := candidate.ID.Value.String()
			edge, ok := wanted[id]
			if !ok {
				continue
			}
			number, err := strconv.ParseUint(id, 10, 64)
			if err != nil || number == 0 || candidate.Info.WayID.String() != edge.WayID {
				return RestrictionSnapshot{}, ErrResponse
			}
			allowed, present := candidate.Edge.Access[mode]
			if !present {
				return RestrictionSnapshot{}, ErrResponse
			}
			finding := edgeRestrictions{Allowed: allowed}
			if candidate.Edge.Restricted && len(candidate.Restrictions) == 0 {
				finding.Unknown = true
			}
			for _, restriction := range candidate.Restrictions {
				applies := false
				switch p {
				case Car:
					applies = restriction.Car
				case Truck:
					applies = restriction.Truck
				case Bicycle:
					applies = restriction.Bicycle
				case Pedestrian:
					applies = restriction.Pedestrian
				}
				if !applies {
					continue
				}
				if restriction.Type != "max_height" {
					finding.Unknown = true
					continue
				}
				if !finitePositive(restriction.Value) {
					return RestrictionSnapshot{}, ErrResponse
				}
				if finding.MaximumHeight == 0 || restriction.Value < finding.MaximumHeight {
					finding.MaximumHeight = restriction.Value
				}
			}
			if old, seen := snapshot.edges[id]; seen && old != finding {
				return RestrictionSnapshot{}, ErrResponse
			}
			snapshot.edges[id] = finding
		}
	}
	if len(snapshot.edges) != len(wanted) {
		return RestrictionSnapshot{}, ErrUnsupportedControl
	}
	return snapshot, nil
}
func (r *ControlRegistry) AttachRestrictions(snapshot RestrictionSnapshot) error {
	if !validGraph(snapshot.graph) || !snapshot.profile.valid() || len(snapshot.edges) == 0 {
		return ErrControl
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.restrictions == nil {
		r.restrictions = map[string]edgeRestrictions{}
	}
	for id, value := range snapshot.edges {
		r.restrictions[restrictionKey(snapshot.graph, snapshot.profile, id)] = value
	}
	r.epoch++
	return nil
}
