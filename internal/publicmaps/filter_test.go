package publicmaps

import (
	"bytes"
	"os"
	"testing"
)

func TestParseAllowedLayers(t *testing.T) {
	// Equivalent queries in different orders and formats
	q1 := "layers=roads,pois"
	q2 := "layers=pois&layers=roads"
	q3 := "layers=roads&layers=pois&layers=roads"
	q4 := "layer=pois,roads"

	l1, k1, err1 := parseAllowedLayers(q1)
	_, k2, err2 := parseAllowedLayers(q2)
	_, k3, err3 := parseAllowedLayers(q3)
	_, k4, err4 := parseAllowedLayers(q4)

	if err1 != nil || err2 != nil || err3 != nil || err4 != nil {
		t.Fatalf("unexpected error: %v %v %v %v", err1, err2, err3, err4)
	}

	if k1 != "pois,roads" || k2 != k1 || k3 != k1 || k4 != k1 {
		t.Fatalf("canonical key mismatch: k1=%s k2=%s k3=%s k4=%s", k1, k2, k3, k4)
	}

	if len(l1) != 2 || l1[0] != "pois" || l1[1] != "roads" {
		t.Fatalf("unexpected layers: %v", l1)
	}

	// Distinct query
	lDist, kDist, errDist := parseAllowedLayers("layers=water")
	if errDist != nil || kDist != "water" || len(lDist) != 1 || lDist[0] != "water" {
		t.Fatalf("unexpected distinct: %v %s %v", lDist, kDist, errDist)
	}
	if kDist == k1 {
		t.Fatal("distinct collided with k1")
	}

	// Unallowed parameter
	if _, _, err := parseAllowedLayers("layers=roads&evil=drop"); err == nil {
		t.Fatal("expected unallowed key error")
	}

	// Unallowed layer
	if _, _, err := parseAllowedLayers("layers=roads,secret_layer"); err == nil {
		t.Fatal("expected unallowed layer error")
	}

	// Empty query
	if _, _, err := parseAllowedLayers(""); err == nil {
		t.Fatal("expected empty query error")
	}
}

func TestFilterMVTDeterminism(t *testing.T) {
	raw, err := os.ReadFile("/tmp/test_tile.mvt")
	if err != nil {
		t.Skip("skipping test without /tmp/test_tile.mvt")
	}

	l1, _, _ := parseAllowedLayers("layers=roads,pois")
	l2, _, _ := parseAllowedLayers("layers=pois&layers=roads")

	out1, err1 := filterMVT(raw, l1)
	out2, err2 := filterMVT(raw, l2)
	if err1 != nil || err2 != nil {
		t.Fatalf("filtering failed: %v %v", err1, err2)
	}

	if !bytes.Equal(out1, out2) {
		t.Fatal("permuted filter order produced differing bytes!")
	}

	outWater, errWater := filterMVT(raw, []string{"water"})
	if errWater != nil {
		t.Fatalf("water filtering failed: %v", errWater)
	}
	if bytes.Equal(out1, outWater) {
		t.Fatal("water tile collided with pois,roads tile!")
	}
}
