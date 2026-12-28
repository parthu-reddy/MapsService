package publicmaps

import (
	"bytes"
	"context"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"

	"mapsservice.local/maps/internal/platform/digest"
)

type tileServer func(*http.Request) (*http.Response, error)

func (s tileServer) RoundTrip(r *http.Request) (*http.Response, error) { return s(r) }

// tileOne answers one national tile to a browser, without a network between this server and the tile server.
func tileOne(t testing.TB) func() {
	tile := bytes.Join([][]byte{roadLayer, poiLayer, waterLayer}, nil)
	zipped := stored(t, tile)
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { martinServes(w, r, tile, zipped) }))
	defer up.Close() // only the check at the start asks it
	h, err := New(context.Background(), Config{Directory: nationalDir(t, nil, Tile{0, 0, 0, digest.Hex(tile)}), PublicURL: "https://maps.example/maps/", MartinURL: up.URL})
	if err != nil {
		t.Fatal(err)
	}
	h.client.Transport = tileServer(func(*http.Request) (*http.Response, error) {
		return &http.Response{StatusCode: 200, Header: http.Header{"Content-Encoding": {"gzip"}}, Body: io.NopCloser(bytes.NewReader(zipped)), ContentLength: int64(len(zipped))}, nil
	})
	return func() {
		w, r := httptest.NewRecorder(), httptest.NewRequest("GET", "/maps/public/"+h.Revision()+"/tiles/0/0/0.mvt", nil)
		r.Header.Set("Accept-Encoding", "gzip")
		h.ServeHTTP(w, r)
		if w.Code != 200 || w.Body.Len() != len(zipped) {
			t.Fatal(w.Code, w.Body.Len())
		}
	}
}

func BenchmarkTile(b *testing.B) {
	for serve := tileOne(b); b.Loop(); {
		serve()
	}
}

// Unlike time, the number of allocations does not depend on the machine. The limit is about 15 % above today's. The test's own request and recorder are part of it.
func TestTileKeepsItsAllocations(t *testing.T) {
	if n := testing.AllocsPerRun(100, tileOne(t)); n > 100 {
		t.Fatalf("%.0f allocations", n)
	}
}
