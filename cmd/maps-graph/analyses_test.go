package main

import (
	"crypto/sha256"
	"encoding/hex"
	"os"
	"strings"
	"testing"
)

func TestAnalysisDEMIsSeparatePinnedSyntheticGrid(t *testing.T) {
	root, err := os.OpenRoot(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	raw := `{"version":1,"metadata":{"source":"owned-grid","date":"2026-11-07","resolution_m":450,"vertical_datum":"synthetic","synthetic":true},"west":77.4,"south":12.8,"step":0.004,"rows":2,"cols":2,"values":[100,null,101,102]}`
	write := func(raw string) string {
		t.Helper()
		if err := root.WriteFile("analysis-dem.json", []byte(raw), 0600); err != nil {
			t.Fatal(err)
		}
		sum := sha256.Sum256([]byte(raw))
		return hex.EncodeToString(sum[:])
	}
	expected := write(raw)
	grid, err := readAnalysisDEM(root, expected)
	if err != nil || !grid.Metadata().Synthetic || grid.Metadata().Resolution != 450 {
		t.Fatal("Pinned synthetic analysis grid did not load", err)
	}
	write(strings.Replace(raw, `[100,null,101,102]`, `[101,null,101,102]`, 1))
	if _, err := readAnalysisDEM(root, expected); err == nil {
		t.Fatal("Changed analysis grid escaped pin")
	}
	for _, mutant := range []string{strings.Replace(raw, `"synthetic":true`, `"synthetic":false`, 1), strings.Replace(raw, `"rows":2`, `"rows":257`, 1), strings.Replace(raw, `"version":1`, `"version":1,"unknown":true`, 1)} {
		if _, err := readAnalysisDEM(root, write(mutant)); err == nil {
			t.Fatal("Unadmitted or malformed analysis grid accepted")
		}
	}
}
