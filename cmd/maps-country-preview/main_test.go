package main

import (
	"net/http/httptest"
	"testing"
)

func TestPinnedWorkerVersionAndOrdinaryQueryIsolation(t *testing.T) {
	for _, c := range []struct {
		path string
		want bool
	}{{"/assets/maplibre-gl-worker.mjs?v=6.15.0-joined", true}, {"/assets/maplibre-gl-shared.mjs", true}, {"/assets/maplibre-gl-worker.mjs?v=6.15.0", false}, {"/assets/maplibre-gl-worker.mjs?v=other", false}, {"/assets/maplibre-gl-worker.mjs?v=6.15.0-joined&token=owned", false}, {"/preview.json?v=6.15.0-joined", false}, {"/public/owned/0/0/0.pbf?v=6.15.0-joined", false}, {"/assets/maplibre-gl-worker.mjs?", false}, {"/assets/%6daplibre-gl-worker.mjs?v=6.15.0-joined", false}} {
		r := httptest.NewRequest("GET", "http://127.0.0.1:8830"+c.path, nil)
		if validRequest(r, "127.0.0.1:8830") != c.want {
			t.Fatal("pinned static version policy", c.path)
		}
		r.Host = "other.example"
		if validRequest(r, "127.0.0.1:8830") {
			t.Fatal("request selected its serving origin")
		}
	}
}
