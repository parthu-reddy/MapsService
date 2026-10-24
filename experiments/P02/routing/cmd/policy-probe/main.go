// Owned P10 fixture bridge from the application compiler's JSON payload to the
// pinned native protobuf schema. This is not a mounted product engine adapter.
package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"net/http"
	"os"
	"path/filepath"
	"strconv"
	"time"

	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/proto"
	routing "mapsservice.local/p02-routing"
	"mapsservice.local/p02-routing/enginepb"
)

func write(dir, name string, v any) {
	b, e := json.MarshalIndent(v, "", "  ")
	if e != nil || os.WriteFile(filepath.Join(dir, name), b, 0600) != nil {
		panic("proof write")
	}
}
func digest(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }
func main() {
	if e := run(); e != nil {
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
}
func run() error {
	dir := os.Getenv("MAPS_PROBE_OUTPUT")
	graph := os.Getenv("MAPS_GRAPH_RELEASE")
	base := os.Getenv("MAPS_ENGINE_URL")
	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	defer cancel()
	client, e := routing.New(base, graph, true, nil)
	if e != nil {
		return e
	}
	defer client.Close()
	points := []routing.Point{{Lon: 77.592, Lat: 12.970}, {Lon: 77.600, Lat: 12.970}, {Lon: 77.608, Lat: 12.970}}
	if len(os.Args) > 1 && os.Args[1] == "inspect" {
		walk, e := client.Trace(ctx, routing.Car, points, true)
		if e != nil || len(walk.Edges) != 2 {
			return fmt.Errorf("unexpected low fixture walk %v", e)
		}
		expected := []routing.DirectedIdentity{}
		ids := []string{}
		for _, edge := range walk.Edges {
			if edge.WayID != "101" {
				return fmt.Errorf("fixture way drift")
			}
			expected = append(expected, routing.DirectedIdentity{ID: edge.ID, Forward: edge.Forward})
			ids = append(ids, edge.ID)
		}
		selected, e := routing.VerifySelection(walk, graph, expected)
		if e != nil {
			return e
		}
		legal := map[string]any{}
		for _, p := range []routing.Profile{routing.Car, routing.Truck} {
			snapshot, e := client.InspectRestrictions(ctx, selected, p, points)
			if e != nil {
				return e
			}
			write(dir, "restrictions-"+string(p)+".json", snapshot.Findings())
			for _, f := range snapshot.Findings() {
				if f.Unknown {
					return fmt.Errorf("unknown hard restriction")
				}
				key := string(p)
				if p == routing.Car {
					key = "car"
				}
				legal[key+":"+f.EdgeID] = map[string]any{"Allowed": f.Allowed, "MaximumHeight": f.MaximumHeight}
			}
		}
		write(dir, "fixture.json", map[string]any{"graph": graph, "ids": ids, "legal": legal})
		write(dir, "walk.json", walk)
		fmt.Println(`{"passed":true}`)
		return nil
	}
	var rows []struct {
		Name    string          `json:"name"`
		Policy  json.RawMessage `json:"policy"`
		Points  [][2]float64    `json:"points"`
		High    bool            `json:"high"`
		NoRoute bool            `json:"no_route"`
	}
	b, e := os.ReadFile(filepath.Join(dir, "engine-cases.json"))
	if e != nil || json.Unmarshal(b, &rows) != nil {
		return fmt.Errorf("compiled policies missing")
	}
	results := []map[string]any{}
	for _, row := range rows {
		var policy struct {
			Graph       string `json:"graph_release"`
			Profile     string `json:"profile"`
			PayloadHash string `json:"payload_sha256"`
			Payload     struct {
				Height   float64        `json:"height_metres"`
				Polygons [][][2]float64 `json:"exclude_polygons"`
				Factors  []struct {
					Edge   string  `json:"edge_id"`
					From   int     `json:"from_ppm"`
					To     int     `json:"to_ppm"`
					Factor float64 `json:"factor"`
				} `json:"cost_factor_edges"`
			} `json:"payload"`
		}
		if json.Unmarshal(row.Policy, &policy) != nil || policy.Graph != graph {
			return fmt.Errorf("graph mismatch")
		}
		// Hash the canonical application payload exactly, including omission rules.
		var envelope map[string]json.RawMessage
		_ = json.Unmarshal(row.Policy, &envelope)
		if digest(envelope["payload"]) != policy.PayloadHash {
			return fmt.Errorf("payload hash mismatch")
		}
		kind := enginepb.Costing_auto_
		switch policy.Profile {
		case "truck":
			kind = enginepb.Costing_truck
		case "bicycle":
			kind = enginepb.Costing_bicycle
		case "pedestrian":
			kind = enginepb.Costing_pedestrian
		case "car":
		default:
			return fmt.Errorf("profile")
		}
		cost := new(enginepb.Costing_Options)
		options := &enginepb.Options{Action: enginepb.Options_route, Format: enginepb.Options_pbf, Units: enginepb.Options_kilometers, CostingType: kind, Costings: map[int32]*enginepb.Costing{int32(kind): {Type: kind, HasOptions: &enginepb.Costing_Options_{Options: cost}}}}
		if policy.Payload.Height > 0 {
			cost.HasHeight = &enginepb.Costing_Options_Height{Height: float32(policy.Payload.Height)}
		}
		latlng := func(p [2]float64) *enginepb.LatLng {
			return &enginepb.LatLng{HasLat: &enginepb.LatLng_Lat{Lat: p[1]}, HasLng: &enginepb.LatLng_Lng{Lng: p[0]}}
		}
		for _, ring := range policy.Payload.Polygons {
			r := new(enginepb.Ring)
			for _, p := range ring {
				r.Coords = append(r.Coords, latlng(p))
			}
			options.ExcludePolygons = append(options.ExcludePolygons, r)
		}
		for _, f := range policy.Payload.Factors {
			id, e := strconv.ParseUint(f.Edge, 10, 64)
			if e != nil {
				return e
			}
			options.Costings[int32(kind)].GetOptions().CostFactorEdges = append(cost.CostFactorEdges, &enginepb.CostFactorEdge{Id: id, Factor: f.Factor, Start: nativeFrom(f.From, f.To), End: nativeTo(f.From, f.To), IgnoreAccessRestrictions: false})
		}
		for _, p := range row.Points {
			options.Locations = append(options.Locations, &enginepb.Location{Ll: latlng(p), HasMinimumReachability: &enginepb.Location_MinimumReachability{MinimumReachability: 0}, HasRadius: &enginepb.Location_Radius{Radius: 10}})
		}
		raw, e := (proto.MarshalOptions{Deterministic: true}).Marshal(&enginepb.Api{Options: options})
		if e != nil {
			return e
		}
		_ = os.WriteFile(filepath.Join(dir, row.Name+".request.protobuf"), raw, 0600)
		decoded, _ := protojson.MarshalOptions{Multiline: true}.Marshal(&enginepb.Api{Options: options})
		_ = os.WriteFile(filepath.Join(dir, row.Name+".decoded-request.json"), decoded, 0600)
		req, e := http.NewRequestWithContext(ctx, "POST", base+"/route", bytes.NewReader(raw))
		if e != nil {
			return e
		}
		req.Header.Set("Content-Type", "application/x-protobuf")
		resp, e := (&http.Client{Timeout: 5 * time.Second}).Do(req)
		if e != nil {
			return e
		}
		body, e := io.ReadAll(io.LimitReader(resp.Body, 2*1024*1024+1))
		resp.Body.Close()
		if e != nil || len(body) > 2*1024*1024 {
			return fmt.Errorf("response bound")
		}
		_ = os.WriteFile(filepath.Join(dir, row.Name+".response.protobuf"), body, 0600)
		api := new(enginepb.Api)
		if proto.Unmarshal(body, api) != nil {
			return fmt.Errorf("invalid response")
		}
		decoded, _ = protojson.MarshalOptions{Multiline: true}.Marshal(api)
		_ = os.WriteFile(filepath.Join(dir, row.Name+".decoded-response.json"), decoded, 0600)
		high, low, has := false, false, false
		for _, route := range api.GetDirections().GetRoutes() {
			for _, leg := range route.GetLegs() {
				shape, e := routing.DecodePolyline6(leg.GetShape())
				if e != nil {
					return e
				}
				for i, p := range shape {
					has = true
					if p.Lat > 12.975 {
						high = true
					}
					if i > 0 {
						a := shape[i-1]
						if math.Abs(a.Lat-12.970) < 1e-6 && math.Abs(p.Lat-12.970) < 1e-6 && math.Abs(a.Lon-p.Lon) > 1e-6 {
							low = true
						}
					}
				}
			}
		}
		ok := has && high == row.High
		if row.Name == "truck-high" {
			ok = ok && !low
		}
		if row.NoRoute {
			ok = !has && api.GetInfo().GetErrors() != nil
		}
		results = append(results, map[string]any{"name": row.Name, "passed": ok, "high": high, "low_segments": low, "http_status": resp.StatusCode, "application_payload_sha256": policy.PayloadHash, "native_request_sha256": digest(raw)})
		if !ok {
			write(dir, "engine-results.json", results)
			return fmt.Errorf("native independent corridor oracle failed: %s", row.Name)
		}
	}
	write(dir, "engine-results.json", results)
	fmt.Printf("{\"passed\":true,\"cases\":%d}\n", len(results))
	return nil
}

func nativeFrom(from, to int) float64 {
	if from > to {
		return float64(1000000-from) / 1e6
	}
	return float64(from) / 1e6
}
func nativeTo(from, to int) float64 {
	if from > to {
		return float64(1000000-to) / 1e6
	}
	return float64(to) / 1e6
}
