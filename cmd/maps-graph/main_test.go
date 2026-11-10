package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/routinggraph"
)

func TestServingAbsentOrInvalidGraphIsUnavailableWithoutRelaxingMount(t *testing.T) {
	root, err := os.OpenRoot(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	for _, content := range []string{"", `{"untrusted":"fixture-canary"}`} {
		if content != "" {
			if err := root.WriteFile("manifest.json", []byte(content), 0600); err != nil {
				t.Fatal(err)
			}
		}
		if err := verifyServingGraph(context.Background(), root); !errors.Is(err, routinggraph.ErrUnavailable) {
			t.Fatal("serving candidate was not unavailable", err)
		}
		if _, err := routinggraph.Verify(context.Background(), root); !errors.Is(err, routinggraph.ErrInvalid) {
			t.Fatal("verification diagnosis changed", err)
		}
	}
	var out bytes.Buffer
	if run(context.Background(), []string{"serve", "--root", root.Name()}, &out) != 1 {
		t.Fatal("unapproved mount accepted")
	}
	var body map[string]string
	if err := json.Unmarshal(out.Bytes(), &body); err != nil || body["code"] != "INVALID_GRAPH_CANDIDATE" {
		t.Fatal("mount guard changed", err)
	}
}

func TestDirectionsConfigurationRequiresPinnedSyntheticGraphAndLoopbackEngine(t *testing.T) {
	graph, err := os.OpenRoot(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	defer graph.Close()
	input, err := os.OpenRoot(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	defer input.Close()

	manifest := routinggraph.Manifest{Release: "sha256:" + strings.Repeat("a", 64)}
	config := fmt.Sprintf(`{"version":1,"graph_release":%q,"coverage_release":"00000000-0000-4000-8000-000000000905"}`, manifest.Release)
	synthetic := `{"synthetic":true}`
	loopback := `{"httpd":{"service":{"listen":"tcp://127.0.0.1:8002"}}}`
	for _, test := range []struct {
		name, config, source, recipe string
		valid                        bool
	}{
		{"verified pins", config, synthetic, loopback, true},
		{"different graph pin", strings.Replace(config, "sha256:", "other:", 1), synthetic, loopback, false},
		{"non-synthetic source", config, `{"synthetic":false}`, loopback, false},
		{"wildcard engine", config, synthetic, strings.Replace(loopback, "127.0.0.1", "*", 1), false},
		{"unknown configuration", strings.Replace(config, `"version":1`, `"version":1,"production":true`, 1), synthetic, loopback, false},
		{"analyses need DEM pin", strings.Replace(config, `"version":1`, `"version":1,"analyses":true`, 1), synthetic, loopback, false},
		{"disabled analyses refuse leftover DEM", strings.Replace(config, `"version":1`, `"version":1,"analysis_dem_sha256":"abc"`, 1), synthetic, loopback, false},
		{"invalid DEM digest", strings.Replace(config, `"version":1`, `"version":1,"analyses":true,"analysis_dem_sha256":"`+strings.Repeat("z", 64)+`"`, 1), synthetic, loopback, false},
	} {
		t.Run(test.name, func(t *testing.T) {
			if err := input.WriteFile("directions.json", []byte(test.config), 0600); err != nil {
				t.Fatal(err)
			}
			if err := graph.WriteFile("source-manifest.json", []byte(test.source), 0600); err != nil {
				t.Fatal(err)
			}
			if err := graph.WriteFile("valhalla.json", []byte(test.recipe), 0600); err != nil {
				t.Fatal(err)
			}
			if _, err := readDirectionsConfig(graph, input, manifest); (err == nil) != test.valid {
				t.Fatalf("valid=%v, got %v", test.valid, err)
			}
		})
	}
}
