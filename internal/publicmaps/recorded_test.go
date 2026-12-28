package publicmaps

import (
	"bytes"
	"context"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/recorded"
)

// Every address with every method, query, encoding, condition and range, on a small archive, the national tiles and the
// live fixtures, also while the tile server fails: the answers and tile reads of 29 December 2026.
func TestHostingAnswersAsRecorded(t *testing.T) {
	tile := bytes.Join([][]byte{roadLayer, poiLayer, waterLayer}, nil)
	zipped, broken := stored(t, tile), []byte("not a map tile")
	reads, lines := []string{}, []string{}
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		reads = append(reads, r.URL.String()+" "+r.Header.Get("Accept-Encoding"))
		switch r.URL.Path {
		case "/basemap/0/0/0", "/public_fixture/0/0/0":
			martinServes(w, r, tile, zipped)
		case "/basemap/1/0/0", "/public_fixture/1/0/0":
			w.WriteHeader(204)
		case "/basemap/1/0/1", "/public_fixture/1/0/1":
			w.WriteHeader(500)
		case "/basemap/1/1/0", "/public_fixture/1/1/0": // empty with 200
		case "/basemap/2/0/0":
			martinServes(w, r, broken, stored(t, broken))
		default:
			w.Header().Set("Content-Encoding", "br")
			_, _ = w.Write(tile)
		}
	}))
	defer up.Close()
	open := func(directory string, live bool) *Hosting {
		h, err := New(context.Background(), Config{Directory: directory, PublicURL: "https://maps.example/maps/", MartinURL: up.URL, LiveFixtures: live})
		if err != nil {
			t.Fatal(err)
		}
		return h
	}
	small := open(snapshotDir(t, tile, 1), true)
	national := open(nationalDir(t, nil, Tile{0, 0, 0, digest.Hex(tile)}), false)

	send := func(kind string, h *Hosting, method, target string, headers ...string) {
		r := httptest.NewRequest(method, "/", nil)
		path, query, _ := strings.Cut(strings.Replace(target, "REVISION", h.Revision(), 1), "?")
		r.URL.Path, r.URL.RawQuery = path, query
		for _, header := range headers {
			name, value, _ := strings.Cut(header, ": ")
			r.Header.Add(name, value)
		}
		lines = append(lines, strings.Join(append([]string{kind, method, target}, headers...), " ")+" -> "+recorded.Answer(h, r, &reads))
	}
	const root = "/maps/public/REVISION/"
	tiles := []string{"/0/0/0.mvt", "/1/0/0.mvt", "/1/0/1.mvt", "/1/1/0.mvt", "/1/1/1.mvt", "/2/0/0.mvt"}
	names := []string{root, root + "schema.json", root + "basemap.pmtiles", root + "basemap.json", root + "manifest.json", root + "other/0/0/0.mvt", root + "tiles/0/0/0", root + "tiles/0/0.mvt",
		root + "tiles/15/0/0.mvt", root + "tiles/1/2/0.mvt", root + "tiles/1/01/0.mvt", root + "tiles/0/0/0/0.mvt", root + strings.Repeat("a", 300), "/maps/public/other/schema.json", "/elsewhere", "/maps/public/",
		"/maps/public/live/fixtures/0/0/0/0.mvt", "/maps/public/live/fixtures/02/0/0/0.mvt", "/maps/public/live/fixtures/x/0/0/0.mvt", "/maps/public/live/fixtures/2/0/0/0", "/maps/public/live/fixtures/2/1/2/0.mvt", "/maps/public/live/other"}
	served := []string{root + "schema.json", root + "basemap.pmtiles"}
	for _, address := range tiles {
		names = append(names, root+"tiles"+address, root+"filtered"+address, root+"filtered"+address+"?layers=roads", "/maps/public/live/fixtures/2"+address)
	}
	served = append(served, root+"tiles/0/0/0.mvt", root+"filtered/0/0/0.mvt?layers=roads", "/maps/public/live/fixtures/2/0/0/0.mvt")
	preflight := []string{"Access-Control-Request-Method: GET", "Access-Control-Request-Headers: Range, if-none-match"}
	for _, on := range []struct {
		kind string
		h    *Hosting
	}{{"small", small}, {"national", national}} {
		for _, name := range names {
			for _, method := range []string{"GET", "HEAD", "POST", "OPTIONS"} {
				send(on.kind, on.h, method, name)
			}
			send(on.kind, on.h, "OPTIONS", name, preflight...)
			send(on.kind, on.h, "GET", name, "Accept-Encoding: gzip")
			if !strings.Contains(name, "?") {
				send(on.kind, on.h, "GET", name+"?a=1")
			}
		}
		for _, name := range served {
			for _, encoding := range []string{"gzip", "gzip;q=0", "br", "*;q=0", "identity;q=0", "gzip, identity;q=0", "gzip;q=0, identity;q=0", "gzip;q=1.5"} {
				send(on.kind, on.h, "GET", name, "Accept-Encoding: "+encoding)
			}
			for _, tag := range []string{"*", `"other"`, "x"} {
				send(on.kind, on.h, "GET", name, "If-None-Match: "+tag)
				send(on.kind, on.h, "HEAD", name, "If-None-Match: "+tag, "Accept-Encoding: gzip")
			}
			for _, value := range []string{"bytes=0-9", "bytes=5-", "bytes=-5", "bytes=-0", "bytes=9-5", "bytes=9999-", "bytes=0-1,3-4", "items=0-1", "bytes=x", "bytes=0-99999999999999999999"} {
				send(on.kind, on.h, "GET", name, "Range: "+value)
			}
			send(on.kind, on.h, "HEAD", name, "Range: bytes=0-9")
			send(on.kind, on.h, "GET", name, "Range: bytes=0-9", "Range: bytes=2-3")
			send(on.kind, on.h, "GET", name, "Range: bytes=0-9", `If-Range: "other"`)
			send(on.kind, on.h, "OPTIONS", name, "Access-Control-Request-Method: POST")
			send(on.kind, on.h, "OPTIONS", name, "Access-Control-Request-Method: HEAD", "Access-Control-Request-Headers: If-Range, Cookie")
		}
		for _, query := range []string{"", "layers=", "layers=roads,pois", "layers=pois&layer=roads", "layers=none", "layers=roads&a=1", "layers=%zz", "layers=roads,roads"} {
			send(on.kind, on.h, "GET", root+"filtered/0/0/0.mvt?"+query, "Accept-Encoding: gzip")
		}
	}
	recorded.Compare(t, "hosting.txt", lines)
}
