package regionalmap

import (
	"bytes"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"strconv"
	"strings"
)

func (s *server) loadTiles() error {
	s.tiles = map[string][]byte{}
	s.assets = map[string][]byte{}
	s.assetFiles = map[string]any{}
	revision := s.componentHash("assets/")
	base := s.origin + s.base + "v1/sets/" + s.hash + "/tiles/"
	tilejson := base + "public/" + s.m.SourceSHA + "/basemap.json"
	assets := base + "assets/" + revision
	for n := range s.m.Files {
		if strings.HasPrefix(n, "tiles/") {
			raw, e := read(s.root, n, 2<<20)
			if e != nil {
				return e
			}
			s.tiles[strings.TrimPrefix(n, "tiles/")] = raw
		}
		if strings.HasPrefix(n, "assets/") {
			raw, e := read(s.root, n, 1<<20)
			if e != nil {
				return e
			}
			name := strings.TrimPrefix(n, "assets/")
			raw = bytes.ReplaceAll(raw, []byte("{{ASSETS}}"), []byte(assets))
			raw = bytes.ReplaceAll(raw, []byte("{{TILEJSON}}"), []byte(tilejson))
			s.assets[name] = raw
			s.assetFiles[name] = map[string]string{"sha256": digest.Hex(raw), "content_type": contentType(name)}
		}
	}
	if len(s.tiles) == 0 || len(s.assets) != 17 {
		return ErrInvalid
	}
	index, _ := json.Marshal(map[string]any{"version": 1, "revision": revision, "asset_url": assets, "tilejson": tilejson, "files": s.assetFiles})
	s.assets["release.json"] = index
	return nil
}
func contentType(n string) string {
	switch {
	case strings.HasSuffix(n, ".json"):
		return "application/json"
	case strings.HasSuffix(n, ".png"):
		return "image/png"
	case strings.HasSuffix(n, ".ttf"):
		return "font/ttf"
	case strings.HasSuffix(n, ".pbf"):
		return "application/x-protobuf"
	}
	return "text/plain; charset=utf-8"
}
func (s *server) tile(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" && r.Method != "HEAD" {
		issue(w, 405, "METHOD_NOT_ALLOWED")
		return
	}
	if r.URL.RawQuery != "" {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	base := s.origin + s.base + "v1/sets/" + s.hash + "/tiles/"
	revision := s.componentHash("assets/")
	prefix := "/assets/" + revision + "/"
	pub := "/public/" + s.m.SourceSHA + "/"
	if r.URL.Path == "/map.json" {
		httpapi.Reply(w, map[string]any{"version": 1, "bounds": append([]float64(nil), s.m.Bounds...), "assets": base + "assets/" + revision + "/release.json", "tilejson": base + "public/" + s.m.SourceSHA + "/basemap.json"})
		return
	}
	if r.URL.Path == pub+"basemap.json" {
		httpapi.Reply(w, map[string]any{"tilejson": "3.0.0", "name": "Bengaluru regional development map", "tiles": []string{base + "public/" + s.m.SourceSHA + "/{z}/{x}/{y}.pbf"}, "minzoom": 8, "maxzoom": 14, "bounds": s.m.Bounds, "promoteId": "feature_ref", "attribution": "© OpenStreetMap contributors · ODbL · Local development region"})
		return
	}
	var data []byte
	mime := ""
	if strings.HasPrefix(r.URL.Path, prefix) {
		name := strings.TrimPrefix(r.URL.Path, prefix)
		if strings.HasPrefix(name, "glyphs/") {
			parts := strings.Split(name, "/")
			if len(parts) == 3 && (parts[1] == "Noto Sans Regular" || parts[1] == "Noto Sans Regular,Noto Sans Kannada Regular,Noto Sans Devanagari Regular") {
				name = "glyphs/" + parts[2]
			}
		}
		data = s.assets[name]
		mime = contentType(name)
	} else if strings.HasPrefix(r.URL.Path, pub) {
		name := strings.TrimPrefix(r.URL.Path, pub)
		parts := strings.Split(strings.TrimSuffix(name, ".pbf"), "/")
		if len(parts) != 3 {
			http.NotFound(w, r)
			return
		}
		z, e := strconv.Atoi(parts[0])
		if e != nil || z < 8 || z > 14 {
			http.NotFound(w, r)
			return
		}
		for _, p := range parts[1:] {
			n, e := strconv.Atoi(p)
			if e != nil || n < 0 || n >= 1<<z || strconv.Itoa(n) != p {
				http.NotFound(w, r)
				return
			}
		}
		data = s.tiles[name]
		mime = "application/x-protobuf"
		if len(data) > 1 && data[0] == 31 && data[1] == 139 {
			w.Header().Set("Content-Encoding", "gzip")
		}
		if data == nil {
			w.WriteHeader(204)
			return
		}
	}
	if data == nil {
		http.NotFound(w, r)
		return
	}
	w.Header().Set("Content-Type", mime)
	_, _ = w.Write(data)
}
