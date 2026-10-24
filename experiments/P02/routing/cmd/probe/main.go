// Engineering integration client, never an application API or source admission.
package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	routing "mapsservice.local/p02-routing"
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

func main() {
	output := os.Getenv("MAPS_PROBE_OUTPUT")
	if output == "" {
		fmt.Fprintln(os.Stderr, "Missing owned output directory")
		os.Exit(2)
	}
	checks := []assertion{}
	routes := map[string]routing.Route{}
	walks := map[string]routing.Walk{}
	observations := []map[string]any{}
	failed := false
	check := func(name string, pass bool, detail any) {
		checks = append(checks, assertion{name, pass, detail})
		if !pass {
			failed = true
		}
	}
	record := func(o routing.Observation) {
		i := len(observations)
		name := fmt.Sprintf("%03d-%s", i, o.Endpoint)
		request := name + ".request.json"
		response := name + ".response"
		if o.Endpoint == "trace_attributes" {
			response += ".protobuf"
		} else {
			response += ".json"
		}
		e1 := os.WriteFile(filepath.Join(output, request), o.Request, 0600)
		e2 := os.WriteFile(filepath.Join(output, response), o.Response, 0600)
		if e1 != nil || e2 != nil {
			failed = true
		}
		a := sha256.Sum256(o.Request)
		b := sha256.Sum256(o.Response)
		observations = append(observations, map[string]any{"endpoint": o.Endpoint, "request": request, "request_sha256": hex.EncodeToString(a[:]), "response": response, "response_sha256": hex.EncodeToString(b[:]), "http_status": o.HTTPStatus})
	}
	client, e := routing.New(os.Getenv("MAPS_ENGINE_URL"), os.Getenv("MAPS_GRAPH_RELEASE"), true, record)
	if e != nil {
		fmt.Fprintln(os.Stderr, "Invalid isolated engine configuration")
		os.Exit(2)
	}
	defer client.Close()
	ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
	defer cancel()
	a := routing.Point{Lon: 77.592, Lat: 12.970}
	b := routing.Point{Lon: 77.608, Lat: 12.970}
	var oracle struct {
		Distance  float64 `json:"distance_m"`
		Tolerance float64 `json:"engine_distance_tolerance_m"`
	}
	raw, e := os.ReadFile(os.Getenv("MAPS_ORACLE_FILE"))
	if e != nil || json.Unmarshal(raw, &oracle) != nil {
		fmt.Fprintln(os.Stderr, "Missing independent fixture oracle")
		os.Exit(2)
	}
	for _, p := range []routing.Profile{routing.Car, routing.Bicycle, routing.Pedestrian} {
		v, e := client.Calculate(ctx, p, []routing.Point{a, b})
		check("route_"+string(p), e == nil && math.Abs(v.Metres-oracle.Distance) <= oracle.Tolerance && v.Seconds > 0, v)
		if e == nil {
			routes[string(p)] = v
		}
	}
	matrix, e := client.Matrix(ctx, routing.Car, []routing.Point{a, b}, []routing.Point{a, b})
	check("matrix_endpoint_and_metres", e == nil && len(matrix) == 2 && len(matrix[0]) == 2 && matrix[0][0].Reachable && *matrix[0][0].Metres == 0 && matrix[0][1].Reachable && math.Abs(*matrix[0][1].Metres-oracle.Distance) <= oracle.Tolerance, matrix)
	forward, e := client.Trace(ctx, routing.Car, []routing.Point{a, {Lon: 77.600, Lat: 12.970}, b}, true)
	check("partial_forward_walk", e == nil && len(forward.Edges) >= 2 && forward.Edges[0].Forward && forward.Edges[0].From > 0 && forward.Edges[len(forward.Edges)-1].To < 1, forward)
	if e == nil {
		walks["forward"] = forward
	}
	reverse, e := client.Trace(ctx, routing.Car, []routing.Point{b, {Lon: 77.600, Lat: 12.970}, a}, true)
	check("reverse_directed_identity", e == nil && len(reverse.Edges) >= 2 && !reverse.Edges[0].Forward && reverse.Edges[0].ID != forward.Edges[len(forward.Edges)-1].ID, reverse)
	if e == nil {
		walks["reverse"] = reverse
	}
	roundtrip, e := client.Calculate(ctx, routing.Car, []routing.Point{a, b, a, b})
	check("repeated_route_three_legs", e == nil && len(roundtrip.Shapes) == 3, roundtrip)
	combined := routing.Walk{Graph: client.Graph(), BindingStatus: "requires_review", Precision: "native protobuf float32"}
	if e == nil {
		for i, s := range roundtrip.Shapes {
			points, decodeErr := routing.DecodePolyline6(s)
			if decodeErr != nil {
				check(fmt.Sprintf("leg_%d_decode", i), false, decodeErr.Error())
				continue
			}
			leg, traceErr := client.Trace(ctx, routing.Car, points, true)
			check(fmt.Sprintf("leg_%d_exact_edge_walk", i), traceErr == nil, leg)
			if traceErr == nil {
				for _, edge := range leg.Edges {
					edge.Sequence = len(combined.Edges)
					combined.Edges = append(combined.Edges, edge)
				}
			}
		}
	}
	seen := map[string]bool{}
	repeat := false
	for _, edge := range combined.Edges {
		if seen[edge.ID] {
			repeat = true
		}
		seen[edge.ID] = true
	}
	check("ordered_repeated_edge_retained", repeat && len(combined.Edges) >= 6, combined)
	walks["repeat"] = combined
	ambiguous, e := routing.New(os.Getenv("MAPS_AMBIGUOUS_ENGINE_URL"), os.Getenv("MAPS_AMBIGUOUS_GRAPH_RELEASE"), true, record)
	if e != nil {
		check("ambiguous_engine_configuration", false, nil)
	} else {
		defer ambiguous.Close()
		v, err := ambiguous.Trace(ctx, routing.Car, []routing.Point{{Lon: 77.592, Lat: 12.97005}, {Lon: 77.600, Lat: 12.97005}, {Lon: 77.608, Lat: 12.97005}}, false)
		check("parallel_flyover_ambiguity_visible", err == nil && v.BindingStatus == "ambiguous", v)
		walks["ambiguous"] = v
	}
	for name, walk := range walks {
		for i, edge := range walk.Edges {
			check("identity_"+name+fmt.Sprint(i), edge.Sequence == i && strings.HasPrefix(edge.Graph, "sha256:") && edge.ID != "" && edge.From >= 0 && edge.To <= 1 && edge.From < edge.To, nil)
		}
	}
	result := map[string]any{"passed": !failed, "checks": checks, "routes": routes, "walks": walks, "observations": observations, "scope": "Actual Go adapter against pinned synthetic private graphs; engine full float32 precision retained, not survey-exact geometry or production source admission"}
	encoded, _ := json.MarshalIndent(result, "", "  ")
	_ = os.WriteFile(filepath.Join(output, "adapter-results.json"), append(encoded, '\n'), 0600)
	fmt.Println(string(encoded))
	if failed {
		os.Exit(1)
	}
}
