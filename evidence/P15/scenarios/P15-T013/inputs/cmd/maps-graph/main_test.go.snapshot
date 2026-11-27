package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"os"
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
