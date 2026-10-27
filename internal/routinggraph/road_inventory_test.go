package routinggraph

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"strings"
	"testing"
)

func inventoryFixture() map[string]any {
	shape := [][]float64{{77, 12}, {77.001, 12}, {77.001, 12.001}}
	return map[string]any{"version": 1, "engine_version": "3.9.1", "tiles": 1, "edge_count": 2, "vertices": 6, "edges": []any{
		map[string]any{"id": "18446744073709551614", "way": "18446744073709551615", "start_node": "11", "end_node": "22", "opposite": "18446744073709551615", "forward": true, "forward_access": 1, "reverse_access": 2, "shape": shape, "access_restriction": 0, "turn_restrictions": 0, "start_restriction": 0, "end_restriction": 0},
		map[string]any{"id": "18446744073709551615", "way": "18446744073709551615", "start_node": "22", "end_node": "11", "opposite": "18446744073709551614", "forward": false, "forward_access": 2, "reverse_access": 1, "shape": shape, "access_restriction": 0, "turn_restrictions": 0, "start_restriction": 0, "end_restriction": 0},
	}}
}
func inventoryRaw(v any) ([]byte, string) {
	raw, _ := json.Marshal(v)
	sum := sha256.Sum256(raw)
	return raw, hex.EncodeToString(sum[:])
}

func TestCompleteInventoryTopologyCountsAndExactIdentities(t *testing.T) {
	raw, hash := inventoryRaw(inventoryFixture())
	edges, err := decodeRoadInventory(raw, hash)
	if err != nil || len(edges) != 2 || edges[0].ID != "18446744073709551614" || edges[1].Way != "18446744073709551615" || len(edges[0].Shape) != 3 {
		t.Fatal("exact native inventory", err, edges)
	}
	for _, kind := range []string{"count", "vertices", "tile-limit", "duplicate", "missing-opposite", "reverse-topology", "direction", "access", "malformed-dimension", "empty-shape", "closed-mismatch", "unknown", "numeric-id", "missing-forward"} {
		t.Run(kind, func(t *testing.T) {
			v := inventoryFixture()
			es := v["edges"].([]any)
			a, b := es[0].(map[string]any), es[1].(map[string]any)
			switch kind {
			case "count":
				v["edge_count"] = 3
			case "vertices":
				v["vertices"] = 5
			case "tile-limit":
				v["tiles"] = 65
			case "duplicate":
				es[1] = a
			case "missing-opposite":
				b["opposite"] = "3"
			case "reverse-topology":
				b["end_node"] = "33"
			case "direction":
				b["forward"] = true
			case "access":
				b["reverse_access"] = 3
			case "malformed-dimension":
				a["shape"] = [][]float64{{77, 12, 0}, {77.001, 12}, {77.001, 12.001}}
			case "empty-shape":
				a["shape"] = [][]float64{}
			case "closed-mismatch":
				a["start_node"] = "22"
			case "unknown":
				v["browser_authority"] = true
			case "numeric-id":
				a["id"] = json.Number("18446744073709551614")
			case "missing-forward":
				delete(a, "forward")
			}
			raw, hash := inventoryRaw(v)
			if _, err := decodeRoadInventory(raw, hash); err == nil {
				t.Fatal("malformed/incomplete inventory accepted")
			}
		})
	}
	for _, raw := range [][]byte{append([]byte{}, append(raw, []byte("{}")...)...), []byte(strings.Repeat(" ", RoadInventoryBytes+1)), []byte(`{"version":1,"version":2}`)} {
		sum := sha256.Sum256(raw)
		if _, err := decodeRoadInventory(raw, hex.EncodeToString(sum[:])); err == nil {
			t.Fatal("ambiguous/unbounded inventory accepted")
		}
	}
	if _, err := decodeRoadInventory(raw, strings.Repeat("0", 64)); err == nil {
		t.Fatal("output integrity ignored")
	}
	if _, err := (Lease{}).InspectRoadInventory(context.Background(), raw, RoadInventorySeal{}); err != ErrInvalid {
		t.Fatal("untrusted inventory capability", err)
	}
}

func TestInventoryPreferenceEligibilityPreservesHardRestrictionsAndUnknowns(t *testing.T) {
	v := inventoryFixture()
	raw, _ := json.Marshal(v)
	var doc struct {
		Edges []inventoryEdge `json:"edges"`
	}
	json.Unmarshal(raw, &doc)
	for _, tc := range []struct {
		name             string
		tags             map[string]string
		allowed, present bool
		height           float64
	}{
		{"plain", map[string]string{}, true, true, 0}, {"private", map[string]string{"access": "private"}, false, true, 0}, {"specific", map[string]string{"access": "no", "motorcar": "yes"}, true, true, 0}, {"destination", map[string]string{"access": "destination"}, false, true, 0}, {"height", map[string]string{"maxheight": "2.5 m"}, true, true, 2.5}, {"conditional", map[string]string{"access:conditional": "yes @ (Mo)"}, false, false, 0}, {"units", map[string]string{"maxheight": "8 ft"}, false, false, 0}, {"unknown", map[string]string{"access": "customers"}, false, false, 0}, {"weight", map[string]string{"maxweight": "10"}, false, false, 0},
	} {
		t.Run(tc.name, func(t *testing.T) {
			legal, err := inventoryEligibility(doc.Edges, map[string]map[string]string{"18446744073709551615": tc.tags})
			if err != nil {
				t.Fatal(err)
			}
			got, ok := legal["car:18446744073709551614"]
			if ok != tc.present || ok && (got.Allowed != tc.allowed || got.MaximumHeight != tc.height) {
				t.Fatal(got, ok)
			}
			if ok && tc.name == "plain" && legal["truck:18446744073709551614"].Allowed {
				t.Fatal("native forward-access bypass")
			}
		})
	}
	if _, err := inventoryEligibility(doc.Edges, map[string]map[string]string{}); err == nil {
		t.Fatal("missing source way accepted")
	}
	for _, field := range []string{"access_restriction", "turn_restrictions", "start_restriction", "end_restriction"} {
		v := inventoryFixture()
		v["edges"].([]any)[0].(map[string]any)[field] = 1
		raw, _ := json.Marshal(v)
		json.Unmarshal(raw, &doc)
		legal, err := inventoryEligibility(doc.Edges, map[string]map[string]string{"18446744073709551615": {}})
		if err != nil {
			t.Fatal(err)
		}
		if _, ok := legal["car:18446744073709551614"]; ok {
			t.Fatal("unknown native restriction ignored", field)
		}
	}
}

func TestInventoryRequiresASealedFileBackedPool(t *testing.T) {
	lease := Lease{pool: &Pool{manifest: Manifest{SourceSHA: strings.Repeat("a", 64)}}, GraphRelease: "sha256:" + strings.Repeat("b", 64)}
	seal := RoadInventorySeal{Graph: lease.GraphRelease, SourceSHA256: strings.Repeat("a", 64), ToolSHA256: strings.Repeat("c", 64), OutputSHA256: strings.Repeat("d", 64), EngineImage: EngineImage}
	if _, err := lease.InspectRoadInventory(context.Background(), nil, seal); err != ErrInvalid {
		t.Fatal("unsealed regional/non-file pool accepted", err)
	}
}
