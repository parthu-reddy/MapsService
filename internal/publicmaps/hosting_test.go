package publicmaps

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"io"
	"log/slog"
	"mapsservice.local/maps/internal/platform/digest"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestPublicSnapshotGuards(t *testing.T) {
	dir := t.TempDir()
	dir, _ = filepath.EvalSymlinks(dir)
	archive := append([]byte("PMTiles\x03"), make([]byte, 119)...)
	layers := map[string]any{}
	vectorLayers := []map[string]any{}
	for _, name := range []string{"land", "water", "roads", "buildings", "boundaries", "labels", "pois"} {
		layers[name] = map[string]any{}
		vectorLayers = append(vectorLayers, map[string]any{"id": name, "fields": map[string]string{"feature_ref": "String"}, "minzoom": 0, "maxzoom": 14})
	}
	schema, _ := json.Marshal(map[string]any{"common_required": map[string]string{"feature_ref": "string"}, "layers": layers})
	tile := bytes.Join([][]byte{roadLayer, poiLayer, waterLayer}, nil)
	for n, b := range map[string][]byte{"basemap.pmtiles": archive, "schema.json": schema} {
		if err := os.WriteFile(filepath.Join(dir, n), b, 0600); err != nil {
			t.Fatal(err)
		}
	}
	tj, _ := json.Marshal(map[string]any{"minzoom": 0, "maxzoom": 14, "bounds": []float64{0, 0, 1, 1}, "vector_layers": vectorLayers})
	m := Manifest{Version: 1, Synthetic: true, ArchiveSHA256: digest.Hex(archive), MBTilesSHA256: digest.Hex(""), SchemaSHA256: digest.Hex(schema), TileJSON: tj, Tiles: []Tile{{0, 0, 0, digest.Hex(tile)}}}
	raw, _ := json.Marshal(m)
	if err := os.WriteFile(filepath.Join(dir, "manifest.json"), raw, 0600); err != nil {
		t.Fatal(err)
	}
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/basemap/0/0/0" || r.Header.Get("Accept-Encoding") != "identity" {
			t.Error("unexpected upstream request")
		}
		_, _ = w.Write(tile)
	}))
	defer up.Close()
	c := Config{Directory: dir, PublicURL: "https://maps.example/maps/", MartinURL: up.URL}
	h, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	url := "/maps/public/" + h.Revision() + "/"
	t.Run("ImmutableSnapshotAndCorruptCandidate", func(t *testing.T) {
		if err := os.WriteFile(filepath.Join(dir, "basemap.pmtiles"), []byte("corrupt"), 0600); err != nil {
			t.Fatal(err)
		}
		if _, err := New(context.Background(), c); err == nil {
			t.Fatal("corrupt candidate accepted")
		}
		r := httptest.NewRecorder()
		h.ServeHTTP(r, httptest.NewRequest("GET", url+"basemap.pmtiles", nil))
		if !bytes.Equal(r.Body.Bytes(), archive) {
			t.Fatal("served bytes mutated")
		}
	})
	// The manifest lists every tile of the archive, so a valid address it lacks has nothing in it. That is an empty
	// tile, as on the national path, and it must be readable cross-origin or a renderer reports a network failure.
	t.Run("AbsentTileIsEmptyAndCrossOriginReadable", func(t *testing.T) {
		for _, path := range []string{url + "tiles/14/0/0.mvt", url + "filtered/14/0/0.mvt?layers=roads"} {
			w := httptest.NewRecorder()
			h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
			if w.Code != 204 || w.Body.Len() != 0 || w.Header().Get("Access-Control-Allow-Origin") != "*" || !strings.Contains(w.Header().Get("Cache-Control"), "immutable") {
				t.Fatalf("%s: %d %v", path, w.Code, w.Header())
			}
		}
	})
	t.Run("StrictAddressesAndPrivateCatalogue", func(t *testing.T) {
		for _, path := range []string{"/catalog", "/maps/public/catalog", url + "../catalog", url + "tiles/15/0/0.mvt", url + "tiles/1/2/0.mvt", url + "tiles/1/01/0.mvt", url + "tiles/1/0/0.mvt?source=private", url + "%73chema.json"} {
			r := httptest.NewRecorder()
			h.ServeHTTP(r, httptest.NewRequest("GET", path, nil))
			if r.Code != 404 || r.Header().Get("Access-Control-Allow-Origin") != "" {
				t.Fatalf("unsafe route %s: %d", path, r.Code)
			}
		}
	})
	t.Run("EncodingAndConditionalIdentity", func(t *testing.T) {
		for _, row := range []struct {
			encoding string
			status   int
			gzip     bool
		}{{"gzip", 200, true}, {"gzip;q=0", 200, false}, {"gzip;q=0, identity;q=0", 406, false}, {"br", 200, false}, {"*;q=0", 406, false}, {"gzip;q=1.5, identity;q=0", 406, false}} {
			r := httptest.NewRequest("GET", url+"tiles/0/0/0.mvt", nil)
			r.Header.Set("Accept-Encoding", row.encoding)
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if w.Code != row.status || (w.Header().Get("Content-Encoding") == "gzip") != row.gzip {
				t.Fatalf("encoding %q: %d %v", row.encoding, w.Code, w.Header())
			}
		}
		r := httptest.NewRequest("GET", url+"schema.json", nil)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		etag := w.Header().Get("ETag")
		r.Header.Set("If-None-Match", `"other", W/`+etag)
		w = httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 304 || w.Body.Len() != 0 {
			t.Fatal("conditional response")
		}
	})
	t.Run("FilteredTileTransport", func(t *testing.T) {
		type result struct {
			status                          int
			key, etag, encoding, vary, cors string
			body                            []byte
		}
		request := func(method, query, encoding, validator, preflight string) result {
			r := httptest.NewRequest(method, url+"filtered/0/0/0.mvt?"+query, nil)
			r.Header.Set("Origin", "https://public.example")
			r.Header.Set("Accept-Encoding", encoding)
			r.Header.Set("If-None-Match", validator)
			r.Header.Set("Access-Control-Request-Method", "GET")
			r.Header.Set("Access-Control-Request-Headers", preflight)
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			head := w.Header()
			if head.Get("Access-Control-Allow-Credentials") != "" {
				t.Error("public tile allowed credentialed CORS")
			}
			return result{w.Code, head.Get("X-Maps-Cache-Key"), head.Get("ETag"), head.Get("Content-Encoding"), head.Get("Vary"), head.Get("Access-Control-Allow-Origin"), w.Body.Bytes()}
		}
		a, b := make(chan result, 1), make(chan result, 1)
		go func() { a <- request("GET", "layers=roads,pois", "", "", "") }()
		go func() { b <- request("GET", "layer=pois&layers=roads", "", "", "") }()
		first, second := <-a, <-b
		if first.status != 200 || second.status != 200 || first.key == "" || first.key != second.key || first.etag != second.etag ||
			!bytes.Equal(first.body, bytes.Join([][]byte{roadLayer, poiLayer}, nil)) || !bytes.Equal(first.body, second.body) || first.vary != "Accept-Encoding" || first.cors != "*" {
			t.Fatal("equivalent filters changed content or cache identity", first, second)
		}
		for _, query := range []string{"layers=water", "layers=water,land"} {
			other := request("GET", query, "", first.etag, "")
			if other.status != 200 || other.key == first.key || other.etag == first.etag || !bytes.Equal(other.body, waterLayer) {
				t.Fatal("distinct filter collided", other)
			}
			first.key, first.etag = other.key, other.etag
		}
		zipped := request("GET", "layers=water,land", "gzip", first.etag, "")
		cached := request("HEAD", "layers=land,water", "gzip", zipped.etag, "")
		unsupported := request("GET", "layers=water,land", "gzip;q=0,identity;q=0", first.etag, "")
		allowed := request("OPTIONS", "layers=roads", "", "", "If-None-Match")
		denied := request("OPTIONS", "layers=roads", "", "", "Authorization")
		if zipped.status != 200 || zipped.etag == first.etag || zipped.encoding != "gzip" || cached.status != 304 ||
			cached.vary != "Accept-Encoding" || cached.cors != "*" || len(cached.body) != 0 || unsupported.status != 406 ||
			allowed.status != 204 || allowed.cors != "*" || denied.status != 403 {
			t.Fatal("filtered HTTP transport changed", zipped, cached, unsupported, allowed, denied)
		}
	})
	t.Run("RangeAndCredentiallessCORS", func(t *testing.T) {
		for _, bad := range []string{"bytes=1-2,4-5", "bytes=999-", "garbage", "bytes=-0", "bytes=9-2", "bytes=999999999999999999999-", "bytes=0-999999999999999999999"} {
			r := httptest.NewRequest("GET", url+"basemap.pmtiles", nil)
			r.Header.Set("Range", bad)
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if w.Code != 416 || w.Header().Get("Content-Range") != "bytes */127" {
				t.Fatalf("bad range %q: %d", bad, w.Code)
			}
		}
		r := httptest.NewRequest("OPTIONS", url+"basemap.pmtiles", nil)
		r.Header.Set("Origin", "https://second.example")
		r.Header.Set("Access-Control-Request-Method", "GET")
		r.Header.Set("Access-Control-Request-Headers", "range,if-range")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 204 || w.Header().Get("Access-Control-Allow-Origin") != "*" || w.Header().Get("Access-Control-Allow-Credentials") != "" {
			t.Fatal("public CORS")
		}
		r.Header.Set("Access-Control-Request-Headers", "authorization")
		w = httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 403 {
			t.Fatal("unexpected credential preflight")
		}
	})
	t.Run("IndependentSecondOriginTransport", func(t *testing.T) {
		request := func(method, path string, headers map[string]string) *httptest.ResponseRecorder {
			r := httptest.NewRequest(method, path, nil)
			r.Header.Set("Origin", "https://client-two.example")
			for name, value := range headers {
				r.Header.Set(name, value)
			}
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if values := w.Header().Values("Access-Control-Allow-Origin"); len(values) != 1 || values[0] != "*" {
				t.Fatalf("%s %s returned CORS values %q", method, path, values)
			}
			if w.Header().Get("Access-Control-Allow-Credentials") != "" {
				t.Fatal("independent public client received credentialed CORS")
			}
			return w
		}

		metadata := request("GET", url+"schema.json", nil)
		if metadata.Code != 200 || metadata.Header().Get("Content-Type") != "application/json" || metadata.Header().Get("Cache-Control") != "public, max-age=31536000, immutable, no-transform" || !bytes.Equal(metadata.Body.Bytes(), schema) {
			t.Fatalf("second-origin metadata transport changed: %d %v", metadata.Code, metadata.Header())
		}
		etag := metadata.Header().Get("ETag")
		for _, validator := range []string{etag, "W/" + etag} {
			conditional := request("GET", url+"schema.json", map[string]string{"If-None-Match": validator})
			if conditional.Code != 304 || conditional.Body.Len() != 0 || conditional.Header().Get("ETag") != etag {
				t.Fatalf("validator %q did not produce an empty identity-preserving 304", validator)
			}
		}
		head := request("HEAD", url+"basemap.json", nil)
		if head.Code != 200 || head.Body.Len() != 0 || head.Header().Get("Content-Type") != "application/json" {
			t.Fatal("independent HEAD returned a body or wrong representation")
		}

		// The page reads basemap.json before the first tile, so it travels compressed like the tiles.
		for _, name := range []string{"basemap.json", "schema.json"} {
			plain, zipped := request("GET", url+name, nil), request("GET", url+name, map[string]string{"Accept-Encoding": "gzip"})
			if zipped.Code != 200 || zipped.Header().Get("Content-Encoding") != "gzip" || zipped.Header().Get("Content-Type") != "application/json" || zipped.Header().Get("Vary") != "Accept-Encoding" || zipped.Header().Get("ETag") == plain.Header().Get("ETag") {
				t.Fatalf("%s was not served as gzip JSON: %d %v", name, zipped.Code, zipped.Header())
			}
			zr, err := gzip.NewReader(bytes.NewReader(zipped.Body.Bytes()))
			if err != nil {
				t.Fatal(err)
			}
			if same, err := io.ReadAll(zr); err != nil || !bytes.Equal(same, plain.Body.Bytes()) || plain.Header().Get("Content-Encoding") != "" {
				t.Fatalf("%s differs between its encodings", name)
			}
		}
		if whole := request("GET", url+"basemap.pmtiles", map[string]string{"Accept-Encoding": "gzip"}); whole.Code != 200 || whole.Header().Get("Content-Encoding") != "" || !bytes.Equal(whole.Body.Bytes(), archive) {
			t.Fatal("the archive must never be encoded: byte ranges address the stored file")
		}

		compressed := request("GET", url+"tiles/0/0/0.mvt", map[string]string{"Accept-Encoding": "gzip"})
		if compressed.Code != 200 || compressed.Header().Get("Content-Type") != "application/vnd.mapbox-vector-tile" || compressed.Header().Get("Content-Encoding") != "gzip" || compressed.Header().Get("Vary") != "Accept-Encoding" {
			t.Fatal("encoded tile transport changed")
		}
		zr, err := gzip.NewReader(bytes.NewReader(compressed.Body.Bytes()))
		if err != nil {
			t.Fatal(err)
		}
		decoded, err := io.ReadAll(zr)
		if err != nil || zr.Close() != nil || !bytes.Equal(decoded, tile) {
			t.Fatal("encoded tile did not preserve exact bytes")
		}

		ranged := request("GET", url+"basemap.pmtiles", map[string]string{"Range": "bytes=8-19"})
		if ranged.Code != 206 || ranged.Header().Get("Content-Range") != "bytes 8-19/127" || ranged.Header().Get("Accept-Ranges") != "bytes" || ranged.Header().Get("Content-Type") != "application/vnd.pmtiles" || !bytes.Equal(ranged.Body.Bytes(), archive[8:20]) {
			t.Fatalf("single archive range changed: status=%d headers=%v bytes=%x", ranged.Code, ranged.Header(), ranged.Body.Bytes())
		}
	})
	t.Run("UpstreamRedirectDenied", func(t *testing.T) {
		redir := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { http.Redirect(w, r, "http://private.invalid", 302) }))
		defer redir.Close()
		h.client = &http.Client{CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
		h.martin = redir.URL
		if _, err := h.fetch(context.Background(), "/x"); err == nil {
			t.Fatal("redirect accepted")
		}
	})
}

// Requests carry no private cookies, credentials, forwarded host, or query to Martin.
func TestPublicLiveBoundary(t *testing.T) {
	var up *httptest.Server
	up = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.String() != "/public_fixture/0/0/0?revision=2" || r.Host != strings.TrimPrefix(up.URL, "http://") {
			t.Error("client selected the upstream address or query")
		}
		for _, header := range []string{"Cookie", "Authorization", "X-User-Id", "X-User-Roles", "X-Forwarded-Host", "X-Forwarded-For", "X-Forwarded-Proto", "Forwarded"} {
			if len(r.Header.Values(header)) != 0 {
				t.Errorf("client-selected %s reached the public upstream", header)
			}
		}
		_, _ = io.Copy(w, strings.NewReader("mvt"))
	}))
	defer up.Close()
	h := &Hosting{base: "", live: true, martin: up.URL, client: up.Client(), tiles: newTileGate(ActiveTiles, QueuedTiles, TileQueueWait, time.Now, slog.Default()), times: newTileTimes(time.Now, slog.Default()), failures: newTileFailures(time.Now, slog.Default())}
	r := httptest.NewRequest("GET", "/public/live/fixtures/2/0/0/0.mvt", nil)
	r.Host = "attacker.invalid"
	r.Header.Set("Cookie", "private=secret")
	r.Header.Set("Authorization", "Bearer secret")
	r.Header.Set("X-User-Id", "private-actor")
	r.Header.Set("X-User-Roles", "admin")
	r.Header.Set("X-Forwarded-Host", "attacker.invalid")
	r.Header.Set("X-Forwarded-For", "192.0.2.1")
	r.Header.Set("X-Forwarded-Proto", "http")
	r.Header.Set("Forwarded", "host=attacker.invalid;proto=http")
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 200 || w.Body.String() != "mvt" || w.Header().Get("Cache-Control") != "no-store" {
		t.Fatal("live response")
	}
	// A live tile is a Martin read too, so it passes the same admission: with every slot taken it is refused by name.
	h.tiles = newTileGate(1, 0, TileQueueWait, time.Now, slog.Default())
	held, _ := h.tiles.enter(context.Background(), "")
	defer held()
	w = httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest("GET", "/public/live/fixtures/2/0/0/0.mvt", nil))
	if w.Code != 503 || !strings.Contains(w.Body.String(), `"code":"TILE_BUSY"`) {
		t.Fatalf("live tile admitted past a full gate: %d %s", w.Code, w.Body.String())
	}
}
