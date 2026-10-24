package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/proto"
	routing "mapsservice.local/p02-routing"
	"mapsservice.local/p02-routing/enginepb"
	"math"
	"os"
	"path/filepath"
	"strings"
	"time"
)

type assertion struct {
	Name   string `json:"name"`
	Passed bool   `json:"passed"`
	Detail any    `json:"detail,omitempty"`
}

// Independent oracle for this four-node fixture: every positive-length segment
// on latitude 12.970 between nodes 1 and 3 belongs to maxheight=2.5 way 101.
func usesRestrictedLowRoad(route routing.Route) bool {
	for _, shape := range route.Shapes {
		points, e := routing.DecodePolyline6(shape)
		if e != nil {
			return true
		}
		for i := 1; i < len(points); i++ {
			a, b := points[i-1], points[i]
			if math.Abs(a.Lat-12.970) < .000001 && math.Abs(b.Lat-12.970) < .000001 && math.Abs(a.Lon-b.Lon) > .000001 && math.Max(math.Min(a.Lon, b.Lon), 77.590) < math.Min(math.Max(a.Lon, b.Lon), 77.610) {
				return true
			}
		}
	}
	return false
}

func main() {
	dir := os.Getenv("MAPS_PROBE_OUTPUT")
	if dir == "" {
		os.Exit(2)
	}
	checks := []assertion{}
	failed := false
	check := func(name string, ok bool, detail any) {
		checks = append(checks, assertion{name, ok, detail})
		if !ok {
			failed = true
		}
	}
	observations := []map[string]any{}
	record := func(o routing.Observation) {
		name := fmt.Sprintf("%03d-%s", len(observations), o.Endpoint)
		request, response := name+".request.json", name+".response.json"
		if o.Endpoint == "route_pbf" {
			request = name + ".request.protobuf"
			response = name + ".response.protobuf"
			native := new(enginepb.Api)
			if proto.Unmarshal(o.Request, native) == nil {
				b, _ := protojson.MarshalOptions{Multiline: true, EmitUnpopulated: false}.Marshal(native)
				_ = os.WriteFile(filepath.Join(dir, name+".decoded-request.json"), b, 0600)
			}
		}
		_ = os.WriteFile(filepath.Join(dir, request), o.Request, 0600)
		_ = os.WriteFile(filepath.Join(dir, response), o.Response, 0600)
		observations = append(observations, map[string]any{"endpoint": o.Endpoint, "request": request, "response": response, "http_status": o.HTTPStatus})
	}
	graph := os.Getenv("MAPS_GRAPH_RELEASE")
	client, e := routing.New(os.Getenv("MAPS_ENGINE_URL"), graph, true, record)
	if e != nil {
		os.Exit(2)
	}
	defer client.Close()
	ctx, cancel := context.WithTimeout(context.Background(), 75*time.Second)
	defer cancel()
	now := time.Date(2026, 10, 19, 12, 0, 0, 0, time.UTC)
	allow := routing.ControlAuthoriser(func(context.Context, string, string) bool { return true })
	registry := routing.NewControlRegistry(routing.ControlCapabilities{Vehicle: true, Polygon: true, RoadPreference: true})
	routes := map[string]routing.Route{}
	var reference struct {
		Walks map[string]routing.Walk `json:"walks"`
	}
	b, e := os.ReadFile(os.Getenv("MAPS_REFERENCE_RESULTS"))
	if e != nil || json.Unmarshal(b, &reference) != nil {
		os.Exit(2)
	}
	walk := reference.Walks["forward"]
	expected := []routing.DirectedIdentity{}
	for _, edge := range walk.Edges {
		expected = append(expected, routing.DirectedIdentity{ID: edge.ID, Forward: edge.Forward})
	}
	selected, e := routing.VerifySelection(walk, graph, expected)
	if e != nil {
		os.Exit(2)
	}
	referencePoints := []routing.Point{{Lon: 77.592, Lat: 12.970}, {Lon: 77.600, Lat: 12.970}, {Lon: 77.608, Lat: 12.970}}
	for _, profile := range []routing.Profile{routing.Car, routing.Truck} {
		snapshot, err := client.InspectRestrictions(ctx, selected, profile, referencePoints)
		check("native_preference_restrictions_"+string(profile), err == nil, snapshot.Findings())
		if err == nil {
			check("attach_native_restrictions_"+string(profile), registry.AttachRestrictions(snapshot) == nil, nil)
		}
	}
	control := func(id string, kind routing.ControlKind, profile routing.Profile) routing.ControlRevision {
		return routing.ControlRevision{ID: id, Revision: "v1", Kind: kind, Graph: graph, Profile: profile, Approved: true, From: now.Add(-time.Hour), Until: now.Add(time.Hour)}
	}
	origin := routing.Point{Lon: 77.590, Lat: 12.970}
	dest := routing.Point{Lon: 77.610, Lat: 12.970}
	points := []routing.Point{origin, dest}
	high := func(route routing.Route) bool {
		for _, s := range route.Shapes {
			v, e := routing.DecodePolyline6(s)
			if e != nil {
				continue
			}
			for _, p := range v {
				if p.Lat > 12.975 {
					return true
				}
			}
		}
		return false
	}
	baseline, err := client.Calculate(ctx, routing.Car, points)
	check("baseline_low_corridor", err == nil && !high(baseline), baseline)
	routes["baseline"] = baseline
	run := func(name string, profile routing.Profile, ids []string, points []routing.Point) (routing.Route, error) {
		compiled, err := registry.Compile(ctx, graph, profile, ids, now, allow)
		check(name+"_compiled_before_pathfinding", err == nil, map[string]any{"fingerprint": compiled.Fingerprint()})
		if err != nil {
			return routing.Route{}, err
		}
		route, err := registry.Execute(ctx, client, compiled, points, now, allow)
		check(name+"_native_response", err == nil, route)
		if err == nil {
			routes[name] = route
		}
		return route, err
	}
	lowHeight := control("vehicle-low", routing.VehicleConstraint, routing.Truck)
	lowHeight.HeightMetres = 2
	check("install_low_vehicle", registry.Install(lowHeight) == nil, nil)
	lowRoute, err := run("truck_height_2", routing.Truck, []string{lowHeight.ID}, points)
	check("low_vehicle_uses_low_corridor", err == nil && !high(lowRoute), lowRoute)
	highHeight := control("vehicle-high", routing.VehicleConstraint, routing.Truck)
	highHeight.HeightMetres = 3
	check("install_high_vehicle", registry.Install(highHeight) == nil, nil)
	highRoute, err := run("truck_height_3", routing.Truck, []string{highHeight.ID}, points)
	check("height_restriction_changes_path_before_selection", err == nil && high(highRoute) && !usesRestrictedLowRoad(highRoute) && highRoute.Metres > baseline.Metres, highRoute)
	polygon := control("exclusion", routing.PolygonExclusion, routing.Car)
	polygon.Polygon = []routing.Point{{Lon: 77.5945, Lat: 12.9695}, {Lon: 77.5955, Lat: 12.9695}, {Lon: 77.5955, Lat: 12.9705}, {Lon: 77.5945, Lat: 12.9705}, {Lon: 77.5945, Lat: 12.9695}}
	check("install_polygon", registry.Install(polygon) == nil, nil)
	excluded, err := run("polygon_exclusion", routing.Car, []string{polygon.ID}, points)
	check("polygon_changes_path_before_selection", err == nil && high(excluded), excluded)
	preference := control("penalty", routing.RoadPreference, routing.Car)
	preference.Selected = selected
	preference.Factor = 100
	check("install_directed_preference", registry.Install(preference) == nil, nil)
	penalised, err := run("directed_penalty", routing.Car, []string{preference.ID}, points)
	check("essential_cost_rule_changes_known_optimum", err == nil && high(penalised) && penalised.Metres > baseline.Metres, penalised)
	reversed, err := run("reverse_not_penalised", routing.Car, []string{preference.ID}, []routing.Point{dest, origin})
	check("directed_cost_does_not_leak_to_opposite_edges", err == nil && !high(reversed), reversed)
	partialWalk := walk
	partialWalk.Edges = append([]routing.Edge(nil), walk.Edges[:1]...)
	partialWalk.Edges[0].From = .25
	partialWalk.Edges[0].To = .75
	partialSelection, err := routing.VerifySelection(partialWalk, graph, expected[:1])
	check("review_partial_interval", err == nil, nil)
	partial := control("partial-penalty", routing.RoadPreference, routing.Car)
	partial.Selected = partialSelection
	partial.Factor = 100
	check("install_partial_preference", registry.Install(partial) == nil, nil)
	outsidePoints := []routing.Point{{Lon: 77.5901, Lat: 12.970}, {Lon: 77.5915, Lat: 12.970}}
	outsideBaseline, err := client.Calculate(ctx, routing.Car, outsidePoints)
	check("outside_interval_baseline", err == nil, outsideBaseline)
	outside, err := run("outside_partial_interval", routing.Car, []string{partial.ID}, outsidePoints)
	check("partial_cost_does_not_expand_to_entire_edge", err == nil && strings.Join(outside.Shapes, "|") == strings.Join(outsideBaseline.Shapes, "|") && math.Abs(outside.Metres-outsideBaseline.Metres) < 2, outside)
	truckPreference := control("truck-preference", routing.RoadPreference, routing.Truck)
	truckPreference.Selected = selected
	truckPreference.Factor = .1
	check("install_truck_preference", registry.Install(truckPreference) == nil, nil)
	beforeConflict := len(observations)
	_, err = registry.Compile(ctx, graph, routing.Truck, []string{highHeight.ID, truckPreference.ID}, now, allow)
	check("conflicting_height_preference_rejected_before_pathfinding", errors.Is(err, routing.ErrControlLegality) && len(observations) == beforeConflict, nil)
	unsafeEarlier := routing.Route{Shapes: []string{"_`svW_~u~rC?_pR_pR?~oR_pR"}}
	check("earlier_mixed_illegal_path_fails_stronger_oracle", high(unsafeEarlier) && usesRestrictedLowRoad(unsafeEarlier), nil)
	highPoints := []routing.Point{origin, {Lon: 77.600, Lat: 12.980}, dest}
	highWalk, err := client.Trace(ctx, routing.Car, highPoints, true)
	highExpected := []routing.DirectedIdentity{}
	correctWay := len(highWalk.Edges) > 0
	for _, edge := range highWalk.Edges {
		highExpected = append(highExpected, routing.DirectedIdentity{ID: edge.ID, Forward: edge.Forward})
		correctWay = correctWay && edge.WayID == "102"
	}
	check("legal_preference_source_is_high_corridor", err == nil && correctWay, highWalk)
	highSelection, selectionErr := routing.VerifySelection(highWalk, graph, highExpected)
	check("legal_preference_explicit_selection", selectionErr == nil, nil)
	if selectionErr == nil {
		snapshot, inspectErr := client.InspectRestrictions(ctx, highSelection, routing.Truck, highPoints)
		check("legal_preference_native_restrictions", inspectErr == nil, snapshot.Findings())
		if inspectErr == nil {
			check("attach_legal_preference_restrictions", registry.AttachRestrictions(snapshot) == nil, nil)
		}
		legalPreference := control("legal-truck-preference", routing.RoadPreference, routing.Truck)
		legalPreference.Selected = highSelection
		legalPreference.Factor = .1
		check("install_legal_truck_preference", registry.Install(legalPreference) == nil, nil)
		combined, runErr := run("legal_vehicle_and_preference", routing.Truck, []string{highHeight.ID, legalPreference.ID}, points)
		check("valid_combination_never_uses_restricted_low_road", runErr == nil && high(combined) && !usesRestrictedLowRoad(combined), combined)
	}
	compiled, err := registry.Compile(ctx, graph, routing.Car, []string{preference.ID}, now, allow)
	check("withdrawal_baseline_compiled", err == nil, nil)
	before := len(observations)
	registry.Withdraw(preference.ID)
	_, err = registry.Execute(ctx, client, compiled, points, now, allow)
	check("withdrawn_payload_rejected_without_engine_call", errors.Is(err, routing.ErrControlDenied) && len(observations) == before, nil)
	restored, err := client.Calculate(ctx, routing.Car, points)
	check("uncontrolled_route_restored_without_stale_cache", err == nil && !high(restored), restored)
	fresh, err := registry.Compile(ctx, graph, routing.Car, []string{partial.ID}, now, allow)
	check("graph_guard_compiled", err == nil, nil)
	other, _ := routing.New(os.Getenv("MAPS_ENGINE_URL"), "sha256:"+strings.Repeat("f", 64), true, record)
	defer other.Close()
	before = len(observations)
	_, err = registry.Execute(ctx, other, fresh, points, now, allow)
	check("mismatched_graph_payload_never_executed", errors.Is(err, routing.ErrGraph) && len(observations) == before, nil)
	before = len(observations)
	_, err = registry.Execute(ctx, client, fresh, points, now, func(context.Context, string, string) bool { return false })
	check("current_authority_rechecked", errors.Is(err, routing.ErrControlDenied) && len(observations) == before, nil)
	_, err = registry.Execute(ctx, client, fresh, points, partial.Until, allow)
	check("expired_payload_rejected", errors.Is(err, routing.ErrControlDenied) && len(observations) == before, nil)
	unsupported := routing.NewControlRegistry(routing.ControlCapabilities{Vehicle: true, Polygon: true, RoadPreference: false})
	preference.ID = "unsupported-required"
	preference.Approved = true
	check("unsupported_fixture_installed", unsupported.Install(preference) == nil, nil)
	_, err = unsupported.Compile(ctx, graph, routing.Car, []string{preference.ID}, now, allow)
	check("missing_essential_capability_blocks_decision", errors.Is(err, routing.ErrUnsupportedControl), nil)
	report := map[string]any{"passed": !failed, "checks": checks, "routes": routes, "observations": observations, "graph_release": graph, "scope": "Typed Go controls and actual native protobuf pre-pathfinding effects on tiny graphs. Fixture authority is not application RBAC; no source/production or survey-precision claim."}
	encoded, _ := json.MarshalIndent(report, "", "  ")
	_ = os.WriteFile(filepath.Join(dir, "control-results.json"), append(encoded, '\n'), 0600)
	fmt.Println(string(encoded))
	if failed {
		os.Exit(1)
	}
}
