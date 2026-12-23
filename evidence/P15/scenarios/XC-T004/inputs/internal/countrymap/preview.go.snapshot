// Package countrymap serves a separately verified, loopback-only development
// basemap. It never expands the synthetic/regional ingestion or serving caps.
package countrymap

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/mapassets"
)

var ErrInvalid = errors.New("COUNTRY_PREVIEW_INVALID")
var hashRE = regexp.MustCompile(`^[a-f0-9]{64}$`)

type Config struct {
	Directory       string `json:"directory"`
	QAFile          string `json:"qa_file"`
	QASHA256        string `json:"qa_sha256"`
	AssetsDirectory string `json:"assets_directory"`
	MartinURL       string `json:"martin_url"`
	PublicURL       string `json:"public_url"`
}

type qa struct {
	Status       string `json:"status"`
	ArchiveSHA   string `json:"archive_sha256"`
	SourceSHA    string `json:"source_sha256"`
	IndexSHA     string `json:"tile_index_sha256"`
	IndexBytes   int64  `json:"tile_index_bytes"`
	IndexFormat  string `json:"tile_index_format"`
	Tiles        int64  `json:"tiles"`
	Omitted      int    `json:"rejected_display_geometries"`
	RejectionSHA string `json:"geometry_rejections_sha256"`
	Production   bool   `json:"production_ready"`
	Activated    bool   `json:"activated"`
}

type Preview struct {
	c                Config
	qa               qa
	archive, index   *os.File
	archiveAt, idxAt os.FileInfo
	assets           *mapassets.Server
	client           *http.Client
	gate             chan struct{}
	pending          chan struct{}
	fontFiles        []fontPin
	public           *url.URL
	log              *slog.Logger
}

func sha(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

func openRegular(path string, limit int64) (*os.File, os.FileInfo, error) {
	canonical, e := filepath.EvalSymlinks(path)
	if e != nil || !filepath.IsAbs(path) || canonical != path {
		return nil, nil, ErrInvalid
	}
	before, e := os.Lstat(path)
	if e != nil || !before.Mode().IsRegular() || before.Size() < 1 || before.Size() > limit {
		return nil, nil, ErrInvalid
	}
	f, e := os.Open(path)
	if e != nil {
		return nil, nil, ErrInvalid
	}
	after, e := f.Stat()
	if e != nil || !os.SameFile(before, after) || !before.ModTime().Equal(after.ModTime()) || before.Size() != after.Size() {
		f.Close()
		return nil, nil, ErrInvalid
	}
	return f, after, nil
}

func verify(ctx context.Context, file *os.File, expected string) bool {
	h := sha256.New()
	b := make([]byte, 65536)
	for {
		if ctx.Err() != nil {
			return false
		}
		n, e := file.Read(b)
		h.Write(b[:n])
		if e == io.EOF {
			return hex.EncodeToString(h.Sum(nil)) == expected
		}
		if e != nil {
			return false
		}
	}
}

func local(raw string, withPath bool) (*url.URL, bool) {
	u, e := url.Parse(raw)
	return u, e == nil && u.Scheme == "http" && u.Hostname() == "127.0.0.1" && u.Port() != "" && u.User == nil && u.RawQuery == "" && !u.ForceQuery && u.Fragment == "" && u.RawPath == "" && (withPath && u.Path == "/" || !withPath && u.Path == "")
}

// Open pins full archive/index bytes before serving; it keeps only file handles
// and a small asset bundle in memory. The serving owner must keep them immutable.
func Open(ctx context.Context, c Config, log *slog.Logger) (p *Preview, err error) {
	public, ok := local(c.PublicURL, true)
	_, nativeOK := local(c.MartinURL, false)
	if !ok || !nativeOK || !hashRE.MatchString(c.QASHA256) || log == nil {
		return nil, ErrInvalid
	}
	f, _, e := openRegular(c.QAFile, 2<<20)
	if e != nil {
		return nil, e
	}
	raw, e := io.ReadAll(io.LimitReader(f, (2<<20)+1))
	f.Close()
	var report qa
	if e != nil || len(raw) > 2<<20 || sha(raw) != c.QASHA256 || json.Unmarshal(raw, &report) != nil || report.Status != "passed_native_archive_semantics" || !hashRE.MatchString(report.ArchiveSHA) || !hashRE.MatchString(report.SourceSHA) || !hashRE.MatchString(report.IndexSHA) || report.Tiles < 1 || report.Tiles > 2000000 || report.IndexBytes != report.Tiles*44 || report.IndexFormat != "zxy-be32-sha256-44-v1" || report.Production || report.Activated || report.Omitted < 0 || report.Omitted > 100000 || report.Omitted > 0 && !hashRE.MatchString(report.RejectionSHA) {
		return nil, ErrInvalid
	}
	p = &Preview{c: c, qa: report, public: public, log: log, gate: make(chan struct{}, 4), pending: make(chan struct{}, 16), client: &http.Client{Timeout: 4 * time.Second, Transport: &http.Transport{Proxy: nil, DisableCompression: true, MaxConnsPerHost: 4, MaxResponseHeaderBytes: 8192, ResponseHeaderTimeout: 3 * time.Second}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}}
	defer func() {
		if err != nil {
			p.Close()
		}
	}()
	p.archive, p.archiveAt, e = openRegular(filepath.Join(c.Directory, "basemap.mbtiles"), 12<<30)
	if e != nil || !verify(ctx, p.archive, report.ArchiveSHA) {
		return p, ErrInvalid
	}
	p.index, p.idxAt, e = openRegular(c.QAFile+".tile-index.bin", 88<<20)
	if e != nil || p.idxAt.Size() != report.IndexBytes || !verify(ctx, p.index, report.IndexSHA) {
		return p, ErrInvalid
	}
	var previous [12]byte
	for at := int64(0); at < report.Tiles; at++ {
		if ctx.Err() != nil {
			return p, ErrInvalid
		}
		var row [44]byte
		if _, e = p.index.ReadAt(row[:], at*44); e != nil {
			return p, ErrInvalid
		}
		z, x, y := binary.BigEndian.Uint32(row[:]), binary.BigEndian.Uint32(row[4:]), binary.BigEndian.Uint32(row[8:])
		if z > 14 || x >= 1<<z || y >= 1<<z || at > 0 && bytes.Compare(row[:12], previous[:]) <= 0 {
			return p, ErrInvalid
		}
		copy(previous[:], row[:12])
	}
	p.assets, e = mapassets.New(mapassets.Config{Directory: c.AssetsDirectory, PublicURL: c.PublicURL, TileJSON: c.PublicURL + "public/" + report.ArchiveSHA + "/basemap.json"})
	if e != nil || p.pinFonts(ctx) != nil || !p.unchanged() {
		return p, ErrInvalid
	}
	return p, nil
}

func (p *Preview) Close() {
	for _, font := range p.fontFiles {
		font.file.Close()
	}
	if p.archive != nil {
		p.archive.Close()
	}
	if p.index != nil {
		p.index.Close()
	}
	if p.client != nil {
		p.client.CloseIdleConnections()
	}
}

func (p *Preview) unchanged() bool {
	for _, pair := range []struct {
		file *os.File
		info os.FileInfo
		path string
	}{{p.archive, p.archiveAt, filepath.Join(p.c.Directory, "basemap.mbtiles")}, {p.index, p.idxAt, p.c.QAFile + ".tile-index.bin"}} {
		at, e := pair.file.Stat()
		path, pe := os.Lstat(pair.path)
		if e != nil || pe != nil || !path.Mode().IsRegular() || !os.SameFile(at, pair.info) || !os.SameFile(at, path) || at.Size() != pair.info.Size() || !at.ModTime().Equal(pair.info.ModTime()) {
			return false
		}
	}
	for _, font := range p.fontFiles {
		current, e := font.file.Stat()
		path, pe := os.Lstat(font.path)
		if e != nil || pe != nil || !path.Mode().IsRegular() || !os.SameFile(font.info, current) || !os.SameFile(current, path) || current.Size() != font.info.Size() || !current.ModTime().Equal(font.info.ModTime()) {
			return false
		}
	}
	return true
}

func (p *Preview) lookup(z, x, y uint32) ([]byte, bool, error) {
	var key [12]byte
	binary.BigEndian.PutUint32(key[:], z)
	binary.BigEndian.PutUint32(key[4:], x)
	binary.BigEndian.PutUint32(key[8:], y)
	lo, hi := int64(0), p.qa.Tiles
	for lo < hi {
		mid := lo + (hi-lo)/2
		var row [44]byte
		if _, e := p.index.ReadAt(row[:], mid*44); e != nil {
			return nil, false, ErrInvalid
		}
		switch compare := bytes.Compare(row[:12], key[:]); {
		case compare == 0:
			return row[12:], true, nil
		case compare < 0:
			lo = mid + 1
		default:
			hi = mid
		}
	}
	return nil, false, nil
}

// Handles identifies only this separately pinned public basemap's namespace.
// Its serving host may retain independent, region-limited search/routing APIs.
func (p *Preview) Handles(path string) bool {
	return path == "/preview.json" || strings.HasPrefix(path, "/public/"+p.qa.ArchiveSHA+"/") || strings.HasPrefix(path, "/assets/"+p.assets.Revision()+"/")
}

func (p *Preview) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	started := time.Now()
	var id [16]byte
	rand.Read(id[:])
	runID := hex.EncodeToString(id[:])
	w.Header().Set("X-Request-ID", runID)
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Cache-Control", "no-store")
	fail := func(status int, cause string) {
		p.log.Warn("country_preview_request_failed", "operation", "country_preview", "stage", "request", "request_id", runID, "elapsed_seconds", time.Since(started).Seconds(), "error_kind", cause)
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(status)
		if r.Method != "HEAD" {
			_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": cause}})
		}
	}
	assetPath := strings.HasPrefix(r.URL.Path, "/assets/"+p.assets.Revision()+"/")
	if r.Host != p.public.Host || r.URL.RawPath != "" && !assetPath || r.URL.RawQuery != "" || r.URL.ForceQuery || r.Method != "GET" && r.Method != "HEAD" {
		fail(400, "INVALID_PREVIEW_REQUEST")
		return
	}
	if !p.unchanged() {
		fail(503, "PREVIEW_SOURCE_CHANGED")
		return
	}
	jsonReply := func(value any) {
		w.Header().Set("Content-Type", "application/json")
		if r.Method == "GET" {
			_ = json.NewEncoder(w).Encode(value)
		}
	}
	if r.URL.Path == "/preview.json" {
		jsonReply(map[string]any{"scope": "local_country_basemap_preview", "source_sha256": p.qa.SourceSHA, "archive_sha256": p.qa.ArchiveSHA, "rejected_display_geometries": p.qa.Omitted, "geometry_rejections_sha256": p.qa.RejectionSHA, "asset_release": p.c.PublicURL + "assets/" + p.assets.Revision() + "/release.json", "production_ready": false, "activated": false, "national_search_routing_terrain": false})
		return
	}
	if assetPath {
		if p.glyph(w, r, fail) {
			return
		}
		p.assets.ServeHTTP(w, r)
		return
	}
	prefix := "/public/" + p.qa.ArchiveSHA + "/"
	if r.URL.Path == prefix+"basemap.json" {
		jsonReply(map[string]any{"tilejson": "3.0.0", "name": "India local basemap preview", "tiles": []string{p.c.PublicURL + strings.TrimPrefix(prefix, "/") + "{z}/{x}/{y}.pbf"}, "minzoom": 0, "maxzoom": 14, "bounds": []int{67, 5, 99, 38}, "promoteId": "feature_ref", "attribution": "© OpenStreetMap contributors · ODbL · Development preview with recorded geometry omissions"})
		return
	}
	name := strings.TrimPrefix(r.URL.Path, prefix)
	parts := strings.Split(strings.TrimSuffix(name, ".pbf"), "/")
	if !strings.HasPrefix(r.URL.Path, prefix) || !strings.HasSuffix(name, ".pbf") || len(parts) != 3 {
		http.NotFound(w, r)
		return
	}
	var xyz [3]uint32
	for i, part := range parts {
		n, e := strconv.ParseUint(part, 10, 32)
		if e != nil || strconv.FormatUint(n, 10) != part || i == 0 && n > 14 || i > 0 && n >= 1<<xyz[0] {
			fail(400, "INVALID_TILE_ADDRESS")
			return
		}
		xyz[i] = uint32(n)
	}
	expected, exists, e := p.lookup(xyz[0], xyz[1], xyz[2])
	if e != nil {
		fail(503, "PREVIEW_INDEX_UNAVAILABLE")
		return
	}
	if !exists {
		w.WriteHeader(204)
		return
	}
	if !p.admit(r, fail) {
		return
	}
	defer p.release()
	req, _ := http.NewRequestWithContext(r.Context(), "GET", p.c.MartinURL+"/basemap/"+strings.TrimSuffix(name, ".pbf"), nil)
	req.Header.Set("Accept-Encoding", "identity")
	response, e := p.client.Do(req)
	if e != nil {
		fail(503, "NATIVE_TILES_UNAVAILABLE")
		return
	}
	defer response.Body.Close()
	if response.StatusCode != 200 {
		fail(503, "NATIVE_TILES_UNAVAILABLE")
		return
	}
	encoding := response.Header.Get("Content-Encoding")
	limit := int64(16 << 20)
	if encoding == "gzip" {
		limit = 8 << 20
	}
	raw, e := io.ReadAll(io.LimitReader(response.Body, limit+1))
	if e != nil || int64(len(raw)) > limit {
		fail(503, "NATIVE_TILE_LIMIT")
		return
	}
	if encoding == "gzip" {
		reader, ge := gzip.NewReader(bytes.NewReader(raw))
		if ge != nil {
			fail(503, "NATIVE_TILE_ENCODING")
			return
		}
		raw, e = io.ReadAll(io.LimitReader(reader, (16<<20)+1))
		reader.Close()
	} else if encoding != "" && encoding != "identity" {
		fail(503, "NATIVE_TILE_ENCODING")
		return
	}
	actual := sha256.Sum256(raw)
	if e != nil || len(raw) > 16<<20 || !bytes.Equal(actual[:], expected) || !p.unchanged() {
		fail(503, "NATIVE_TILE_IDENTITY_MISMATCH")
		return
	}
	etag := `"` + hex.EncodeToString(expected) + `"`
	w.Header().Set("Content-Type", "application/vnd.mapbox-vector-tile")
	w.Header().Set("ETag", etag)
	w.Header().Set("Cache-Control", "public, max-age=31536000, immutable")
	if r.Header.Get("If-None-Match") == etag {
		w.WriteHeader(304)
		return
	}
	w.Header().Set("Content-Length", strconv.Itoa(len(raw)))
	if r.Method == "GET" {
		_, _ = w.Write(raw)
	}
}
