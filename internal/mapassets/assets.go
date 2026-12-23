// Package mapassets serves a bounded immutable public style/font/sprite bundle.
// Operator configuration binds it to an exact public TileJSON revision.
package mapassets

import (
	"bytes"
	"compress/gzip"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"

	"mapsservice.local/maps/internal/mapsource"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Config binds Directory to one exact TileJSON revision. Each Retained binding
// is a further bundle of a retained release, verified and served under its own
// immutable revision; the edge advertises which one the active release uses.
type Config struct {
	Directory string    `json:"directory"`
	PublicURL string    `json:"public_url"`
	TileJSON  string    `json:"tilejson"`
	Retained  []Binding `json:"retained,omitempty"`
}
type Binding struct {
	Directory string `json:"directory"`
	TileJSON  string `json:"tilejson"`
}

// MaxRetained bounds the retained release bundles one process verifies and holds.
const MaxRetained = 3

type File struct {
	SHA256      string `json:"sha256"`
	ContentType string `json:"content_type"`
}
type Manifest struct {
	Version            int             `json:"version"`
	Synthetic          bool            `json:"synthetic"`
	ProductionAdmitted bool            `json:"production_admitted"`
	SourceSHA256       string          `json:"source_sha256,omitempty"`
	SchemaSHA256       string          `json:"schema_sha256"`
	Files              map[string]File `json:"files"`
}
type item struct {
	data       []byte
	mime, etag string
	// zipped is the gzip representation of data, with its own strong ETag; nil when it would not be smaller.
	zipped     []byte
	zippedETag string
}

// newItem prepares a file's representations at load, so no request spends CPU compressing.
func newItem(data []byte, mime string) item {
	it := item{data: data, mime: mime, etag: `"` + hash(data) + `"`}
	if len(data) <= 1024 || mime == "image/png" {
		return it
	}
	var out bytes.Buffer
	w, _ := gzip.NewWriterLevel(&out, gzip.BestCompression)
	_, _ = w.Write(data)
	_ = w.Close()
	if out.Len() < len(data) {
		it.zipped, it.zippedETag = out.Bytes(), `"`+hash(out.Bytes())+`"`
	}
	return it
}

type Server struct {
	base, revision string
	bundles        map[string]map[string]item
}

var digest = regexp.MustCompile(`^[0-9a-f]{64}$`)
var base = regexp.MustCompile(`^/(?:[A-Za-z0-9_-]+/)*$`)
var name = regexp.MustCompile(`^(?:styles/(?:streets|dark)\.json|fonts/(?:NotoSans(?:Devanagari|Kannada|Tamil|Telugu|Malayalam|Bengali|Gujarati|Gurmukhi|Oriya)?-Regular\.ttf|OFL\.txt|font-lock\.json)|glyphs/[0-9]+-[0-9]+\.pbf|sprites/poi(?:@2x)?\.(?:png|json)|schema\.json|capabilities\.json|ATTRIBUTION\.txt)$`)

// GlyphRanges are the 256-codepoint ranges in which any of the ten pinned fonts has a glyph. The bundle carries one
// PBF for each, so the browser never requests a range maps-assets lacks (6 December 2026: 256-511 and 8192-8447 were
// 404 on staging). scripts/mapassets/glyphs.py generates them; TestGlyphRangesMatchTheLock ties this list to its lock.
var GlyphRanges = []string{"0-255", "256-511", "512-767", "768-1023", "1024-1279", "1280-1535", "2304-2559", "2560-2815", "2816-3071", "3072-3327", "3328-3583", "6656-6911", "7168-7423", "7424-7679", "7680-7935", "7936-8191", "8192-8447", "8448-8703", "8704-8959", "9472-9727", "9728-9983", "11264-11519", "11520-11775", "11776-12031", "42496-42751", "42752-43007", "43008-43263", "43264-43519", "43776-44031", "64256-64511", "65024-65279", "65280-65535"}

// fixedAssets are the bundle's files other than glyph ranges.
var fixedAssets = []string{"styles/streets.json", "styles/dark.json", "fonts/NotoSans-Regular.ttf", "fonts/NotoSansDevanagari-Regular.ttf", "fonts/NotoSansKannada-Regular.ttf", "fonts/NotoSansTamil-Regular.ttf", "fonts/NotoSansTelugu-Regular.ttf", "fonts/NotoSansMalayalam-Regular.ttf", "fonts/NotoSansBengali-Regular.ttf", "fonts/NotoSansGujarati-Regular.ttf", "fonts/NotoSansGurmukhi-Regular.ttf", "fonts/NotoSansOriya-Regular.ttf", "fonts/OFL.txt", "fonts/font-lock.json", "sprites/poi.png", "sprites/poi.json", "sprites/poi@2x.png", "sprites/poi@2x.json", "schema.json", "capabilities.json", "ATTRIBUTION.txt"}

// scriptBlocks is the Unicode block each Indian script's font file draws; a style declares exactly these font faces.
var scriptBlocks = map[string]string{"Devanagari": "U+0900-097F", "Kannada": "U+0C80-0CFF", "Tamil": "U+0B80-0BFF", "Telugu": "U+0C00-0C7F", "Malayalam": "U+0D00-0D7F", "Bengali": "U+0980-09FF", "Gujarati": "U+0A80-0AFF", "Gurmukhi": "U+0A00-0A7F", "Oriya": "U+0B00-0B7F"}

// fontStack is the one stack the styles name, as MapLibre writes it in a glyph URL.
const fontStack = "Noto Sans Regular,Noto Sans Devanagari Regular,Noto Sans Kannada Regular,Noto Sans Tamil Regular,Noto Sans Telugu Regular,Noto Sans Malayalam Regular,Noto Sans Bengali Regular,Noto Sans Gujarati Regular,Noto Sans Gurmukhi Regular,Noto Sans Oriya Regular"

// RequiredAssets is every file a bundle must carry, and nothing else.
func RequiredAssets() []string {
	out := append([]string{}, fixedAssets...)
	for _, r := range GlyphRanges {
		out = append(out, "glyphs/"+r+".pbf")
	}
	return out
}

func hash(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }
func decode(b []byte, v any) error {
	d := json.NewDecoder(bytes.NewReader(b))
	d.DisallowUnknownFields()
	if e := d.Decode(v); e != nil {
		return e
	}
	if d.Decode(new(any)) != io.EOF {
		return errors.New("trailing JSON")
	}
	return nil
}
func read(dir, n string, limit int64) ([]byte, error) {
	p := filepath.Join(dir, n)
	resolved, e := filepath.EvalSymlinks(p)
	if e != nil || resolved != p {
		return nil, errors.New("invalid asset path")
	}
	info, e := os.Stat(p)
	if e != nil || !info.Mode().IsRegular() || info.Size() > limit {
		return nil, errors.New("asset budget")
	}
	f, e := os.Open(p)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	b, e := io.ReadAll(io.LimitReader(f, limit+1))
	if e != nil || int64(len(b)) > limit {
		return nil, errors.New("asset budget")
	}
	return b, nil
}
func New(c Config) (*Server, error) {
	public, e := url.Parse(c.PublicURL)
	if e != nil || public.Host == "" || (public.Scheme != "http" && public.Scheme != "https") || public.User != nil || public.RawQuery != "" || public.Fragment != "" || !base.MatchString(public.Path) {
		return nil, errors.New("invalid public URL")
	}
	if len(c.Retained) > MaxRetained {
		return nil, errors.New("too many retained bundles")
	}
	h := &Server{base: strings.TrimSuffix(public.Path, "/") + "/assets/", bundles: map[string]map[string]item{}}
	for i, b := range append([]Binding{{c.Directory, c.TileJSON}}, c.Retained...) {
		revision, files, e := load(c.PublicURL, b)
		if e != nil {
			return nil, e
		}
		if _, exists := h.bundles[revision]; exists {
			return nil, errors.New("duplicate bundle revision")
		}
		h.bundles[revision] = files
		if i == 0 {
			h.revision = revision
		}
	}
	return h, nil
}

// load verifies one bundle bound to one TileJSON URL. Its revision hashes the
// manifest bytes, that TileJSON URL and the public URL.
func load(publicURL string, c Binding) (string, map[string]item, error) {
	tile, e := url.Parse(c.TileJSON)
	if e != nil || tile.Host == "" || (tile.Scheme != "http" && tile.Scheme != "https") || tile.User != nil || tile.RawQuery != "" || tile.Fragment != "" {
		return "", nil, errors.New("invalid TileJSON URL")
	}
	parts := strings.Split(tile.Path, "/public/")
	if len(parts) != 2 || !base.MatchString(parts[0]+"/") || len(strings.Split(parts[1], "/")) != 2 || !digest.MatchString(strings.Split(parts[1], "/")[0]) || !strings.HasSuffix(parts[1], "/basemap.json") {
		return "", nil, errors.New("unversioned TileJSON")
	}
	dir, e := filepath.EvalSymlinks(c.Directory)
	if e != nil || dir != filepath.Clean(c.Directory) || !filepath.IsAbs(dir) {
		return "", nil, errors.New("invalid directory")
	}
	raw, e := read(dir, "manifest.json", 64<<10)
	if e != nil {
		return "", nil, e
	}
	var m Manifest
	if decode(raw, &m) != nil || m.Version != 1 || !digest.MatchString(m.SchemaSHA256) || len(m.Files) != len(fixedAssets)+len(GlyphRanges) {
		return "", nil, errors.New("invalid bounded assets manifest")
	}
	national, admitted := mapsource.Admit(m.Synthetic, m.ProductionAdmitted, m.SourceSHA256)
	if !admitted {
		return "", nil, errors.New("assets manifest not admitted")
	}
	revision := hash(append(append(append([]byte{}, raw...), []byte("\n"+c.TileJSON)...), []byte("\n"+publicURL)...))
	assetURL := strings.TrimSuffix(publicURL, "/") + "/assets/" + revision
	files := map[string]item{}
	total := 0
	for n, f := range m.Files {
		if !name.MatchString(n) || !digest.MatchString(f.SHA256) {
			return "", nil, errors.New("invalid asset name/hash")
		}
		b, e := read(dir, n, 1<<20)
		if e != nil || hash(b) != f.SHA256 {
			return "", nil, errors.New("asset integrity")
		}
		total += len(b)
		if total > 4<<20 {
			return "", nil, errors.New("bundle budget")
		}
		switch f.ContentType {
		case "application/json", "font/ttf", "image/png", "application/x-protobuf", "text/plain; charset=utf-8":
		default:
			return "", nil, errors.New("invalid MIME")
		}
		if strings.HasPrefix(n, "styles/") {
			b = bytes.ReplaceAll(b, []byte("{{ASSETS}}"), []byte(assetURL))
			b = bytes.ReplaceAll(b, []byte("{{TILEJSON}}"), []byte(c.TileJSON))
			if !json.Valid(b) || bytes.Contains(b, []byte("{{")) {
				return "", nil, errors.New("invalid style")
			}
			if err := validateStyle(b, assetURL, c.TileJSON); err != nil {
				return "", nil, err
			}
		}
		files[n] = newItem(b, f.ContentType)
	}
	if s, ok := files["schema.json"]; !ok || hash(s.data) != m.SchemaSHA256 {
		return "", nil, errors.New("schema integrity")
	}
	for _, n := range RequiredAssets() {
		if _, ok := files[n]; !ok {
			return "", nil, errors.New("missing required asset")
		}
	}
	index := map[string]File{}
	for n, b := range files {
		index[n] = File{hash(b.data), b.mime}
	}
	release, _ := json.Marshal(map[string]any{"version": 1, "revision": revision, "asset_url": assetURL, "tilejson": c.TileJSON, "files": index, "synthetic": !national, "production_admitted": national})
	files["release.json"] = newItem(release, "application/json")
	return revision, files, nil
}

// Pin the complete URL chain; style/font fallback must not introduce vendor
// traffic or a source which was not bound by the operator at startup.
// maxStyleLayers bounds a style: the fixture style has 9 layers; the national display splits roads and boundaries by
// class and zoom (17). Every layer still has to be the background or read one known source layer of the one source.
const maxStyleLayers = 32

func validateStyle(raw []byte, assets, tiles string) error {
	var s struct {
		Version int    `json:"version"`
		Glyphs  string `json:"glyphs"`
		Sprite  string `json:"sprite"`
		Fonts   map[string][]struct {
			URL    string   `json:"url"`
			Ranges []string `json:"unicode-range"`
		} `json:"font-faces"`
		Sources map[string]struct {
			Type    string   `json:"type"`
			URL     string   `json:"url"`
			Promote string   `json:"promoteId"`
			Tiles   []string `json:"tiles"`
		} `json:"sources"`
		Layers []struct {
			ID     string `json:"id"`
			Type   string `json:"type"`
			Source string `json:"source"`
			Layer  string `json:"source-layer"`
		} `json:"layers"`
	}
	if json.Unmarshal(raw, &s) != nil || s.Version != 8 || s.Glyphs != assets+"/glyphs/{fontstack}/{range}.pbf" || s.Sprite != assets+"/sprites/poi" || len(s.Sources) != 1 || len(s.Fonts) != len(scriptBlocks) || len(s.Layers) < 9 || len(s.Layers) > maxStyleLayers {
		return errors.New("style contract")
	}
	source := s.Sources["basemap"]
	if source.Type != "vector" || source.URL != tiles || source.Promote != "feature_ref" || len(source.Tiles) != 0 {
		return errors.New("style source contract")
	}
	for script, block := range scriptBlocks {
		faces := s.Fonts["Noto Sans "+script+" Regular"]
		if len(faces) != 1 || faces[0].URL != assets+"/fonts/NotoSans"+script+"-Regular.ttf" || len(faces[0].Ranges) != 1 || faces[0].Ranges[0] != block {
			return errors.New("style font contract")
		}
	}
	known := map[string]bool{"land": false, "water": false, "buildings": false, "boundaries": false, "roads": false, "labels": false, "pois": false}
	ids := map[string]bool{}
	for _, l := range s.Layers {
		if l.ID == "" || ids[l.ID] {
			return errors.New("duplicate style layer")
		}
		ids[l.ID] = true
		if l.Type == "background" && l.Source == "" && l.Layer == "" {
			continue
		}
		if _, ok := known[l.Layer]; !ok || l.Source != "basemap" {
			return errors.New("unknown source layer")
		}
		known[l.Layer] = true
	}
	for _, present := range known {
		if !present {
			return errors.New("missing source layer")
		}
	}
	return nil
}
func (h *Server) Revision() string { return h.revision }
func (h *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("X-Content-Type-Options", "nosniff")
	fail := func(status int) {
		w.Header().Set("Cache-Control", "no-store")
		http.Error(w, http.StatusText(status), status)
	}
	if r.URL.RawQuery != "" || len(r.URL.Path) > 512 || !strings.HasPrefix(r.URL.Path, h.base) {
		fail(404)
		return
	}
	revision, n, _ := strings.Cut(strings.TrimPrefix(r.URL.Path, h.base), "/")
	files, known := h.bundles[revision]
	if !known {
		fail(404)
		return
	}
	// fontstack is informational; only the bundle's exact declared stack is public.
	stackPath := false
	if strings.HasPrefix(n, "glyphs/") {
		parts := strings.Split(n, "/")
		if len(parts) == 3 && parts[1] == fontStack {
			n = "glyphs/" + parts[2]
			stackPath = true
		}
	}
	if r.URL.RawPath != "" && !stackPath {
		fail(404)
		return
	}
	b, ok := files[n]
	if !ok {
		fail(404)
		return
	}
	if r.Method != "GET" && r.Method != "HEAD" && r.Method != "OPTIONS" {
		w.Header().Set("Allow", "GET, HEAD, OPTIONS")
		fail(405)
		return
	}
	w.Header().Set("Access-Control-Allow-Origin", "*")
	w.Header().Set("Access-Control-Expose-Headers", "ETag")
	if r.Method == "OPTIONS" {
		method := r.Header.Get("Access-Control-Request-Method")
		headers := strings.ToLower(strings.TrimSpace(r.Header.Get("Access-Control-Request-Headers")))
		if (method != "GET" && method != "HEAD") || (headers != "" && headers != "if-none-match") {
			fail(403)
			return
		}
		w.Header().Set("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "If-None-Match")
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(204)
		return
	}
	w.Header().Set("Cache-Control", "public, max-age=31536000, immutable, no-transform")
	body, etag := b.data, b.etag
	if b.zipped != nil {
		w.Header().Set("Vary", "Accept-Encoding")
		accept, encoding := r.Header.Get("Accept-Encoding"), "identity"
		if httpapi.EncodingQuality(accept, "gzip") > 0 {
			encoding, body, etag = "gzip", b.zipped, b.zippedETag
		}
		if httpapi.EncodingQuality(accept, encoding) <= 0 {
			fail(406)
			return
		}
		if encoding == "gzip" {
			w.Header().Set("Content-Encoding", "gzip")
		}
	}
	w.Header().Set("ETag", etag)
	w.Header().Set("Content-Type", b.mime)
	if httpapi.MatchETag(r.Header.Get("If-None-Match"), etag) {
		w.WriteHeader(304)
		return
	}
	w.Header().Set("Content-Length", strconv.Itoa(len(body)))
	w.WriteHeader(200)
	if r.Method != "HEAD" {
		_, _ = w.Write(body)
	}
}
