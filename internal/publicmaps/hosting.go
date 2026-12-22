// Package publicmaps serves a bounded, verified public map snapshot. It has no
// identity, private-resource, source-admission or release-activation operation.
package publicmaps

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"mapsservice.local/maps/internal/mapsource"
	"mapsservice.local/maps/internal/platform/httpapi"
	"math"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"
)

const maxArchive = 8 << 20
const maxTile = 256 << 10
const maxSnapshot = 8 << 20

// An admitted national snapshot is never held in memory: only its sampled tiles are verified at startup, and every
// other tile is read from Martin per request. The MBTiles stores each tile gzip-compressed and Martin returns those
// stored bytes unchanged when asked for gzip, so a tile is passed through as stored and decoded only for a response
// that needs the decoded bytes. The largest decoded national tile measured was 7.5 MiB, so the limit, applied to both
// the stored and the decoded bytes, leaves headroom.
const maxNationalTile = 16 << 20
const maxNationalSamples = 64

var digestPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)
var basePattern = regexp.MustCompile(`^/(?:[A-Za-z0-9_-]+/)*$`)
var rangePattern = regexp.MustCompile(`^bytes=(?:[0-9]+-[0-9]*|-[0-9]+)$`)

type Tile struct {
	Z      int    `json:"z"`
	X      int    `json:"x"`
	Y      int    `json:"y"`
	SHA256 string `json:"sha256"`
}

// Manifest is source-engineering output. Hash of its exact bytes is the public
// revision. Every byte served is copied and verified before the listener opens.
type Manifest struct {
	Version            int             `json:"version"`
	Synthetic          bool            `json:"synthetic"`
	ProductionAdmitted bool            `json:"production_admitted"`
	ArchiveSHA256      string          `json:"archive_sha256"`
	MBTilesSHA256      string          `json:"mbtiles_sha256"`
	SourceSHA256       string          `json:"source_sha256,omitempty"`
	SchemaSHA256       string          `json:"schema_sha256"`
	TileJSON           json.RawMessage `json:"tilejson"`
	Tiles              []Tile          `json:"tiles"`
}

// Config names the snapshot directories. Directory and every retained
// directory are verified and served under their own immutable revision URLs;
// which revision a client should use is advertised by the edge from the active
// release (internal/releases PublicMap), never chosen here.
type Config struct {
	Directory           string   `json:"directory"`
	RetainedDirectories []string `json:"retained_directories,omitempty"`
	PublicURL           string   `json:"public_url"`
	MartinURL           string   `json:"martin_url"`
	LiveFixtures        bool     `json:"live_fixtures"`
}

// MaxRetained bounds the retained release snapshots one process verifies and holds.
const MaxRetained = 3

type blob struct {
	data              []byte
	contentType, etag string
}
type tileData struct{ identity, gzip blob }
type snapshot struct {
	static map[string]blob
	tiles  map[string]tileData
	// national marks the admitted real basemap: tiles are read from Martin per request, not held.
	national bool
}
type Hosting struct {
	base, revision, martin string
	snapshots              map[string]*snapshot
	client                 *http.Client
	live                   bool
	tiles                  *tileGate
	times                  *tileTimes
}

func hash(b []byte) string              { d := sha256.Sum256(b); return hex.EncodeToString(d[:]) }
func makeBlob(b []byte, ct string) blob { return blob{b, ct, `"` + hash(b) + `"`} }

func strict(raw []byte, target any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if err := d.Decode(target); err != nil {
		return err
	}
	if d.Decode(new(any)) != io.EOF {
		return errors.New("trailing JSON")
	}
	return nil
}

func readFile(dir, name string, limit int64) ([]byte, error) {
	p := filepath.Join(dir, name)
	info, err := os.Lstat(p)
	if err != nil || !info.Mode().IsRegular() || info.Size() > limit {
		return nil, errors.New("snapshot file unavailable")
	}
	f, err := os.Open(p)
	if err != nil {
		return nil, errors.New("snapshot file unavailable")
	}
	defer f.Close()
	b, err := io.ReadAll(io.LimitReader(f, limit+1))
	if err != nil || int64(len(b)) > limit {
		return nil, errors.New("snapshot file limit")
	}
	return b, nil
}

func New(ctx context.Context, c Config) (*Hosting, error) {
	public, err := url.Parse(c.PublicURL)
	if err != nil || public.Host == "" || (public.Scheme != "https" && public.Scheme != "http") || public.User != nil || public.RawQuery != "" || public.Fragment != "" || !basePattern.MatchString(public.Path) {
		return nil, errors.New("invalid public URL")
	}
	upstream, err := url.Parse(c.MartinURL)
	if err != nil || upstream.Host == "" || (upstream.Scheme != "http" && upstream.Scheme != "https") || upstream.User != nil || upstream.Path != "" || upstream.RawQuery != "" || upstream.Fragment != "" {
		return nil, errors.New("invalid Martin URL")
	}
	if len(c.RetainedDirectories) > MaxRetained {
		return nil, errors.New("too many retained snapshots")
	}
	h := &Hosting{base: strings.TrimSuffix(public.Path, "/"), martin: c.MartinURL, live: c.LiveFixtures, snapshots: map[string]*snapshot{}, client: &http.Client{Timeout: 4 * time.Second, Transport: &http.Transport{DisableCompression: true, MaxConnsPerHost: ActiveTiles, MaxIdleConnsPerHost: 8, IdleConnTimeout: 30 * time.Second, ResponseHeaderTimeout: 3 * time.Second}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }},
		tiles: newTileGate(ActiveTiles, QueuedTiles, TileQueueWait, time.Now, slog.Default())}
	defer h.client.CloseIdleConnections()
	for i, directory := range append([]string{c.Directory}, c.RetainedDirectories...) {
		revision, s, err := h.load(ctx, c.PublicURL, directory)
		if err != nil {
			return nil, err
		}
		if _, exists := h.snapshots[revision]; exists {
			return nil, errors.New("duplicate snapshot revision")
		}
		h.snapshots[revision] = s
		if i == 0 {
			h.revision = revision
		}
	}
	// Set after the snapshots load, so the startup read of a tile is in no window.
	h.times = newTileTimes(time.Now, slog.Default())
	return h, nil
}

// load verifies one snapshot directory and returns its revision: the SHA-256 of
// its exact manifest bytes. Every byte served is copied and checked here.
func (h *Hosting) load(ctx context.Context, publicURL, directory string) (string, *snapshot, error) {
	dir, err := filepath.EvalSymlinks(directory)
	if err != nil || dir != filepath.Clean(directory) || !filepath.IsAbs(dir) {
		return "", nil, errors.New("invalid snapshot directory")
	}
	raw, err := readFile(dir, "manifest.json", 256<<10)
	if err != nil {
		return "", nil, err
	}
	var m Manifest
	if strict(raw, &m) != nil || m.Version != 1 || !digestPattern.MatchString(m.ArchiveSHA256) || !digestPattern.MatchString(m.MBTilesSHA256) || !digestPattern.MatchString(m.SchemaSHA256) || len(m.Tiles) == 0 || len(m.Tiles) > 256 {
		return "", nil, errors.New("invalid bounded manifest")
	}
	national, admitted := mapsource.Admit(m.Synthetic, m.ProductionAdmitted, m.SourceSHA256)
	if !admitted || national && len(m.Tiles) > maxNationalSamples {
		return "", nil, errors.New("manifest not admitted")
	}
	// The synthetic fixture ships its tiny PMTiles archive. The national basemap is served from Martin's MBTiles
	// only: its archive_sha256 is that of basemap.mbtiles (verified by the build's receipt, not re-read here), and
	// there is no PMTiles file to range-serve.
	var archive []byte
	if !national {
		var err error
		archive, err = readFile(dir, "basemap.pmtiles", maxArchive)
		if err != nil || len(archive) < 127 || string(archive[:8]) != "PMTiles\x03" || hash(archive) != m.ArchiveSHA256 {
			return "", nil, errors.New("archive integrity failed")
		}
	}
	schema, err := readFile(dir, "schema.json", 64<<10)
	if err != nil || hash(schema) != m.SchemaSHA256 || !json.Valid(schema) {
		return "", nil, errors.New("schema integrity failed")
	}
	var tj map[string]any
	if json.Unmarshal(m.TileJSON, &tj) != nil || tj["minzoom"] != float64(0) || tj["maxzoom"] != float64(14) {
		return "", nil, errors.New("invalid TileJSON")
	}
	// Reconstruct public metadata; upstream URLs, query parameters, catalogue
	// fields and connection details never enter public responses.
	tilejson := map[string]any{"tilejson": "3.0.0", "scheme": "xyz", "minzoom": 0, "maxzoom": 14, "name": "Tiny synthetic basemap", "attribution": "MapsService self-authored synthetic fixture; no actual India coverage", "promoteId": "feature_ref"}
	if national {
		tilejson["name"], tilejson["attribution"] = "India OpenStreetMap basemap", mapsource.Attribution
	}
	var metadata struct {
		Bounds []float64 `json:"bounds"`
		Layers []struct {
			ID      string            `json:"id"`
			Fields  map[string]string `json:"fields"`
			MinZoom int               `json:"minzoom"`
			MaxZoom int               `json:"maxzoom"`
		} `json:"vector_layers"`
	}
	var contract struct {
		Required map[string]string `json:"common_required"`
		Optional map[string]string `json:"common_optional"`
		Layers   map[string]struct {
			Optional map[string]string `json:"optional"`
		} `json:"layers"`
	}
	if json.Unmarshal(m.TileJSON, &metadata) != nil || json.Unmarshal(schema, &contract) != nil || len(metadata.Bounds) != 4 || len(metadata.Layers) != len(contract.Layers) || len(contract.Layers) != 7 {
		return "", nil, errors.New("schema/metadata agreement failed")
	}
	for i, n := range metadata.Bounds {
		bound := 180.0
		if i%2 == 1 {
			bound = 90
		}
		if math.IsNaN(n) || math.IsInf(n, 0) || math.Abs(n) > bound {
			return "", nil, errors.New("invalid bounds")
		}
	}
	if metadata.Bounds[0] >= metadata.Bounds[2] || metadata.Bounds[1] >= metadata.Bounds[3] {
		return "", nil, errors.New("invalid bounds order")
	}
	seen := map[string]bool{}
	for _, l := range metadata.Layers {
		definition, ok := contract.Layers[l.ID]
		if !ok || seen[l.ID] || l.MinZoom < 0 || l.MaxZoom > 14 || l.MinZoom > l.MaxZoom {
			return "", nil, errors.New("invalid source layer")
		}
		seen[l.ID] = true
		for name, kind := range l.Fields {
			if kind != "String" || (contract.Required[name] != "string" && contract.Optional[name] != "string" && definition.Optional[name] != "string") {
				return "", nil, errors.New("unknown public property")
			}
		}
		for name := range contract.Required {
			if l.Fields[name] != "String" {
				return "", nil, errors.New("missing public identity")
			}
		}
	}
	tilejson["bounds"] = metadata.Bounds
	tilejson["vector_layers"] = metadata.Layers
	revision := hash(raw)
	urls := strings.TrimSuffix(publicURL, "/") + "/public/" + revision
	tilejson["tiles"] = []string{urls + "/tiles/{z}/{x}/{y}.mvt"}
	tjbytes, _ := json.Marshal(tilejson)
	s := &snapshot{static: map[string]blob{"basemap.json": makeBlob(tjbytes, "application/json"), "schema.json": makeBlob(schema, "application/json")}, tiles: map[string]tileData{}, national: national}
	if !national {
		s.static["basemap.pmtiles"] = makeBlob(archive, "application/vnd.pmtiles")
	}
	total := 0
	for _, tile := range m.Tiles {
		key, ok := address(strconv.Itoa(tile.Z), strconv.Itoa(tile.X), strconv.Itoa(tile.Y))
		if !ok || !digestPattern.MatchString(tile.SHA256) {
			return "", nil, errors.New("invalid tile address/hash")
		}
		if _, exists := s.tiles[key]; exists {
			return "", nil, errors.New("duplicate tile")
		}
		if national {
			body, _, err := h.fetchTile(ctx, "/basemap/"+key, maxNationalTile, "identity")
			if err != nil || hash(body) != tile.SHA256 {
				return "", nil, errors.New("Martin tile integrity failed")
			}
			s.tiles[key] = tileData{} // sampled, not held
			continue
		}
		body, err := h.fetch(ctx, "/basemap/"+key)
		if err != nil || hash(body) != tile.SHA256 {
			return "", nil, errors.New("Martin tile integrity failed")
		}
		total += len(body)
		if total > maxSnapshot {
			return "", nil, errors.New("snapshot budget exceeded")
		}
		s.tiles[key] = representations(body)
	}
	return revision, s, nil
}

func representations(body []byte) tileData {
	var zipped bytes.Buffer
	w, _ := gzip.NewWriterLevel(&zipped, gzip.BestSpeed)
	_, _ = w.Write(body)
	_ = w.Close()
	return tileData{makeBlob(body, "application/vnd.mapbox-vector-tile"), makeBlob(zipped.Bytes(), "application/vnd.mapbox-vector-tile")}
}

// Revision is the revision of Config.Directory; Revisions lists every served one.
func (h *Hosting) Revision() string { return h.revision }
func (h *Hosting) Revisions() []string {
	out := make([]string, 0, len(h.snapshots))
	for revision := range h.snapshots {
		out = append(out, revision)
	}
	sort.Strings(out)
	return out
}

func address(z, x, y string) (string, bool) {
	values := []string{z, x, y}
	ints := make([]int, 3)
	for i, s := range values {
		n, e := strconv.Atoi(s)
		if e != nil || n < 0 || strconv.Itoa(n) != s {
			return "", false
		}
		ints[i] = n
	}
	if ints[0] > 14 || ints[1] >= 1<<ints[0] || ints[2] >= 1<<ints[0] {
		return "", false
	}
	return strings.Join(values, "/"), true
}

func (h *Hosting) fetch(ctx context.Context, path string) ([]byte, error) {
	body, _, err := h.fetchTile(ctx, path, maxTile, "identity")
	return body, err
}

// fetchTile returns a tile in the encoding asked for ("identity" or "gzip") and Martin's status (200, or 204 for a
// tile that does not exist). A 200 in any other encoding is refused, never re-encoded here.
func (h *Hosting) fetchTile(ctx context.Context, path string, limit int64, encoding string) ([]byte, int, error) {
	r, err := http.NewRequestWithContext(ctx, "GET", h.martin+path, nil)
	if err != nil {
		return nil, 0, err
	}
	r.Header.Set("Accept-Encoding", encoding)
	if h.times != nil {
		read := h.times.now()
		defer func() { h.times.upstream.add(h.times.now().Sub(read)) }()
	}
	res, err := h.client.Do(r)
	if err != nil {
		return nil, 0, errors.New("tile service unavailable")
	}
	defer res.Body.Close()
	want := encoding
	if encoding == "identity" || res.StatusCode == 204 {
		want = ""
	}
	if (res.StatusCode != 200 && res.StatusCode != 204) || res.Header.Get("Content-Encoding") != want {
		return nil, 0, errors.New("unexpected tile response")
	}
	b, err := io.ReadAll(io.LimitReader(res.Body, limit+1))
	if err != nil || int64(len(b)) > limit {
		return nil, 0, errors.New("tile response exceeds budget")
	}
	return b, res.StatusCode, nil
}

// nationalTile reads one national tile from Martin as stored (gzip) and serves those bytes as the gzip
// representation. It decodes them only when decode is set: a filtered tile, or a client that does not accept gzip.
func (h *Hosting) nationalTile(ctx context.Context, key string, decode bool) (tileData, bool, error) {
	stored, status, err := h.fetchTile(ctx, "/basemap/"+key, maxNationalTile, "gzip")
	if err != nil {
		return tileData{}, false, err
	}
	if status == 204 || len(stored) == 0 {
		return tileData{}, true, nil
	}
	// A gzip member is at least 18 bytes and starts with 1f 8b; checking that costs nothing per tile, unlike decoding.
	if len(stored) < 18 || stored[0] != 0x1f || stored[1] != 0x8b {
		return tileData{}, false, errors.New("stored tile is not gzip")
	}
	const mvt = "application/vnd.mapbox-vector-tile"
	if !decode {
		return tileData{gzip: makeBlob(stored, mvt)}, false, nil
	}
	zr, err := gzip.NewReader(bytes.NewReader(stored))
	if err != nil {
		return tileData{}, false, errors.New("stored tile is not gzip")
	}
	data, err := io.ReadAll(io.LimitReader(zr, maxNationalTile+1))
	if err != nil || len(data) > maxNationalTile {
		return tileData{}, false, errors.New("stored tile is not gzip within budget")
	}
	return tileData{makeBlob(data, mvt), makeBlob(stored, mvt)}, false, nil
}

func fail(w http.ResponseWriter, status int) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	w.WriteHeader(status)
	_, _ = w.Write([]byte(http.StatusText(status) + "\n"))
}

func (h *Hosting) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("X-Content-Type-Options", "nosniff")
	prefix := h.base + "/public/"
	if r.URL.RawPath != "" || len(r.URL.Path) > 256 || !strings.HasPrefix(r.URL.Path, prefix) {
		fail(w, 404)
		return
	}
	path := strings.TrimPrefix(r.URL.Path, prefix)
	revision, name, _ := strings.Cut(path, "/")
	s, immutable := h.snapshots[revision]
	live := h.live && strings.HasPrefix(path, "live/fixtures/")
	if !immutable && !live {
		fail(w, 404)
		return
	}
	if r.Method != "GET" && r.Method != "HEAD" && r.Method != "OPTIONS" {
		w.Header().Set("Allow", "GET, HEAD, OPTIONS")
		fail(w, 405)
		return
	}
	var b blob
	var tiles tileData
	var gzipAllowed, archive, empty bool
	var cacheKey, layers string
	if immutable {
		if item, ok := s.static[name]; ok {
			if r.URL.RawQuery != "" {
				fail(w, 404)
				return
			}
			b = item
			archive = name == "basemap.pmtiles"
		} else {
			parts := strings.Split(name, "/")
			if len(parts) != 4 || !strings.HasSuffix(parts[3], ".mvt") {
				fail(w, 404)
				return
			}
			switch parts[0] {
			case "tiles":
				if r.URL.RawQuery != "" {
					fail(w, 404)
					return
				}
			case "filtered":
				var err error
				layers, err = parseAllowedLayers(r.URL.RawQuery)
				if err != nil {
					fail(w, 400)
					return
				}
			default:
				fail(w, 404)
				return
			}
			key, ok := address(parts[1], parts[2], strings.TrimSuffix(parts[3], ".mvt"))
			if !ok {
				fail(w, 404)
				return
			}
			if s.national {
				if r.Method != "OPTIONS" {
					arrived := h.times.arrived()
					release, refused := h.tiles.enter(r.Context(), r.Header.Get("X-Request-ID"))
					if release == nil {
						if refused != causeCancelled {
							tileBusy(w, r.Header.Get("X-Request-ID"))
						}
						return
					}
					defer release()
					defer h.times.answered(arrived)
					decode := layers != "" || encodingQuality(r.Header.Get("Accept-Encoding"), "gzip") <= 0
					var err error
					if tiles, empty, err = h.nationalTile(r.Context(), key, decode); err != nil {
						fail(w, 503)
						return
					}
				}
			} else {
				// The manifest lists every tile of the archive, so an address it lacks holds nothing: an empty tile, as on the national path.
				tiles, ok = s.tiles[key]
				empty = !ok
			}
			gzipAllowed = true
			if layers != "" {
				cacheKey = revision + ":" + key + ":" + layers
			}
		}
	} else {
		if r.URL.RawQuery != "" {
			fail(w, 404)
			return
		}
		parts := strings.Split(strings.TrimPrefix(path, "live/fixtures/"), "/")
		if len(parts) != 4 || !strings.HasSuffix(parts[3], ".mvt") {
			fail(w, 404)
			return
		}
		rev, err := strconv.ParseInt(parts[0], 10, 32)
		if err != nil || rev < 1 || strconv.FormatInt(rev, 10) != parts[0] {
			fail(w, 404)
			return
		}
		key, ok := address(parts[1], parts[2], strings.TrimSuffix(parts[3], ".mvt"))
		if !ok {
			fail(w, 404)
			return
		}
		if r.Method != "OPTIONS" {
			arrived := h.times.arrived()
			release, refused := h.tiles.enter(r.Context(), r.Header.Get("X-Request-ID"))
			if release == nil {
				if refused != causeCancelled {
					tileBusy(w, r.Header.Get("X-Request-ID"))
				}
				return
			}
			defer release()
			defer h.times.answered(arrived)
			body, err := h.fetch(r.Context(), "/public_fixture/"+key+"?revision="+parts[0])
			if err != nil {
				fail(w, 503)
				return
			}
			b = makeBlob(body, "application/vnd.mapbox-vector-tile")
		}
	}
	w.Header().Set("Access-Control-Allow-Origin", "*")
	exposed := "ETag, Content-Range, Accept-Ranges, Content-Encoding"
	if cacheKey != "" {
		exposed += ", X-Maps-Cache-Key"
	}
	w.Header().Set("Access-Control-Expose-Headers", exposed)
	if r.Method == "OPTIONS" {
		method := r.Header.Get("Access-Control-Request-Method")
		if method != "GET" && method != "HEAD" {
			fail(w, 405)
			return
		}
		for _, s := range strings.Split(r.Header.Get("Access-Control-Request-Headers"), ",") {
			switch strings.ToLower(strings.TrimSpace(s)) {
			case "", "range", "if-none-match", "if-range":
			default:
				fail(w, 403)
				return
			}
		}
		w.Header().Set("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "Range, If-None-Match, If-Range")
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(204)
		return
	}
	if empty {
		w.Header().Set("Cache-Control", "public, max-age=31536000, immutable, no-transform")
		w.WriteHeader(204)
		return
	}
	if layers != "" {
		started := time.Now()
		data, err := filterMVT(tiles.identity.data, layers)
		if err != nil {
			httpapi.DependencyFailure(r.Context(), httpapi.PublicTileFilter, started, err)
			fail(w, 500)
			return
		}
		tiles = representations(data)
		for _, item := range []*blob{&tiles.identity, &tiles.gzip} {
			item.etag = `"` + hash([]byte(cacheKey+"\n"+item.etag)) + `"`
		}
	}
	enc := "identity"
	if gzipAllowed {
		b = tiles.identity
		w.Header().Set("Vary", "Accept-Encoding")
		if encodingQuality(r.Header.Get("Accept-Encoding"), "gzip") > 0 {
			enc = "gzip"
			b = tiles.gzip
			w.Header().Set("Content-Encoding", "gzip")
		}
	}
	if encodingQuality(r.Header.Get("Accept-Encoding"), enc) <= 0 {
		w.Header().Del("Content-Encoding")
		fail(w, 406)
		return
	}
	w.Header().Set("Content-Type", b.contentType)
	if live {
		w.Header().Set("Cache-Control", "no-store")
	} else if cacheKey != "" {
		w.Header().Set("X-Maps-Cache-Key", cacheKey)
		w.Header().Set("Cache-Control", "public, max-age=86400, no-transform")
	} else {
		w.Header().Set("Cache-Control", "public, max-age=31536000, immutable, no-transform")
	}
	w.Header().Set("ETag", b.etag)
	if matchETag(r.Header.Get("If-None-Match"), b.etag) {
		w.WriteHeader(304)
		return
	}
	if archive {
		// Adopt one range only; malformed, unsatisfiable and multipart ranges
		// return 416. Never transparently encode archive bytes.
		ranges := r.Header.Values("Range")
		value := r.Header.Get("Range")
		invalid := value != "" && (!rangePattern.MatchString(value) || strings.TrimPrefix(value, "bytes=") == "-0")
		if strings.HasPrefix(value, "bytes=-") {
			n, e := strconv.ParseInt(strings.TrimPrefix(value, "bytes=-"), 10, 64)
			invalid = invalid || e != nil || n <= 0
		} else if strings.HasPrefix(value, "bytes=") && rangePattern.MatchString(value) {
			parts := strings.Split(strings.TrimPrefix(value, "bytes="), "-")
			start, e := strconv.ParseInt(parts[0], 10, 64)
			invalid = invalid || e != nil || start >= int64(len(b.data))
			if parts[1] != "" {
				end, e := strconv.ParseInt(parts[1], 10, 64)
				invalid = invalid || e != nil || end < start
			}
		}
		if len(ranges) > 1 || invalid {
			w.Header().Set("Content-Range", fmt.Sprintf("bytes */%d", len(b.data)))
			fail(w, 416)
			return
		}
		http.ServeContent(w, r, "basemap.pmtiles", time.Time{}, bytes.NewReader(b.data))
		return
	}
	w.Header().Set("Content-Length", strconv.Itoa(len(b.data)))
	w.WriteHeader(200)
	if r.Method != "HEAD" {
		_, _ = w.Write(b.data)
	}
}

func matchETag(header, etag string) bool {
	for _, s := range strings.Split(header, ",") {
		s = strings.TrimSpace(s)
		if s == "*" || strings.TrimPrefix(s, "W/") == etag {
			return true
		}
	}
	return false
}

func encodingQuality(header, encoding string) float64 {
	if header == "" {
		if encoding == "identity" {
			return 1
		}
		return 0
	}
	wild := -1.0
	for _, item := range strings.Split(header, ",") {
		p := strings.Split(item, ";")
		name := strings.ToLower(strings.TrimSpace(p[0]))
		q := 1.0
		if len(p) > 1 {
			v := strings.TrimSpace(p[1])
			if !strings.HasPrefix(v, "q=") {
				q = 0
			} else {
				f, e := strconv.ParseFloat(strings.TrimPrefix(v, "q="), 64)
				if e != nil || math.IsNaN(f) || math.IsInf(f, 0) || f < 0 || f > 1 {
					q = 0
				} else {
					q = f
				}
			}
		}
		if name == encoding {
			return q
		}
		if name == "*" {
			wild = q
		}
	}
	if encoding == "identity" {
		if wild == 0 {
			return 0
		}
		return 1
	}
	if wild >= 0 {
		return wild
	}
	return 0
}
