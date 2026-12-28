// Package countrysearch reads a separately restored, source-pinned local index.
// It does not import data, admit national coverage, or publish a release.
package countrysearch

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"math"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"sync/atomic"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releasepool"
)

var ErrUnavailable = errors.New("COUNTRY_SEARCH_UNAVAILABLE")
var digestPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)
var objectID = regexp.MustCompile(`^[1-9][0-9]{0,18}$`)

const ReleaseID = "ac4a79b5-4db8-44b1-a8fe-61ba04b5f176"

type Config struct {
	Directory string `json:"directory"`
	BuildSHA  string `json:"build_sha256"`
	QAFile    string `json:"qa_file"`
	QASHA     string `json:"qa_sha256"`
	EngineURL string `json:"engine_url"`
	ProofURL  string `json:"proof_url"`
}

type Marker struct {
	Source    string `json:"source_sha256"`
	Recipe    string `json:"recipe_sha256"`
	System    string `json:"database_system_id"`
	User      string `json:"database_user"`
	ReadOnly  bool   `json:"transaction_read_only"`
	Superuser bool   `json:"superuser"`
}

var systemID = regexp.MustCompile(`^[0-9]{1,20}$`)

// readOnlyRole is the only database session a marker is accepted from.
func readOnlyRole(m Marker) bool { return m.User == "www-data" && m.ReadOnly && !m.Superuser }

// ReadMarker reads the identity of the restored database through q.
func ReadMarker(ctx context.Context, q interface {
	QueryRow(context.Context, string, ...any) pgx.Row
}) (Marker, error) {
	var m Marker
	e := q.QueryRow(ctx, `SELECT r.source_sha256,r.recipe_sha256,c.system_identifier::text,current_user,current_setting('transaction_read_only')='on',(SELECT rolsuper FROM pg_roles WHERE rolname=current_user) FROM maps_country_search_release r CROSS JOIN pg_control_system() c WHERE r.singleton`).Scan(&m.Source, &m.Recipe, &m.System, &m.User, &m.ReadOnly, &m.Superuser)
	if e != nil || !readOnlyRole(m) || !digestPattern.MatchString(m.Source) || !digestPattern.MatchString(m.Recipe) || !systemID.MatchString(m.System) {
		return Marker{}, ErrUnavailable
	}
	return m, nil
}

type filePin struct {
	path string
	info os.FileInfo
}
type Adapter struct {
	Hash, SourceSHA, SnapshotSHA string
	config                       Config
	recipe, system               string
	pins                         []filePin
	client                       *http.Client
	closed                       atomic.Bool
}

func local(raw string) bool {
	u, e := url.Parse(raw)
	if e != nil {
		return false
	}
	port, e := strconv.Atoi(u.Port())
	return e == nil && port > 0 && port <= 65535 && u.Scheme == "http" && u.Hostname() == "127.0.0.1" && u.Path == "" && u.RawPath == "" && u.RawQuery == "" && !u.ForceQuery && u.Fragment == "" && u.User == nil
}
func Valid(c Config) bool {
	return filepath.IsAbs(c.Directory) && filepath.Clean(c.Directory) == c.Directory && filepath.IsAbs(c.QAFile) && filepath.Clean(c.QAFile) == c.QAFile && digestPattern.MatchString(c.BuildSHA) && digestPattern.MatchString(c.QASHA) && local(c.EngineURL) && local(c.ProofURL) && c.EngineURL != c.ProofURL
}

func (a *Adapter) pin(ctx context.Context, name, want string, limit int64) ([]byte, error) {
	resolved, e := filepath.EvalSymlinks(name)
	if e != nil || resolved != name || !digestPattern.MatchString(want) {
		return nil, ErrUnavailable
	}
	f, e := os.Open(name)
	if e != nil {
		return nil, ErrUnavailable
	}
	defer f.Close()
	before, e := f.Stat()
	if e != nil || !before.Mode().IsRegular() || before.Size() < 1 || before.Size() > limit {
		return nil, ErrUnavailable
	}
	h := sha256.New()
	buffer := make([]byte, 65536)
	var raw []byte
	first := true
	for {
		if ctx.Err() != nil {
			return nil, ctx.Err()
		}
		n, e := f.Read(buffer)
		if n > 0 {
			if first && filepath.Base(name) == "index.dump" && (n < 5 || string(buffer[:5]) != "PGDMP") {
				return nil, ErrUnavailable
			}
			first = false
			h.Write(buffer[:n])
			if filepath.Base(name) != "index.dump" {
				raw = append(raw, buffer[:n]...)
			}
		}
		if e == io.EOF {
			break
		}
		if e != nil {
			return nil, ErrUnavailable
		}
	}
	after, e := f.Stat()
	current, ce := os.Lstat(name)
	if e != nil || ce != nil || !os.SameFile(before, after) || !os.SameFile(before, current) || before.Size() != after.Size() || !before.ModTime().Equal(after.ModTime()) || !before.ModTime().Equal(current.ModTime()) || hex.EncodeToString(h.Sum(nil)) != want {
		return nil, ErrUnavailable
	}
	a.pins = append(a.pins, filePin{name, before})
	return raw, nil
}

// Open verifies sealed bytes and a distinct restored-cluster source QA receipt.
// The QA is local engineering evidence; production admission always stays false.
func Open(ctx context.Context, c Config) (a *Adapter, err error) {
	if !Valid(c) {
		return nil, ErrUnavailable
	}
	root, e := filepath.EvalSymlinks(c.Directory)
	if e != nil || root != c.Directory {
		return nil, ErrUnavailable
	}
	a = &Adapter{config: c, client: &http.Client{Timeout: 2 * time.Second, Transport: &http.Transport{Proxy: nil, MaxConnsPerHost: 2, MaxResponseHeaderBytes: 8192, ResponseHeaderTimeout: time.Second}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}}
	defer func() {
		if err != nil {
			a.Close()
		}
	}()
	raw, e := a.pin(ctx, filepath.Join(c.Directory, "build.json"), c.BuildSHA, 128<<10)
	if e != nil {
		return a, e
	}
	var build struct {
		Status     string `json:"status"`
		Source     string `json:"source_sha256"`
		Recipe     string `json:"recipe_sha256"`
		Snapshot   string `json:"snapshot_sha256"`
		Native     string `json:"native_proof_sha256"`
		Bytes      int64  `json:"snapshot_bytes"`
		System     string `json:"database_system_id"`
		Rows       int64  `json:"placex_rows"`
		Activated  bool   `json:"activated"`
		Production bool   `json:"production_admitted"`
	}
	if json.Unmarshal(raw, &build) != nil || build.Status != "native_index_built_pending_restore_and_search_qa" || build.Activated || build.Production || !digestPattern.MatchString(build.Source) || !digestPattern.MatchString(build.Recipe) || !digestPattern.MatchString(build.Snapshot) || build.Bytes < 5 || build.Bytes > 32<<30 || build.Rows < 1 {
		return a, ErrUnavailable
	}
	if _, e = a.pin(ctx, filepath.Join(c.Directory, "index.dump"), build.Snapshot, 32<<30); e != nil {
		return a, e
	}
	if a.pins[len(a.pins)-1].info.Size() != build.Bytes {
		return a, ErrUnavailable
	}
	if _, e = a.pin(ctx, filepath.Join(c.Directory, "search.json"), build.Recipe, 128<<10); e != nil {
		return a, e
	}
	native, e := a.pin(ctx, filepath.Join(c.Directory, "native-proof.json"), build.Native, 128<<10)
	if e != nil {
		return a, e
	}
	var proof struct {
		Source   string `json:"source_sha256"`
		Recipe   string `json:"recipe_sha256"`
		System   string `json:"database_system_id"`
		Rows     int64  `json:"placex_rows"`
		Pending  int64  `json:"pending_rows"`
		Frozen   bool   `json:"frozen"`
		Version  string `json:"native_version"`
		Postgres int    `json:"postgres_version_num"`
	}
	if json.Unmarshal(native, &proof) != nil || proof.Source != build.Source || proof.Recipe != build.Recipe || proof.System != build.System || proof.Rows != build.Rows || proof.Pending != 0 || !proof.Frozen || proof.Version != "5.3.2" || proof.Postgres/10000 != 16 {
		return a, ErrUnavailable
	}
	raw, e = a.pin(ctx, c.QAFile, c.QASHA, 4<<20)
	if e != nil {
		return a, e
	}
	var qa struct {
		Status     string `json:"status"`
		Source     string `json:"source_sha256"`
		Snapshot   string `json:"snapshot_sha256"`
		System     string `json:"database_system_id"`
		Build      string `json:"build_sha256"`
		Cases      int    `json:"source_cases"`
		Production bool   `json:"production_ready"`
	}
	if json.Unmarshal(raw, &qa) != nil || qa.Status != "passed" || qa.Source != build.Source || qa.Snapshot != build.Snapshot || qa.Build != c.BuildSHA || !objectID.MatchString(qa.System) || qa.System == build.System || qa.Cases < 4 || qa.Production {
		return a, ErrUnavailable
	}
	a.SourceSHA, a.SnapshotSHA, a.recipe, a.system = build.Source, build.Snapshot, build.Recipe, qa.System
	a.Hash = digest.Hex([]byte("country-search-native-geometry-v1:" + c.BuildSHA + ":" + c.QASHA))
	if e = a.Check(ctx); e != nil {
		return a, e
	}
	return a, nil
}
func (a *Adapter) Close() {
	if a != nil {
		a.closed.Store(true)
		if a.client != nil {
			a.client.CloseIdleConnections()
		}
	}
}
func (a *Adapter) files() error {
	if a == nil || a.closed.Load() {
		return ErrUnavailable
	}
	for _, pin := range a.pins {
		now, e := os.Lstat(pin.path)
		if e != nil || !now.Mode().IsRegular() || !os.SameFile(pin.info, now) || now.Size() != pin.info.Size() || !now.ModTime().Equal(pin.info.ModTime()) {
			return ErrUnavailable
		}
	}
	return nil
}
func diagnostic(ctx context.Context, stage string, at time.Time) {
	id := releasepool.RequestCorrelation(ctx)
	if id == "" {
		var token [16]byte
		rand.Read(token[:])
		id = hex.EncodeToString(token[:])
	}
	slog.Error("country_search_unavailable", "operation", "country_search", "stage", stage, "request_id", id, "duration_seconds", time.Since(at).Seconds(), "error_kind", "source_or_dependency_unavailable")
}
func (a *Adapter) get(ctx context.Context, base, path string, q url.Values, target any) (err error) {
	at := time.Now()
	stage := "native_request"
	defer func() {
		if err != nil {
			diagnostic(ctx, stage, at)
		}
	}()
	endpoint := base + path
	if encoded := q.Encode(); encoded != "" {
		endpoint += "?" + encoded
	}
	req, e := http.NewRequestWithContext(ctx, "GET", endpoint, nil)
	if e != nil {
		return ErrUnavailable
	}
	res, e := a.client.Do(req)
	if e != nil {
		return ErrUnavailable
	}
	defer res.Body.Close()
	stage = "native_response"
	if res.StatusCode != 200 || !strings.HasPrefix(res.Header.Get("Content-Type"), "application/json") {
		return ErrUnavailable
	}
	stage = "native_payload"
	raw, e := io.ReadAll(io.LimitReader(res.Body, (1<<20)+1))
	if e != nil || len(raw) > 1<<20 || !utf8.Valid(raw) || json.Unmarshal(raw, target) != nil {
		return ErrUnavailable
	}
	return nil
}
func (a *Adapter) Check(ctx context.Context) (err error) {
	at := time.Now()
	stage := "files"
	defer func() {
		if err != nil {
			diagnostic(ctx, stage, at)
		}
	}()
	if e := a.files(); e != nil {
		return e
	}
	stage = "native_status"
	var status struct {
		Status  *int   `json:"status"`
		Version string `json:"software_version"`
	}
	if a.get(ctx, a.config.EngineURL, "/status", url.Values{"format": {"json"}}, &status) != nil || status.Status == nil || *status.Status != 0 || status.Version != "5.3.2" {
		return ErrUnavailable
	}
	stage = "native_source"
	var marker Marker
	if a.get(ctx, a.config.ProofURL, "/proof", nil, &marker) != nil || marker.Source != a.SourceSHA || marker.Recipe != a.recipe || marker.System != a.system || !readOnlyRole(marker) {
		return ErrUnavailable
	}
	stage = "final_files"
	return a.files()
}

type nativeFeature struct {
	Type     string            `json:"osm_type"`
	ID       json.Number       `json:"osm_id"`
	Name     string            `json:"name"`
	Display  string            `json:"display_name"`
	Class    string            `json:"category"`
	Kind     string            `json:"type"`
	Address  map[string]string `json:"address"`
	Geometry json.RawMessage   `json:"geojson"`
}

func geometry(raw json.RawMessage) (bool, int, error) {
	var g struct {
		Type        string `json:"type"`
		Coordinates any    `json:"coordinates"`
	}
	if len(raw) == 0 || string(raw) == "null" {
		return false, 0, nil
	}
	if json.Unmarshal(raw, &g) != nil {
		return false, 0, ErrUnavailable
	}
	depth := 0
	switch g.Type {
	case "Point":
		depth = 1
	case "LineString":
		depth = 2
	case "Polygon":
		depth = 3
	case "MultiPolygon":
		depth = 4
	default:
		return false, 0, ErrUnavailable
	}
	vertices := 0
	var walk func(any, int) bool
	walk = func(v any, d int) bool {
		array, ok := v.([]any)
		if !ok || len(array) == 0 {
			return false
		}
		if d == 2 {
			if g.Type == "LineString" && len(array) < 2 {
				return false
			}
			if g.Type == "Polygon" || g.Type == "MultiPolygon" {
				if len(array) < 4 {
					return false
				}
				first, ok1 := array[0].([]any)
				last, ok2 := array[len(array)-1].([]any)
				if !ok1 || !ok2 || len(first) != 2 || len(last) != 2 || first[0] != last[0] || first[1] != last[1] {
					return false
				}
			}
		}
		if d == 1 {
			if len(array) != 2 {
				return false
			}
			x, okx := array[0].(float64)
			y, oky := array[1].(float64)
			vertices++
			return okx && oky && finite(x) && finite(y) && x >= 67 && x <= 99 && y >= 5 && y <= 38 && vertices <= 20000
		}
		for _, item := range array {
			if !walk(item, d-1) {
				return false
			}
		}
		return true
	}
	valid := walk(g.Coordinates, depth)
	return valid, vertices, nil
}
func finite(v float64) bool { return !math.IsNaN(v) && !math.IsInf(v, 0) }
func Inside(lon, lat float64) bool {
	return finite(lon) && finite(lat) && lon >= 67 && lon <= 99 && lat >= 5 && lat <= 38
}
func (a *Adapter) Release() discovery.Release { p, _ := a.page(nil); return p.Release }
func (a *Adapter) page(rows []nativeFeature) (discovery.Page, error) {
	p := discovery.Page{Release: discovery.Release{ID: ReleaseID, Index: "sha256:" + a.Hash, SourceID: "osm-india-local-development-index", SourceSHA: a.SourceSHA, PreparedSHA: a.SnapshotSHA, Coverage: ReleaseID}, Features: []discovery.Feature{}, Interpretation: &discovery.Interpretation{Method: "native_source_geometry", Confidence: "unassessed", Ambiguity: "not_resolved", CoverageRule: "full_canonical_geometry"}}
	if len(rows) > 50 {
		return p, ErrUnavailable
	}
	seen := map[string]bool{}
	vertices := 0
	for _, row := range rows {
		id := row.ID.String()
		if !objectID.MatchString(id) || row.Type != "node" && row.Type != "way" && row.Type != "relation" {
			return p, ErrUnavailable
		}
		if _, e := strconv.ParseInt(id, 10, 64); e != nil {
			return p, ErrUnavailable
		}
		key := "osm:" + row.Type + ":" + id
		if seen[key] {
			continue
		}
		seen[key] = true
		label := row.Display
		if label == "" {
			label = row.Name
		}
		if label == "" {
			label = key
		}
		if len(label) > 4096 || len(row.Name) > 4096 || len(row.Address) > 64 {
			return p, ErrUnavailable
		}
		address := map[string]string{}
		for key, value := range row.Address {
			if len("addr:"+key) > 256 || len(value) > 16384 {
				return p, ErrUnavailable
			}
			address["addr:"+key] = value
		}
		valid, n, e := geometry(row.Geometry)
		if e != nil {
			return p, e
		}
		vertices += n
		if vertices > 20000 {
			return p, ErrUnavailable
		}
		var kind struct {
			Type string `json:"type"`
		}
		json.Unmarshal(row.Geometry, &kind)
		// A native representative point is never canonical source geometry for
		// a way/relation, nor may a node acquire a synthetic polygon endpoint.
		if row.Type != "node" && kind.Type == "Point" || row.Type == "node" && kind.Type != "Point" {
			valid = false
		}
		g := row.Geometry
		state := "available"
		if !valid {
			g = json.RawMessage("null")
			state = "unavailable_or_outside_extract"
		}
		var name, category *string
		if row.Name != "" {
			value := row.Name
			name = &value
		}
		if row.Class != "" && row.Kind != "" {
			value := row.Class + ":" + row.Kind
			category = &value
		}
		p.Features = append(p.Features, discovery.Feature{ID: key, OSMType: row.Type, OSMID: id, Name: name, Category: category, Label: &discovery.Label{Text: label, Basis: "native_source_label"}, Address: address, Names: map[string]string{}, Geometry: g, GeometryStatus: state, Supported: valid})
	}
	return p, nil
}

// Query never invents way/relation geometry from a centroid and never falls
// back to another index. Country postal observations remain a separate API.
func (a *Adapter) Query(ctx context.Context, path string, params url.Values) (discovery.Page, error) {
	if path != "/search" && path != "/reverse" && path != "/lookup" {
		return discovery.Page{}, ErrUnavailable
	}
	allowed := map[string]bool{}
	switch path {
	case "/search":
		allowed["q"] = true
		allowed["limit"] = true
	case "/reverse":
		allowed["lon"] = true
		allowed["lat"] = true
	case "/lookup":
		allowed["osm_ids"] = true
	}
	for key, values := range params {
		if !allowed[key] || len(values) != 1 {
			return discovery.Page{}, ErrUnavailable
		}
	}
	if e := a.Check(ctx); e != nil {
		return discovery.Page{}, e
	}
	q := url.Values{"format": {"jsonv2"}, "addressdetails": {"1"}, "polygon_geojson": {"1"}, "accept-language": {"en"}}
	if path == "/search" {
		q.Set("countrycodes", "in")
	}
	for key, values := range params {
		q[key] = append([]string(nil), values...)
	}
	var rows []nativeFeature
	if path == "/reverse" {
		var row nativeFeature
		if e := a.get(ctx, a.config.EngineURL, path, q, &row); e != nil {
			return discovery.Page{}, e
		}
		if row.ID != "" {
			rows = append(rows, row)
		}
	} else if e := a.get(ctx, a.config.EngineURL, path, q, &rows); e != nil {
		return discovery.Page{}, e
	}
	p, e := a.page(rows)
	if e != nil {
		diagnostic(ctx, "source_projection", time.Now())
		return discovery.Page{}, e
	}
	if e = a.Check(ctx); e != nil {
		return discovery.Page{}, e
	}
	return p, nil
}

// Postcode only reports an exact postcode observed in the imported OSM index.
// It does not invent a postal office, official directory entry or boundary.
func (a *Adapter) Postcode(ctx context.Context, code string) (bool, error) {
	if len(code) != 6 {
		return false, ErrUnavailable
	}
	for _, c := range code {
		if c < '0' || c > '9' {
			return false, ErrUnavailable
		}
	}
	if e := a.Check(ctx); e != nil {
		return false, e
	}
	q := url.Values{"format": {"jsonv2"}, "postalcode": {code}, "countrycodes": {"in"}, "addressdetails": {"1"}, "limit": {"5"}, "accept-language": {"en"}}
	var rows []nativeFeature
	if e := a.get(ctx, a.config.EngineURL, "/search", q, &rows); e != nil {
		return false, e
	}
	if len(rows) > 5 {
		return false, ErrUnavailable
	}
	found := false
	for _, row := range rows {
		if row.Address["postcode"] == code && row.Address["country_code"] == "in" {
			found = true
		}
	}
	if e := a.Check(ctx); e != nil {
		return false, e
	}
	return found, nil
}
