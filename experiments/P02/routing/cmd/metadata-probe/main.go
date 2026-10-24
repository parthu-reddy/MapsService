package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	routing "mapsservice.local/p02-routing"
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
		req, res := name+".request.json", name+".response"
		if o.Endpoint == "trace_attributes" {
			res += ".protobuf"
		} else {
			res += ".json"
		}
		_ = os.WriteFile(filepath.Join(dir, req), o.Request, 0600)
		_ = os.WriteFile(filepath.Join(dir, res), o.Response, 0600)
		observations = append(observations, map[string]any{"endpoint": o.Endpoint, "request": req, "response": res, "http_status": o.HTTPStatus})
	}
	var reference struct {
		Walks map[string]routing.Walk `json:"walks"`
	}
	raw, e := os.ReadFile(os.Getenv("MAPS_REFERENCE_RESULTS"))
	if e != nil || json.Unmarshal(raw, &reference) != nil || len(reference.Walks["forward"].Edges) < 2 {
		fmt.Fprintln(os.Stderr, "Missing accepted graph fixture reference")
		os.Exit(2)
	}
	graph := os.Getenv("MAPS_GRAPH_RELEASE")
	client, e := routing.New(os.Getenv("MAPS_ENGINE_URL"), graph, true, record)
	if e != nil {
		os.Exit(2)
	}
	defer client.Close()
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	allowed := map[string]routing.DirectedIdentity{}
	for _, name := range []string{"forward", "reverse"} {
		for _, edge := range reference.Walks[name].Edges {
			allowed[edge.ID] = routing.DirectedIdentity{ID: edge.ID, Forward: edge.Forward}
		}
	}
	selection := func(w routing.Walk) (routing.Selection, error) {
		expected := []routing.DirectedIdentity{}
		for _, edge := range w.Edges {
			identity, ok := allowed[edge.ID]
			if !ok {
				return routing.Selection{}, routing.ErrInput
			}
			expected = append(expected, identity)
		}
		return routing.VerifySelection(w, graph, expected)
	}
	first := reference.Walks["forward"].Edges[0]
	attributes := json.RawMessage(`{"maintenance":{"verified":true,"date":"synthetic"},"customScore":1.5,"nullable":null,"array":[1,"two",false],"ಕನ್ನಡ":"हिन्दी","costing":"truck","exclude_polygons":[[[77,12],[78,12],[78,13],[77,12]]],"role":"MapsDataApprover","url":"https://never-fetch.invalid/"}`)
	road := routing.Record{ID: "road-inspection", SubjectKind: "road_section", SubjectID: "synthetic-section-101", SubjectRevision: "section-v1", Attributes: attributes, Binding: &routing.SectionBinding{Graph: graph, EdgeID: first.ID, Forward: first.Forward, From: .25, To: .75}, Publication: "private_draft"}
	store, e := routing.OpenStore(filepath.Join(dir, "metadata-store"))
	if e != nil {
		os.Exit(2)
	}
	e = store.Put(road)
	check("arbitrary_metadata_persisted", e == nil, nil)
	reopened, _ := routing.OpenStore(filepath.Join(dir, "metadata-store"))
	loaded, e := reopened.Get(road.ID)
	check("reopen_types_values_subject", e == nil && string(loaded.Attributes) == string(attributes) && loaded.SubjectID == road.SubjectID && loaded.Publication == "private_draft", loaded)
	intervals := map[string][]routing.Enrichment{}
	walks := map[string]routing.Walk{}
	for _, test := range []struct {
		name    string
		a, b    float64
		matches int
	}{{"cross", 77.592, 77.598, 1}, {"reverse", 77.598, 77.592, 0}, {"miss", 77.598, 77.5995, 0}} {
		walk, err := client.Trace(ctx, routing.Car, []routing.Point{{Lon: test.a, Lat: 12.970}, {Lon: test.b, Lat: 12.970}}, true)
		check(test.name+"_native_walk", err == nil, walk)
		if err != nil {
			continue
		}
		walks[test.name] = walk
		s, err := selection(walk)
		check(test.name+"_explicit_selected_identity", err == nil, nil)
		if err != nil {
			continue
		}
		out, err := routing.Enrich(s, graph, []routing.Record{loaded})
		check(test.name+"_interval_scope", err == nil && len(out) == test.matches, out)
		intervals[test.name] = out
		if test.matches > 0 {
			check("middle_half_not_expanded", len(out) == 1 && out[0].From == .25 && out[0].To == .75, out)
		}
	}
	ambiguous := reference.Walks["ambiguous"]
	_, err := routing.VerifySelection(ambiguous, ambiguous.Graph, []routing.DirectedIdentity{})
	check("high_confidence_ambiguity_cannot_bind", errors.Is(err, routing.ErrAmbiguous) && ambiguous.Confidence == 1, nil)
	if cross, ok := walks["cross"]; ok {
		s, err := selection(cross)
		if err == nil {
			_, err = routing.Enrich(s, "sha256:"+strings.Repeat("f", 64), []routing.Record{loaded})
			check("wrong_active_graph_rejected", errors.Is(err, routing.ErrGraph), nil)
		}
	}
	origin := routing.Point{Lon: 77.590, Lat: 12.970}
	destination := routing.Point{Lon: 77.610, Lat: 12.970}
	direct, err := client.Calculate(ctx, routing.Car, []routing.Point{origin, destination})
	check("direct_path", err == nil, direct)
	alternative, err := client.Calculate(ctx, routing.Car, []routing.Point{origin, {Lon: 77.600, Lat: 12.980}, destination})
	check("same_endpoints_different_path", err == nil && strings.Join(direct.Shapes, "|") != strings.Join(alternative.Shapes, "|"), alternative)
	pathHash := func(route routing.Route) string {
		b, _ := json.Marshal(route)
		h := sha256.Sum256(b)
		return "path-" + hex.EncodeToString(h[:])
	}
	chosenRevision, otherRevision := pathHash(direct), pathHash(alternative)
	note := routing.Record{ID: "chosen-route-note", SubjectKind: "saved_route", SubjectID: "saved-route-a", SubjectRevision: chosenRevision, Attributes: json.RawMessage(`{"note":"only the selected path","anything":null}`), Publication: "private_draft"}
	err = store.Put(note)
	check("route_note_persisted", err == nil, nil)
	storedNote, err := reopened.Get(note.ID)
	check("route_note_roundtrip", err == nil, nil)
	records := []routing.Record{loaded, storedNote}
	check("route_note_selected_revision_only", len(routing.ForSavedPath("saved-route-a", chosenRevision, records)) == 1 && len(routing.ForSavedPath("saved-route-a", otherRevision, records)) == 0 && len(routing.ForSavedPath("saved-route-b", chosenRevision, records)) == 0, nil)
	after, err := client.Calculate(ctx, routing.Car, []routing.Point{origin, destination})
	check("descriptive_attributes_do_not_change_route", err == nil && direct.Metres == after.Metres && strings.Join(direct.Shapes, "|") == strings.Join(after.Shapes, "|"), after)
	for _, o := range observations {
		if o["endpoint"] == "route" {
			b, _ := os.ReadFile(filepath.Join(dir, o["request"].(string)))
			var fields map[string]any
			_ = json.Unmarshal(b, &fields)
			_, polygon := fields["exclude_polygons"]
			_, role := fields["role"]
			check("native_route_payload_whitelist", fields["costing"] == "auto" && !polygon && !role && len(fields) == 3, nil)
		}
	}
	report := map[string]any{"passed": !failed, "checks": checks, "intervals": intervals, "walks": walks, "records": records, "chosen_path_revision": chosenRevision, "alternative_path_revision": otherRevision, "observations": observations, "scope": "Actual Go candidate storage and native graph interval/path binding. Explicit fixture selection only; production DB, identity, ACL, publishing and survey accuracy remain later work."}
	encoded, _ := json.MarshalIndent(report, "", "  ")
	_ = os.WriteFile(filepath.Join(dir, "metadata-results.json"), append(encoded, '\n'), 0600)
	fmt.Println(string(encoded))
	if failed {
		os.Exit(1)
	}
}
