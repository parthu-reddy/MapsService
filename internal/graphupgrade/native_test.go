package graphupgrade

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"math"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
)

// This pure fault inventory tests the new binding/probe boundary, not native
// catalogue creation. Actual constructor/descriptor and engine proof is native.
func TestNativeBindingPinsAndSafeFailures(t *testing.T) {
	ctx := context.Background()
	catalog, err := roads.NewCatalog(roads.CatalogDocument{Schema: 1, Graph: "g2", Profile: "p2", SourceSHA256: strings.Repeat("a", 64), Edges: []roads.Edge{{ID: "1", Segment: "physical", RoadID: "10000000-0000-4000-8000-000000000001", Forward: true, Carriageway: "a", Nodes: [2]string{"a", "b"}, Geometry: [2]roads.Point{{77, 12}, {77.001, 12}}}}})
	if err != nil {
		t.Fatal(err)
	}
	var output bytes.Buffer
	previous := nativeLog
	nativeLog = slog.New(slog.NewJSONHandler(&output, nil))
	defer func() { nativeLog = previous }()
	proof := routinggraph.Proof{GraphRelease: "g1", ProfileRelease: "smoke1", Status: "candidate_ready", CanaryMetres: 100}
	probeErr := error(nil)
	n := &nativeBinding{pins: [2]nativePin{
		{graph: releases.Ref{Release: "graph-label-1", SHA256: strings.Repeat("b", 64)}, profile: releases.Ref{Release: "profile-label-1", SHA256: strings.Repeat("c", 64)}, graphID: "g1", profileID: "p1", catalog: "source", smoke: "smoke1", check: func(context.Context) (routinggraph.Proof, error) { return proof, probeErr }},
		{graph: releases.Ref{Release: "graph-label-2", SHA256: strings.Repeat("d", 64)}, profile: releases.Ref{Release: "profile-label-2", SHA256: strings.Repeat("e", 64)}, graphID: "g2", profileID: "p2", catalog: catalog.Hash(), smoke: "smoke2", check: func(context.Context) (routinggraph.Proof, error) {
			return routinggraph.Proof{GraphRelease: "g2", ProfileRelease: "smoke2", Status: "candidate_ready", CanaryMetres: 100}, nil
		}},
	}}
	s := Store{Target: catalog, SourceProfile: ProfileBinding{n.pins[0].profile.SHA256, "p1"}, TargetProfile: ProfileBinding{n.pins[1].profile.SHA256, "p2"}}
	sets := []releases.Snapshot{{Manifest: &releases.Manifest{Components: map[string]releases.Ref{"graph": n.pins[0].graph, "profiles": n.pins[0].profile}}}, {Manifest: &releases.Manifest{Components: map[string]releases.Ref{"graph": n.pins[1].graph, "profiles": n.pins[1].profile}}}}
	if err := n.matches(ctx, sets, s); err != nil {
		t.Fatal(err)
	}
	sets[0].Manifest.Components["graph"] = n.pins[1].graph
	if !errors.Is(n.matches(ctx, sets, s), access.ErrUnavailable) {
		t.Fatal("mixed descriptors admitted")
	}
	sets[0].Manifest.Components["graph"] = n.pins[0].graph
	for _, change := range []func(){func() { proof.GraphRelease = "wrong" }, func() { proof.ProfileRelease = "wrong" }, func() { proof.ProductionAdmitted = true }, func() { proof.CanaryMetres = math.Inf(1) }, func() { proof.CanaryMetres = math.NaN() }, func() { probeErr = errors.New("private-native-error-canary") }} {
		proof = routinggraph.Proof{GraphRelease: "g1", ProfileRelease: "smoke1", Status: "candidate_ready", CanaryMetres: 100}
		probeErr = nil
		change()
		if !errors.Is(n.matches(ctx, sets, s), access.ErrUnavailable) {
			t.Fatal("unsafe native proof admitted")
		}
	}
	dead, cancel := context.WithCancel(ctx)
	cancel()
	if !errors.Is(n.matches(dead, sets, s), access.ErrUnavailable) {
		t.Fatal("canceled context admitted")
	}
	if strings.Contains(output.String(), "canary") || strings.Contains(output.String(), "graph-label") {
		t.Fatal("private diagnostics")
	}
	for _, line := range strings.Split(strings.TrimSpace(output.String()), "\n") {
		var record map[string]any
		if json.Unmarshal([]byte(line), &record) != nil || record["operation"] != "graph_upgrade_native" || len(record["request_id"].(string)) != 32 || record["duration_seconds"].(float64) < 0 || record["stage"] == "" || record["error_kind"] == "" {
			t.Fatal("unsafe diagnostic", record)
		}
	}
	if _, err := NewNative(ctx, nil, nil, NativeCatalog{}, NativeCatalog{}); !errors.Is(err, ErrInput) {
		t.Fatal(err)
	}
}
