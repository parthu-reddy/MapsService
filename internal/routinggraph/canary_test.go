package routinggraph

import (
	"context"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestCanaryEndpointsAndMetadataBoundary(t *testing.T) {
	points := [2]Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}
	shape := "_`svW_{y~rC?_g^"
	if !canaryShape(shape, points) {
		t.Fatal("frozen polyline6 rejected")
	}
	other := points
	other[0].Lat += 0.1
	other[1].Lat += 0.1
	for _, s := range []string{"", shape[:len(shape)-1], strings.Repeat("~", 15), "onepoint", shape + "?"} {
		if canaryShape(s, points) {
			t.Fatal("bad shape accepted")
		}
	}
	if canaryShape(shape, other) {
		t.Fatal("distant identical-length route accepted")
	}
	_, root, _, _, _ := fixture(t)
	for _, n := range []int{MetadataLimit - 1, MetadataLimit, MetadataLimit + 1} {
		if e := root.WriteFile("metadata", make([]byte, n), 0600); e != nil {
			t.Fatal(e)
		}
		_, e := Read(root, "metadata", MetadataLimit)
		if (e == nil) != (n <= MetadataLimit) {
			t.Fatal(n, e)
		}
	}
	handler := Handler(nil)
	for _, r := range []struct {
		path string
		code int
	}{{"/healthz", 200}, {"/readyz", 503}} {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest("GET", r.path, nil).WithContext(context.Background()))
		if w.Code != r.code {
			t.Fatal(r, w.Code)
		}
	}
}
