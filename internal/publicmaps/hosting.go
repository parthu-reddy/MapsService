// Package publicmaps serves a bounded, verified public map snapshot. It has no
// identity, private-resource, source-admission or release-activation operation.
package publicmaps

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"mapsservice.local/maps/internal/mapsource"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/strictjson"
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

const mvt = "application/vnd.mapbox-vector-tile"

// MaxRetained bounds the retained release snapshots one process verifies and holds.
const MaxRetained = 3

type blob struct {
	data              []byte
	contentType, etag string
}

// tileData is one response in the two encodings it is served in. Only basemap.pmtiles has no gzip form.
type tileData struct{ identity, gzip blob }
type snapshot struct {
	static map[string]tileData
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
	failures               *tileFailures
}

func makeBlob(b []byte, ct string) blob { return blob{b, ct, `"` + digest.Hex(b) + `"`} }

func strict(raw []byte, target any) error {
	return strictjson.Decode(raw, target, strictjson.Rules{Bytes: len(raw), Depth: 32}) // its caller has checked the length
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
		tiles:    newTileGate(ActiveTiles, QueuedTiles, TileQueueWait, time.Now, slog.Default()),
		failures: newTileFailures(time.Now, slog.Default())}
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
	m, national, err := readManifest(raw)
	if err != nil {
		return "", nil, err
	}
	s := &snapshot{static: map[string]tileData{}, tiles: map[string]tileData{}, national: national}
	// The synthetic fixture ships its tiny PMTiles archive. The national basemap is served from Martin's MBTiles
	// only: its archive_sha256 is that of basemap.mbtiles (verified by the build's receipt, not re-read here), and
	// there is no PMTiles file to range-serve.
	if !national {
		archive, err := readFile(dir, "basemap.pmtiles", maxArchive)
		if err != nil || len(archive) < 127 || string(archive[:8]) != "PMTiles\x03" || digest.Hex(archive) != m.ArchiveSHA256 {
			return "", nil, errors.New("archive integrity failed")
		}
		s.static["basemap.pmtiles"] = tileData{identity: makeBlob(archive, "application/vnd.pmtiles")}
	}
	schema, err := readFile(dir, "schema.json", 64<<10)
	if err != nil || digest.Hex(schema) != m.SchemaSHA256 || !json.Valid(schema) {
		return "", nil, errors.New("schema integrity failed")
	}
	revision := digest.Hex(raw)
	description, err := describe(m.TileJSON, schema, national, strings.TrimSuffix(publicURL, "/")+"/public/"+revision)
	if err != nil {
		return "", nil, err
	}
	s.static["basemap.json"] = representations(description, "application/json")
	s.static["schema.json"] = representations(schema, "application/json")
	if err := h.loadTiles(ctx, s, m.Tiles); err != nil {
		return "", nil, err
	}
	return revision, s, nil
}

// readManifest reads an admitted manifest, and says whether it is the national one.
func readManifest(raw []byte) (m Manifest, national bool, err error) {
	if strict(raw, &m) != nil || m.Version != 1 || !digestPattern.MatchString(m.ArchiveSHA256) || !digestPattern.MatchString(m.MBTilesSHA256) || !digestPattern.MatchString(m.SchemaSHA256) || len(m.Tiles) == 0 || len(m.Tiles) > 256 {
		return m, false, errors.New("invalid bounded manifest")
	}
	national, admitted := mapsource.Admit(m.Synthetic, m.ProductionAdmitted, m.SourceSHA256)
	if !admitted || national && len(m.Tiles) > maxNationalSamples {
		return m, false, errors.New("manifest not admitted")
	}
	return m, national, nil
}

// layer is one layer of the TileJSON of the build.
type layer struct {
	ID      string            `json:"id"`
	Fields  map[string]string `json:"fields"`
	MinZoom int               `json:"minzoom"`
	MaxZoom int               `json:"maxzoom"`
}

// layerContract is the schema: the properties that the layers may carry.
type layerContract struct {
	Required map[string]string `json:"common_required"`
	Optional map[string]string `json:"common_optional"`
	Layers   map[string]struct {
		Optional map[string]string `json:"optional"`
	} `json:"layers"`
}

// describe reconstructs the public TileJSON; upstream URLs, query parameters, catalogue fields and connection
// details never enter public responses.
func describe(raw json.RawMessage, schema []byte, national bool, address string) ([]byte, error) {
	var given map[string]any
	if json.Unmarshal(raw, &given) != nil || given["minzoom"] != float64(0) || given["maxzoom"] != float64(14) {
		return nil, errors.New("invalid TileJSON")
	}
	var metadata struct {
		Bounds []float64 `json:"bounds"`
		Layers []layer   `json:"vector_layers"`
	}
	var contract layerContract
	if json.Unmarshal(raw, &metadata) != nil || json.Unmarshal(schema, &contract) != nil || len(metadata.Bounds) != 4 || len(metadata.Layers) != len(contract.Layers) || len(contract.Layers) != 7 {
		return nil, errors.New("schema/metadata agreement failed")
	}
	if err := checkBounds(metadata.Bounds); err != nil {
		return nil, err
	}
	if err := contract.check(metadata.Layers); err != nil {
		return nil, err
	}
	name, attribution := "Tiny synthetic basemap", "MapsService self-authored synthetic fixture; no actual India coverage"
	if national {
		name, attribution = "India OpenStreetMap basemap", mapsource.Attribution
	}
	return json.Marshal(map[string]any{"tilejson": "3.0.0", "scheme": "xyz", "minzoom": 0, "maxzoom": 14, "name": name, "attribution": attribution, "promoteId": "feature_ref",
		"bounds": metadata.Bounds, "vector_layers": metadata.Layers, "tiles": []string{address + "/tiles/{z}/{x}/{y}.mvt"}})
}

// checkBounds wants west, south, east, north. JSON holds no NaN and no infinity.
func checkBounds(bounds []float64) error {
	for i, n := range bounds {
		if math.Abs(n) > [2]float64{180, 90}[i%2] {
			return errors.New("invalid bounds")
		}
	}
	if bounds[0] >= bounds[2] || bounds[1] >= bounds[3] {
		return errors.New("invalid bounds order")
	}
	return nil
}

// check wants every layer of the contract once, with its required properties and no unknown one.
func (contract layerContract) check(layers []layer) error {
	seen := map[string]bool{}
	for _, l := range layers {
		definition, ok := contract.Layers[l.ID]
		if !ok || seen[l.ID] || l.MinZoom < 0 || l.MaxZoom > 14 || l.MinZoom > l.MaxZoom {
			return errors.New("invalid source layer")
		}
		seen[l.ID] = true
		for name, kind := range l.Fields {
			if kind != "String" || (contract.Required[name] != "string" && contract.Optional[name] != "string" && definition.Optional[name] != "string") {
				return errors.New("unknown public property")
			}
		}
		for name := range contract.Required {
			if l.Fields[name] != "String" {
				return errors.New("missing public identity")
			}
		}
	}
	return nil
}

// loadTiles reads every tile of the manifest from Martin once. The national ones are samples: checked, not held.
func (h *Hosting) loadTiles(ctx context.Context, s *snapshot, tiles []Tile) error {
	total := 0
	for _, tile := range tiles {
		key, ok := address(strconv.Itoa(tile.Z), strconv.Itoa(tile.X), strconv.Itoa(tile.Y))
		if !ok || !digestPattern.MatchString(tile.SHA256) {
			return errors.New("invalid tile address/hash")
		}
		if _, exists := s.tiles[key]; exists {
			return errors.New("duplicate tile")
		}
		body, err := h.manifestTile(ctx, key, s.national)
		if err != nil || digest.Hex(body) != tile.SHA256 {
			return errors.New("Martin tile integrity failed")
		}
		if s.national {
			s.tiles[key] = tileData{}
			continue
		}
		if total += len(body); total > maxSnapshot {
			return errors.New("snapshot budget exceeded")
		}
		s.tiles[key] = representations(body, mvt)
	}
	return nil
}

func (h *Hosting) manifestTile(ctx context.Context, key string, national bool) ([]byte, error) {
	if !national {
		return h.fetch(ctx, "/basemap/"+key)
	}
	body, _, err := h.fetchTile(ctx, "/basemap/"+key, maxNationalTile, "identity")
	return body, err
}

func representations(body []byte, contentType string) tileData {
	var zipped bytes.Buffer
	w, _ := gzip.NewWriterLevel(&zipped, gzip.BestSpeed)
	_, _ = w.Write(body)
	_ = w.Close()
	return tileData{makeBlob(body, contentType), makeBlob(zipped.Bytes(), contentType)}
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
// tile that does not exist). A 200 in any other encoding is refused, never re-encoded here. So is a 200 with no bytes:
// Martin answers 204 for every empty tile. A failure is a tileCause.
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
		return nil, 0, timedOut(err, causeMartinUnreachable)
	}
	defer res.Body.Close()
	want := encoding
	if encoding == "identity" || res.StatusCode == 204 {
		want = ""
	}
	if res.StatusCode != 200 && res.StatusCode != 204 {
		return nil, 0, causeMartinStatus
	}
	if res.Header.Get("Content-Encoding") != want {
		return nil, 0, causeUnexpectedEncoding
	}
	b, err := io.ReadAll(io.LimitReader(res.Body, limit+1))
	if err != nil {
		return nil, 0, timedOut(err, causeReadFailed)
	}
	if int64(len(b)) > limit {
		return nil, 0, causeTooLarge
	}
	if res.StatusCode == 200 && len(b) == 0 {
		return nil, 0, causeEmptyAnswer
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
	if status == 204 {
		return tileData{}, true, nil
	}
	// A gzip member is at least 18 bytes and starts with 1f 8b; checking that costs nothing per tile, unlike decoding.
	if len(stored) < 18 || stored[0] != 0x1f || stored[1] != 0x8b {
		return tileData{}, false, causeNotGzip
	}
	if !decode {
		return tileData{gzip: makeBlob(stored, mvt)}, false, nil
	}
	zr, err := gzip.NewReader(bytes.NewReader(stored))
	if err != nil {
		return tileData{}, false, causeNotGzip
	}
	data, err := io.ReadAll(io.LimitReader(zr, maxNationalTile+1))
	if err != nil {
		return tileData{}, false, causeNotGzip
	}
	if len(data) > maxNationalTile {
		return tileData{}, false, causeTooLarge
	}
	return tileData{makeBlob(data, mvt), makeBlob(stored, mvt)}, false, nil
}

func fail(w http.ResponseWriter, status int) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	w.WriteHeader(status)
	_, _ = w.Write([]byte(http.StatusText(status) + "\n"))
}

// target is what a public address names. read and filter then bring its body.
type target struct {
	blob              // the PMTiles archive: one identity body, served in ranges
	tiles    tileData // a body with a compressed copy
	archive  bool
	live     bool // a tile of the synthetic fixtures, never cached
	upstream bool // the tile server has the body: read it under admission
	empty    bool // a valid address that holds nothing
	key      string
	layers   string // the layers that a filtered tile keeps
	cacheKey string
	fixture  string // the revision of a live tile
}

func (h *Hosting) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("X-Content-Type-Options", "nosniff")
	at, refused := h.resolve(r)
	switch refused {
	case 0:
	case 400:
		fail(w, 400)
		return
	case 405:
		w.Header().Set("Allow", "GET, HEAD, OPTIONS")
		fail(w, 405)
		return
	default:
		fail(w, 404)
		return
	}
	if at.upstream && r.Method != "OPTIONS" {
		id := r.Header.Get("X-Request-ID")
		arrived := h.times.arrived()
		release, cause := h.tiles.enter(r.Context(), id)
		if release == nil {
			if cause != causeCancelled {
				tileBusy(w, id)
			}
			return
		}
		// The place is held until the answer is written.
		defer release()
		defer h.times.answered(arrived)
		started := h.failures.now()
		err := h.read(r, &at)
		h.failures.observe(r.Context(), err, started, id)
		if err != nil {
			fail(w, 503)
			return
		}
	}
	w.Header().Set("Access-Control-Allow-Origin", "*")
	exposed := "ETag, Content-Range, Accept-Ranges, Content-Encoding"
	if at.cacheKey != "" {
		exposed += ", X-Maps-Cache-Key"
	}
	w.Header().Set("Access-Control-Expose-Headers", exposed)
	switch {
	case r.Method == "OPTIONS":
		preflight(w, r)
	case at.empty:
		w.Header().Set("Cache-Control", immutable)
		w.WriteHeader(204)
	default:
		at.answer(w, r)
	}
}

const immutable = "public, max-age=31536000, immutable, no-transform"

// resolve reads the address, or gives the status that refuses it. An unknown revision is refused before the method.
func (h *Hosting) resolve(r *http.Request) (target, int) {
	path, ok := strings.CutPrefix(r.URL.Path, h.base+"/public/")
	if !ok || r.URL.RawPath != "" || len(r.URL.Path) > 256 {
		return target{}, 404
	}
	revision, name, _ := strings.Cut(path, "/")
	s, known := h.snapshots[revision]
	fixture, live := strings.CutPrefix(path, "live/fixtures/")
	live = live && h.live
	if !known && !live {
		return target{}, 404
	}
	if r.Method != "GET" && r.Method != "HEAD" && r.Method != "OPTIONS" {
		return target{}, 405
	}
	if !known {
		return liveTarget(fixture, r.URL.RawQuery)
	}
	if item, ok := s.static[name]; ok {
		if r.URL.RawQuery != "" {
			return target{}, 404
		}
		if name == "basemap.pmtiles" {
			return target{blob: item.identity, archive: true}, 0
		}
		return target{tiles: item}, 0
	}
	return s.tileTarget(revision, name, r.URL.RawQuery)
}

// tileAddress splits FIRST/Z/X/Y.mvt.
func tileAddress(name string) (first, key string, ok bool) {
	parts := strings.Split(name, "/")
	if len(parts) != 4 || !strings.HasSuffix(parts[3], ".mvt") {
		return "", "", false
	}
	key, ok = address(parts[1], parts[2], strings.TrimSuffix(parts[3], ".mvt"))
	return parts[0], key, ok
}

func liveTarget(name, query string) (target, int) {
	fixture, key, ok := tileAddress(name)
	revision, err := strconv.ParseInt(fixture, 10, 32)
	if query != "" || !ok || err != nil || revision < 1 || strconv.FormatInt(revision, 10) != fixture {
		return target{}, 404
	}
	return target{live: true, upstream: true, key: key, fixture: fixture}, 0
}

func (s *snapshot) tileTarget(revision, name, query string) (target, int) {
	kind, _, _ := strings.Cut(name, "/")
	if strings.Count(name, "/") != 3 || !strings.HasSuffix(name, ".mvt") {
		return target{}, 404
	}
	at := target{}
	switch kind {
	case "tiles":
		if query != "" {
			return target{}, 404
		}
	case "filtered":
		var err error
		if at.layers, err = parseAllowedLayers(query); err != nil {
			return target{}, 400
		}
	default:
		return target{}, 404
	}
	var ok bool
	if _, at.key, ok = tileAddress(name); !ok {
		return target{}, 404
	}
	if at.layers != "" {
		at.cacheKey = revision + ":" + at.key + ":" + at.layers
	}
	if s.national {
		at.upstream = true
		return at, 0
	}
	// The manifest lists every tile of the archive, so an address it lacks holds nothing: an empty tile, as on the national path.
	at.tiles, ok = s.tiles[at.key]
	at.empty = !ok
	return at, 0
}

// read brings the body from the tile server.
func (h *Hosting) read(r *http.Request, at *target) (err error) {
	if at.live {
		var raw []byte
		raw, err = h.fetch(r.Context(), "/public_fixture/"+at.key+"?revision="+at.fixture)
		at.blob = makeBlob(raw, mvt)
		return err
	}
	decode := at.layers != "" || httpapi.EncodingQuality(r.Header.Get("Accept-Encoding"), "gzip") <= 0
	at.tiles, at.empty, err = h.nationalTile(r.Context(), at.key, decode)
	return err
}

func preflight(w http.ResponseWriter, r *http.Request) {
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
}

// filter keeps the named layers. The tag of a filtered tile also names the snapshot and the layers.
func (at *target) filter() error {
	data, err := filterMVT(at.tiles.identity.data, at.layers)
	if err != nil {
		return err
	}
	at.tiles = representations(data, mvt)
	for _, item := range []*blob{&at.tiles.identity, &at.tiles.gzip} {
		item.etag = `"` + digest.Hex([]byte(at.cacheKey+"\n"+item.etag)) + `"`
	}
	return nil
}

func (at *target) answer(w http.ResponseWriter, r *http.Request) {
	if at.layers != "" {
		started := time.Now()
		if err := at.filter(); err != nil {
			httpapi.DependencyFailure(r.Context(), httpapi.PublicTileFilter, started, err)
			fail(w, 500)
			return
		}
	}
	accepted, encoding, b := r.Header.Get("Accept-Encoding"), "identity", at.blob
	if !at.archive && !at.live {
		b = at.tiles.identity
		w.Header().Set("Vary", "Accept-Encoding")
		if httpapi.EncodingQuality(accepted, "gzip") > 0 {
			encoding, b = "gzip", at.tiles.gzip
		}
	}
	if httpapi.EncodingQuality(accepted, encoding) <= 0 {
		fail(w, 406)
		return
	}
	if encoding == "gzip" {
		w.Header().Set("Content-Encoding", "gzip")
	}
	w.Header().Set("Content-Type", b.contentType)
	switch {
	case at.live:
		w.Header().Set("Cache-Control", "no-store")
	case at.cacheKey != "":
		w.Header().Set("X-Maps-Cache-Key", at.cacheKey)
		w.Header().Set("Cache-Control", "public, max-age=86400, no-transform")
	default:
		w.Header().Set("Cache-Control", immutable)
	}
	w.Header().Set("ETag", b.etag)
	if httpapi.MatchETag(r.Header.Get("If-None-Match"), b.etag) {
		w.WriteHeader(304)
		return
	}
	if at.archive {
		serveRange(w, r, b.data)
		return
	}
	w.Header().Set("Content-Length", strconv.Itoa(len(b.data)))
	w.WriteHeader(200)
	if r.Method != "HEAD" {
		_, _ = w.Write(b.data)
	}
}

// serveRange gives the archive or one range of it, never encoded. Malformed, unsatisfiable and multipart ranges get 416.
func serveRange(w http.ResponseWriter, r *http.Request, data []byte) {
	if ranges := r.Header.Values("Range"); len(ranges) > 1 || len(ranges) == 1 && ranges[0] != "" && !oneRange(ranges[0], int64(len(data))) {
		w.Header().Set("Content-Range", fmt.Sprintf("bytes */%d", len(data)))
		fail(w, 416)
		return
	}
	http.ServeContent(w, r, "basemap.pmtiles", time.Time{}, bytes.NewReader(data))
}

func oneRange(value string, size int64) bool {
	if !rangePattern.MatchString(value) {
		return false
	}
	first, last, _ := strings.Cut(strings.TrimPrefix(value, "bytes="), "-")
	if first == "" {
		n, err := strconv.ParseInt(last, 10, 64)
		return err == nil && n > 0
	}
	start, err := strconv.ParseInt(first, 10, 64)
	if err != nil || start >= size {
		return false
	}
	if last == "" {
		return true
	}
	end, err := strconv.ParseInt(last, 10, 64)
	return err == nil && end >= start
}
