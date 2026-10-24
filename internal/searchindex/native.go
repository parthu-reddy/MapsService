package searchindex

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"os/user"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
)

type Proof struct {
	Release            string `json:"index_release"`
	Source             string `json:"source_sha256"`
	Engine             string `json:"engine_version"`
	SystemID           string `json:"database_system_id"`
	Snapshot           string `json:"snapshot_sha256,omitempty"`
	Canaries           int    `json:"canaries_passed"`
	ProductionAdmitted bool   `json:"production_admitted"`
	CoverageValidated  bool   `json:"coverage_validated"`
	AdvancedPrefix     bool   `json:"advanced_prefix"`
	Scope              string `json:"scope"`
}

func localDB(ctx context.Context) (*pgx.Conn, error) {
	u, e := user.Current()
	if e != nil {
		return nil, ErrUnavailable
	}
	cfg, e := pgx.ParseConfig("host=/var/run/postgresql dbname=nominatim sslmode=disable")
	if e != nil {
		return nil, ErrUnavailable
	}
	cfg.User = u.Username
	cfg.Password = ""
	cfg.ConnectTimeout = time.Second
	cfg.RuntimeParams["statement_timeout"] = "2000"
	cfg.RuntimeParams["default_transaction_read_only"] = "on"
	conn, e := pgx.ConnectConfig(ctx, cfg)
	if e != nil {
		return nil, ErrUnavailable
	}
	return conn, nil
}
func client() *http.Client {
	return &http.Client{Timeout: 2 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }, Transport: &http.Transport{Proxy: nil, DialContext: (&net.Dialer{Timeout: time.Second}).DialContext, MaxConnsPerHost: 1, MaxIdleConnsPerHost: 1, ResponseHeaderTimeout: time.Second, MaxResponseHeaderBytes: 8192}}
}
func fetch(ctx context.Context, c *http.Client, path string, dst any) error {
	req, e := http.NewRequestWithContext(ctx, http.MethodGet, "http://127.0.0.1:8080"+path, nil)
	if e != nil {
		return ErrUnavailable
	}
	res, e := c.Do(req)
	if e != nil {
		return ErrUnavailable
	}
	defer res.Body.Close()
	if res.StatusCode != 200 || !strings.HasPrefix(res.Header.Get("Content-Type"), "application/json") {
		return ErrUnavailable
	}
	raw, e := io.ReadAll(io.LimitReader(res.Body, MetadataLimit+1))
	if e != nil || len(raw) > MetadataLimit {
		return ErrUnavailable
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	if d.Decode(dst) != nil || d.Decode(new(any)) != io.EOF {
		return ErrUnavailable
	}
	return nil
}

type result struct {
	Type string `json:"osm_type"`
	ID   int64  `json:"osm_id"`
	Lon  string `json:"lon"`
	Lat  string `json:"lat"`
	Name string `json:"name"`
}

func matches(r result, p Canary) bool {
	lon, e1 := strconv.ParseFloat(r.Lon, 64)
	lat, e2 := strconv.ParseFloat(r.Lat, 64)
	return e1 == nil && e2 == nil && r.Type == p.Type && r.ID == p.ID && lon == p.Lon && lat == p.Lat && r.Name == p.Query
}
func check(ctx context.Context, p Plan, cfg Config, checkMarker bool) (Proof, error) {
	proof := Proof{Release: p.Release, Source: p.Files["source.osm"], Scope: "inactive_synthetic_candidate"}
	db, e := localDB(ctx)
	if e != nil {
		return proof, e
	}
	defer db.Close(context.Background())
	// Nominatim uses a separate DB. Readiness checks its actual native identity,
	// not merely the existence of a static sidecar configuration.
	if e = db.QueryRow(ctx, "SELECT system_identifier::text FROM pg_control_system()").Scan(&proof.SystemID); e != nil {
		return proof, ErrUnavailable
	}
	if checkMarker {
		var release, source string
		if e = db.QueryRow(ctx, "SELECT index_release,source_sha256 FROM maps_search_release WHERE singleton").Scan(&release, &source); e != nil || release != p.Release || source != p.Files["source.osm"] {
			return proof, ErrUnavailable
		}
	}
	h := client()
	defer h.CloseIdleConnections()
	var status struct {
		Status  *int   `json:"status"`
		Version string `json:"software_version"`
	}
	if fetch(ctx, h, "/status?format=json", &status) != nil || status.Status == nil || *status.Status != 0 || status.Version != "5.3.2" {
		return proof, ErrUnavailable
	}
	proof.Engine = status.Version
	for _, p := range cfg.Canaries {
		var rs []result
		if fetch(ctx, h, "/search?format=jsonv2&limit=5&q="+url.QueryEscape(p.Query), &rs) != nil {
			return proof, ErrUnavailable
		}
		found := false
		for _, r := range rs {
			if matches(r, p) {
				found = true
			}
		}
		if !found {
			return proof, ErrUnavailable
		}
		var reverse result
		if fetch(ctx, h, "/reverse?format=jsonv2&lat="+strconv.FormatFloat(p.Lat, 'g', -1, 64)+"&lon="+strconv.FormatFloat(p.Lon, 'g', -1, 64), &reverse) != nil || !matches(reverse, p) {
			return proof, ErrUnavailable
		}
		proof.Canaries++
	}
	return proof, nil
}

// Probe is intentionally an internal worker operation with fixed loopback HTTP
// and Unix-socket DB endpoints. It cannot resolve caller-provided service URLs.
func Probe(parent context.Context, root *os.Root, expected string) (Proof, error) {
	ctx, cancel := context.WithTimeout(parent, 8*time.Second)
	defer cancel()
	m, e := Verify(ctx, root)
	if e != nil {
		return Proof{}, ErrUnavailable
	}
	if expected != "" && expected != m.Release {
		return Proof{}, ErrStale
	}
	p, cfg, e := ReadPlan(ctx, root)
	if e != nil {
		return Proof{}, ErrUnavailable
	}
	proof, e := check(ctx, p, cfg, true)
	// A restored snapshot has a new PostgreSQL system identifier. The immutable
	// source marker and native canaries must still match; report both identities
	// in the retained manifest/proof rather than requiring one physical cluster.
	if e != nil {
		return Proof{}, ErrUnavailable
	}
	proof.Snapshot = m.SnapshotSHA
	return proof, nil
}

type limitedWriter struct {
	w io.Writer
	n int64
}

func (l *limitedWriter) Write(b []byte) (int, error) {
	if int64(len(b)) > SnapshotLimit-l.n {
		return 0, ErrInvalid
	}
	n, e := l.w.Write(b)
	l.n += int64(n)
	return n, e
}

// Seal creates an actual native database dump only after native forward/reverse
// QA. Exclusive files preserve partial failures; an import retry needs a fresh
// owned candidate directory. No existing index, database or active pointer changes.
func Seal(parent context.Context, root *os.Root) (Manifest, error) {
	ctx, cancel := context.WithTimeout(parent, 45*time.Second)
	defer cancel()
	p, cfg, e := ReadPlan(ctx, root)
	if e != nil {
		return Manifest{}, e
	}
	for _, n := range []string{"manifest.json", "index.dump"} {
		if _, e := root.Lstat(n); !os.IsNotExist(e) {
			return Manifest{}, ErrInvalid
		}
	}
	proof, e := check(ctx, p, cfg, false)
	if e != nil {
		return Manifest{}, e
	}
	db, e := localDB(ctx)
	if e != nil {
		return Manifest{}, e
	}
	defer db.Close(context.Background())
	if _, e = db.Exec(ctx, "SET default_transaction_read_only=off"); e != nil {
		return Manifest{}, ErrUnavailable
	}
	tx, e := db.Begin(ctx)
	if e != nil {
		return Manifest{}, ErrUnavailable
	}
	defer tx.Rollback(context.Background())
	_, e = tx.Exec(ctx, `CREATE TABLE IF NOT EXISTS maps_search_release(singleton boolean PRIMARY KEY CHECK(singleton),index_release text NOT NULL,source_sha256 text NOT NULL);
 GRANT SELECT ON maps_search_release TO "www-data";
 GRANT EXECUTE ON FUNCTION pg_control_system() TO "www-data";`)
	if e != nil {
		return Manifest{}, ErrUnavailable
	}
	if _, e = tx.Exec(ctx, "INSERT INTO maps_search_release VALUES(true,$1,$2) ON CONFLICT(singleton) DO NOTHING", p.Release, p.Files["source.osm"]); e != nil {
		return Manifest{}, ErrUnavailable
	}
	var release, source string
	if e = tx.QueryRow(ctx, "SELECT index_release,source_sha256 FROM maps_search_release WHERE singleton").Scan(&release, &source); e != nil || release != p.Release || source != p.Files["source.osm"] {
		return Manifest{}, ErrUnavailable
	}
	if e = tx.Commit(ctx); e != nil {
		return Manifest{}, ErrUnavailable
	}
	f, e := root.OpenFile("index.dump", os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0644)
	if e != nil {
		return Manifest{}, ErrInvalid
	}
	w := &limitedWriter{w: f}
	cmd := exec.CommandContext(ctx, "pg_dump", "--format=custom", "--no-owner", "--dbname=nominatim", "--host=/var/run/postgresql")
	cmd.Stdout = w
	cmd.Stderr = io.Discard
	cmd.WaitDelay = time.Second
	e = cmd.Run()
	if e == nil {
		e = f.Sync()
	}
	ce := f.Close()
	if e != nil || ce != nil {
		return Manifest{}, ErrUnavailable
	}
	raw, e := read(root, "index.dump", SnapshotLimit)
	if e != nil {
		return Manifest{}, e
	}
	m := Manifest{Plan: p, SnapshotSHA: ingestion.Digest(raw), SnapshotBytes: int64(len(raw)), SystemID: proof.SystemID, EngineVersion: proof.Engine}
	raw, _ = json.MarshalIndent(m, "", "  ")
	if e = write(root, "manifest.json", append(raw, '\n')); e != nil {
		return Manifest{}, e
	}
	return m, nil
}
