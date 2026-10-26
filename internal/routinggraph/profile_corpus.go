package routinggraph

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
)

var ErrProfileLegality = errors.New("PROFILE_LEGALITY_FAILED")

type ExpectedProfileEdge struct {
	Way     string
	Forward bool
}

func (e *ExpectedProfileEdge) UnmarshalJSON(raw []byte) error {
	var fields []json.RawMessage
	if json.Unmarshal(raw, &fields) != nil || len(fields) != 2 || json.Unmarshal(fields[0], &e.Way) != nil || json.Unmarshal(fields[1], &e.Forward) != nil {
		return ErrInput
	}
	return nil
}

type ProfileCase struct {
	AccessRejection bool                  `json:"expected_access_rejection,omitempty"`
	ID              string                `json:"id"`
	Category        string                `json:"category"`
	Profile         string                `json:"profile"`
	Locations       []Point               `json:"locations"`
	Expected        []ExpectedProfileEdge `json:"expected_walk"`
	NoRoute         bool                  `json:"expected_no_route"`
	ExcludeFerries  bool                  `json:"exclude_ferries"`
	Vehicle         *Vehicle              `json:"vehicle,omitempty"`
}
type ProfileObservation struct {
	AccessRejected bool          `json:"access_rejected"`
	Case           string        `json:"case"`
	Profile        string        `json:"profile"`
	Category       string        `json:"category"`
	Passed         bool          `json:"passed"`
	Reason         string        `json:"reason,omitempty"`
	NoRoute        bool          `json:"no_route"`
	Route          *ProfileRoute `json:"route,omitempty"`
	Edges          []ProfileEdge `json:"edges,omitempty"`
}
type ProfileGate struct {
	graph, corpus, release string
	observations           []ProfileObservation
}

func (g *ProfileGate) Graph() string {
	if g == nil {
		return ""
	}
	return g.graph
}
func (g *ProfileGate) Release() string {
	if g == nil {
		return ""
	}
	return g.release
}
func (g *ProfileGate) Observations() []ProfileObservation {
	if g == nil {
		return nil
	}
	raw, _ := json.Marshal(g.observations)
	var out []ProfileObservation
	_ = json.Unmarshal(raw, &out)
	return out
}
func (g *ProfileGate) Allows(profile string) bool {
	if g == nil {
		return false
	}
	switch profile {
	case "car", "truck", "bicycle", "pedestrian":
		return true
	}
	return false
}

// ValidateProfileCorpus is operator-owned inactive engineering acceptance. No
// HTTP request can install a corpus/certificate. Every mode must execute its
// required strata against the pinned graph, including all truck controls.
func (l Lease) ValidateProfileCorpus(ctx context.Context, raw []byte) (*ProfileGate, []ProfileObservation, error) {
	var corpus struct {
		Version   string        `json:"version"`
		Synthetic bool          `json:"synthetic"`
		Cases     []ProfileCase `json:"cases"`
	}
	if decode(raw, &corpus) != nil || corpus.Version != "profile-corpus-v1" || !corpus.Synthetic || len(corpus.Cases) < 40 || len(corpus.Cases) > 160 {
		return nil, nil, ErrInput
	}
	seen := map[string]bool{}
	categories := map[string]map[string]int{}
	for _, c := range corpus.Cases {
		if c.ID == "" || seen[c.ID] || len(c.ID) > 100 || len(c.Locations) != 2 || (c.NoRoute || c.AccessRejection) != (len(c.Expected) == 0) || (c.NoRoute && c.AccessRejection) {
			return nil, nil, ErrInput
		}
		seen[c.ID] = true
		if _, _, _, _, e := (ProfileOptions{Profile: c.Profile, Vehicle: c.Vehicle, ExcludeFerries: c.ExcludeFerries}).native(); e != nil {
			return nil, nil, ErrInput
		}
		if categories[c.Profile] == nil {
			categories[c.Profile] = map[string]int{}
		}
		categories[c.Profile][c.Category]++
	}
	for _, profile := range []string{"car", "truck", "bicycle", "pedestrian"} {
		for _, stratum := range []string{"oneway", "turns", "flyover", "carriageway", "access", "mode_access", "ferry"} {
			if categories[profile][stratum] < 1 {
				return nil, nil, ErrInput
			}
		}
	}
	if categories["truck"]["truck_dimensions"] != 12 || categories["bicycle"]["dismount"] < 1 {
		return nil, nil, ErrInput
	}
	observations := make([]ProfileObservation, 0, len(corpus.Cases))
	failed := false
	for _, c := range corpus.Cases {
		if ctx.Err() != nil {
			return nil, observations, ErrUnavailable
		}
		opt := ProfileOptions{Profile: c.Profile, Vehicle: c.Vehicle, ExcludeFerries: c.ExcludeFerries}
		v, edges, e := l.guardedProfileRoute(ctx, c.Locations, opt)
		row := ProfileObservation{Case: c.ID, Profile: c.Profile, Category: c.Category}
		if c.AccessRejection {
			row.AccessRejected = errors.Is(e, ErrRouteAccess)
			row.Passed = row.AccessRejected
			row.Edges = edges
			if !row.Passed {
				row.Reason = "expected_conservative_access_rejection"
			}
		} else if c.NoRoute {
			row.NoRoute = errors.Is(e, ErrNoRoute)
			row.Passed = row.NoRoute
			if !row.Passed {
				row.Reason = "expected_native_disconnected_no_route"
			}
		} else if e != nil {
			row.Reason = fmt.Sprint(e)
		} else {
			row.Route = &v
			if len(v.Legs) != 1 {
				row.Reason = "leg_count"
			} else {
				traceErr := error(nil)
				row.Edges = edges
				if traceErr != nil {
					row.Reason = fmt.Sprint(traceErr)
				} else {
					collapsed := make([]ExpectedProfileEdge, 0, len(edges))
					for _, edge := range edges {
						x := ExpectedProfileEdge{edge.Way, edge.Forward}
						if len(collapsed) == 0 || collapsed[len(collapsed)-1] != x {
							collapsed = append(collapsed, x)
						}
					}
					row.Passed = len(collapsed) == len(c.Expected)
					if row.Passed {
						for i, x := range collapsed {
							if x != c.Expected[i] {
								row.Passed = false
								break
							}
						}
					}
					if !row.Passed {
						row.Reason = "directed_way_sequence_mismatch"
					}
					if c.ExcludeFerries && v.UsesFerry {
						row.Passed = false
						row.Reason = "excluded_ferry_returned"
					}
					if c.Category == "ferry" && !c.ExcludeFerries && !v.UsesFerry {
						row.Passed = false
						row.Reason = "ferry_traversal_missing_native_flag"
					}
					if c.Category == "dismount" && c.Profile == "bicycle" {
						walked := false
						for _, modes := range v.ManeuverModes {
							for _, m := range modes {
								if m.Mode == "pedestrian" && m.Type == "foot" {
									walked = true
								}
							}
						}
						if !walked {
							row.Passed = false
							row.Reason = "dismount_mode_not_retained"
						}
					}
				}
			}
		}
		if !row.Passed {
			failed = true
		}
		observations = append(observations, row)
	}
	if failed {
		return nil, observations, ErrProfileLegality
	}
	sum := sha256.Sum256(raw)
	corpusID := "sha256:" + hex.EncodeToString(sum[:])
	identity, _ := json.Marshal([]any{"profile-gate-v1", l.GraphRelease, corpusID, profileGatePaths(observations)})
	sum = sha256.Sum256(identity)
	// The gate identifies the exact immutable graph/corpus and observed paths;
	// timestamps are evidence, not route/certificate identity inputs.
	return &ProfileGate{graph: l.GraphRelease, corpus: corpusID, release: "sha256:" + hex.EncodeToString(sum[:]), observations: observations}, observations, nil
}

func profileGatePaths(rows []ProfileObservation) []any {
	out := make([]any, 0, len(rows))
	for _, row := range rows {
		id := ""
		if row.Route != nil {
			id = row.Route.ID
		}
		out = append(out, []any{row.Case, id, row.Edges, row.NoRoute, row.AccessRejected})
	}
	return out
}
