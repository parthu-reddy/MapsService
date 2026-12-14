//go:build integration

// Package rollingapp is an integration-only composition of the real domain
// stores/transports. It never provisions identity or mounts product private APIs.
package rollingapp

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/savedroutes"
)

type principal string

func (p principal) Authority() (string, string, bool, time.Time) {
	return "urn:release-fixture", string(p), true, time.Now().Add(time.Hour)
}
func owned(t *testing.T) {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("owned fixture required")
	}
}
func dsn(t *testing.T, name string) string {
	t.Helper()
	raw, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("private fixture input")
	}
	return strings.TrimSpace(string(raw))
}
func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal("owned rolling operation refused")
	}
}
func pool(t *testing.T, ctx context.Context, name string, protect bool) *pgxpool.Pool {
	t.Helper()
	c, e := pgxpool.ParseConfig(dsn(t, name))
	must(t, e)
	c.MaxConns = 2
	if protect {
		database.ProtectPool(c)
	}
	p, e := pgxpool.NewWithConfig(ctx, c)
	must(t, e)
	if e = p.Ping(ctx); e != nil {
		p.Close()
		t.Fatal("schema window refused")
	}
	return p
}
func digest(raw []byte) string { s := sha256.Sum256(raw); return hex.EncodeToString(s[:]) }
func write(t *testing.T, name string, v any) {
	t.Helper()
	raw, e := json.MarshalIndent(v, "", "  ")
	must(t, e)
	must(t, os.WriteFile("/proof/"+name, raw, 0600))
}

type userProof struct {
	Area     string `json:"area"`
	Metadata string `json:"metadata"`
	Route    string `json:"route"`
	Path     string `json:"path_sha256"`
	Old      string `json:"old_release"`
	New      string `json:"new_release"`
}

func readProof(t *testing.T, name string) userProof {
	t.Helper()
	raw, e := os.ReadFile("/proof/" + name)
	must(t, e)
	var p userProof
	must(t, json.Unmarshal(raw, &p))
	return p
}

// A child process owns actual protected spatial connections, public coordinator
// and area/metadata/saved-route HTTP adapters. Fixed principals select explicit
// test variants; this is native HTTP integration, not a sign-in/user journey.
func TestApplicationHelper(t *testing.T) {
	port := os.Getenv("MAPS_ROLLING_APP_PORT")
	if port == "" {
		t.Skip("owned process only")
	}
	owned(t)
	parent, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM, syscall.SIGINT)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 150*time.Second)
	defer cancel()
	db := pool(t, ctx, "spatial", true)
	defer db.Close()
	routing := pool(t, ctx, "routing", false)
	defer routing.Close() // Contract only changes the spatial area head.
	registry := releases.Store{DB: db, Engineering: true}
	manager, e := releasepool.New(registry, 5*time.Minute, 3*time.Second)
	must(t, e)
	proof := readProof(t, "user-rollback.json")
	for _, h := range []string{proof.Old, proof.New} {
		snapshot, e := registry.Lookup(ctx, h)
		must(t, e)
		backends := map[string]releasepool.Backend{}
		for service, kinds := range map[string][]string{"graph": {"graph", "profiles", "bindings", "controls"}, "tiles": {"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"}, "search": {"search", "poi"}} {
			refs := map[string]releases.Ref{}
			for _, k := range kinds {
				refs[k] = snapshot.Manifest.Components[k]
			}
			backends[service] = releasepool.Backend{Components: refs, Probe: func(ctx context.Context) error { return db.Ping(ctx) }, Close: func() {}, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				w.Header().Set("Content-Type", "application/json")
				// Frozen dimensional/unknown-value oracle for API-version semantics.
				_ = json.NewEncoder(w).Encode(map[string]any{"service": service, "release": h, "distance_m": 100, "duration_s": 10, "unknown": nil, "zero": 0, "flag": false})
			})}
		}
		must(t, manager.Warm(ctx, h, backends))
	}
	public, e := manager.Handler("/api/v1/release/")
	must(t, e)
	authority := access.Store{DB: db}
	validator, e := areas.NewCandidateValidator(ctx, db, "98000000-0000-4000-8000-000000000001", "synthetic")
	must(t, e)
	repo := areas.Repository{Authority: authority, Validator: validator}
	meta := metadata.SpatialStore{Authority: authority}
	saved := savedroutes.NewStore(routing)
	mux := http.NewServeMux()
	mux.Handle("/api/v1/release/", public)
	for prefix, actor := range map[string]access.Identity{"/owner": principal("upgrade-author"), "/denied": principal("upgrade-viewer")} {
		resolve := func(*http.Request) access.Identity { return actor }
		areaRead, areaWrite := areas.ReadHandler(repo, resolve), areas.ReplacementHandler(repo, resolve)
		areaHTTP := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Method == "GET" {
				areaRead.ServeHTTP(w, r)
			} else {
				areaWrite.ServeHTTP(w, r)
			}
		})
		private := http.NewServeMux()
		private.Handle("/api/v1/areas/", areaHTTP)
		private.Handle("/api/v1/metadata/", metadata.Handler(meta, resolve))
		private.Handle("/api/v1/saved-routes/", savedroutes.ReadHandler(saved, resolve))
		mux.Handle(prefix+"/", http.StripPrefix(prefix, server.Handler("spatial", private)))
	}
	mux.HandleFunc("GET /_fixture/ready", func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) })
	mux.HandleFunc("POST /_fixture/seed", func(w http.ResponseWriter, r *http.Request) {
		doc, e := areas.Decode(strings.NewReader(`{"name":"Pre expansion draft","attributes":{"future":[false,0,null]},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
		if e != nil {
			w.WriteHeader(503)
			return
		}
		for _, key := range []string{"rolling-seed-draft-0001", "rolling-seed-draft-0002", "rolling-seed-draft-0003", "rolling-seed-draft-0004", "rolling-seed-draft-0005", "rolling-seed-draft-0006", "rolling-seed-draft-0007", "rolling-seed-draft-0008"} {
			if _, e = (areas.Store{Authority: authority}).CreateDraft(r.Context(), principal("upgrade-author"), key, doc); e != nil {
				w.WriteHeader(503)
				return
			}
		}
		w.WriteHeader(204)
	})
	mux.HandleFunc("POST /_fixture/switch", func(w http.ResponseWriter, r *http.Request) {
		current, e := registry.Current(r.Context())
		if e != nil {
			w.WriteHeader(503)
			return
		}
		target, revert := proof.New, false
		if r.URL.Query().Get("to") == "old" {
			target, revert = proof.Old, true
		}
		_, e = registry.Switch(r.Context(), principal("upgrade-publisher"), "rolling-switch-"+port+"-"+r.URL.Query().Get("key"), target, current.Revision, revert)
		if e != nil {
			w.WriteHeader(503)
			return
		}
		w.WriteHeader(204)
	})
	mux.HandleFunc("POST /_fixture/create", func(w http.ResponseWriter, r *http.Request) {
		author := principal("upgrade-author")
		doc, e := areas.Decode(strings.NewReader(`{"name":"Written by expanded application","attributes":{"future":[false,0,null,"ಕನ್ನಡ"]},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
		if e != nil {
			w.WriteHeader(503)
			return
		}
		area, e := repo.Create(r.Context(), author, "rolling-new-area-0001", doc)
		if e != nil {
			w.WriteHeader(503)
			return
		}
		raw, _ := json.Marshal(map[string]any{"schema_version": 1, "subject_kind": "custom_area", "subject_id": area.ResourceID, "subject_revision": "1", "attributes": map[string]any{"future": []any{false, 0, nil, "ಕನ್ನಡ"}}})
		md, e := metadata.DecodeRecord(bytes.NewReader(raw))
		if e != nil {
			w.WriteHeader(503)
			return
		}
		record, e := meta.CreateAreaRecord(r.Context(), author, "rolling-new-metadata-0001", md)
		if e != nil {
			w.WriteHeader(503)
			return
		}
		prior, e := saved.Read(r.Context(), author, proof.Route, 0)
		if e != nil {
			w.WriteHeader(503)
			return
		}
		route, e := saved.Create(r.Context(), author, "rolling-new-route-0001", "After candidate activation", prior.Path)
		if e != nil {
			w.WriteHeader(503)
			return
		}
		vi, vs, _, _ := principal("upgrade-viewer").Authority()
		if e = authority.Grant(r.Context(), author, record.ResourceID, 1, vi, vs, []string{"read"}); e == nil {
			e = authority.Revoke(r.Context(), author, record.ResourceID, 1, vi, vs)
		}
		if e != nil {
			w.WriteHeader(503)
			return
		}
		p := userProof{Area: area.ResourceID, Metadata: record.ResourceID, Route: route.ResourceID, Path: prior.Path.SHA256(), Old: proof.Old, New: proof.New}
		write(t, "after-new.json", p)
		w.WriteHeader(204)
	})
	app := &http.Server{Addr: "127.0.0.1:" + port, Handler: mux, ReadHeaderTimeout: 3 * time.Second, ReadTimeout: 8 * time.Second, WriteTimeout: 10 * time.Second, IdleTimeout: 10 * time.Second}
	go func() {
		<-ctx.Done()
		drain, done := context.WithTimeout(context.Background(), 5*time.Second)
		defer done()
		_ = app.Shutdown(drain)
	}()
	if e = app.ListenAndServe(); e != nil && e != http.ErrServerClosed {
		t.Fatal("fixture listener")
	}
}

// Node's actual TypeScript ReleaseClient uses this owned byte-forwarder because
// the fixture network has no published host port. No responses are synthesized.
func TestHTTPBridge(t *testing.T) {
	if os.Getenv("MAPS_ROLLING_HTTP_BRIDGE") == "" {
		t.Skip("owned bridge only")
	}
	owned(t)
	var q struct {
		URL, Method, Body string
		Headers           map[string]string
	}
	if json.NewDecoder(io.LimitReader(os.Stdin, 1<<20)).Decode(&q) != nil {
		os.Exit(3)
	}
	if !strings.HasPrefix(q.URL, "http://127.0.0.1:8781/") && !strings.HasPrefix(q.URL, "http://127.0.0.1:8782/") {
		os.Exit(3)
	}
	r, e := http.NewRequest(q.Method, q.URL, strings.NewReader(q.Body))
	if e != nil {
		os.Exit(3)
	}
	for k, v := range q.Headers {
		r.Header.Set(k, v)
	}
	c := http.Client{Timeout: 5 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	response, e := c.Do(r)
	if e != nil {
		os.Exit(3)
	}
	defer response.Body.Close()
	raw, e := io.ReadAll(io.LimitReader(response.Body, 2<<20))
	if e != nil {
		os.Exit(3)
	}
	headers := map[string]string{}
	for k := range response.Header {
		headers[k] = response.Header.Get(k)
	}
	_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"status": response.StatusCode, "headers": headers, "body": raw})
	os.Exit(0)
}

func fetch(t *testing.T, method, url string, body []byte, headers map[string]string) (int, http.Header, []byte) {
	t.Helper()
	r, e := http.NewRequest(method, url, bytes.NewReader(body))
	must(t, e)
	for k, v := range headers {
		r.Header.Set(k, v)
	}
	c := http.Client{Timeout: 6 * time.Second}
	s, e := c.Do(r)
	must(t, e)
	defer s.Body.Close()
	raw, e := io.ReadAll(io.LimitReader(s.Body, 2<<20))
	must(t, e)
	return s.StatusCode, s.Header, raw
}

// Assert actual domain HTTP shape, unknown values/units, current revoked ACLs
// and body identity rather than merely comparing two possibly wrong outputs.
func checkPrivate(t *testing.T, port string, p userProof) {
	t.Helper()
	base := "http://127.0.0.1:" + port
	areaNeedle := "future"
	if p.Area == readProof(t, "user-rollback.json").Area {
		areaNeedle = "new_field"
	}
	for _, item := range []struct{ path, needle string }{{"areas/" + p.Area, areaNeedle}, {"metadata/records/" + p.Metadata, "future"}, {"saved-routes/" + p.Route, p.Path}} {
		status, h, raw := fetch(t, "GET", base+"/owner/api/v1/"+item.path, nil, nil)
		if status != 200 || h.Get("Cache-Control") != "private, no-store" || !bytes.Contains(raw, []byte(item.needle)) {
			t.Fatalf("private semantics %s status%d cache%s expectedfield%s", item.path, status, h.Get("Cache-Control"), item.needle)
		}
		if strings.HasPrefix(item.path, "areas/") && (!bytes.Contains(raw, []byte(`false`)) || !bytes.Contains(raw, []byte(`null`)) || !bytes.Contains(raw, []byte(`ಕನ್ನಡ`))) {
			t.Fatal("unknown/false/Unicode fields changed")
		}
		// The existing original area's viewer grant remains allowed; only the new
		// area and original/new metadata+route denied variants are asserted here.
		if p.Area != readProof(t, "user-rollback.json").Area || !strings.HasPrefix(item.path, "areas/") {
			status, h, _ = fetch(t, "GET", base+"/denied/api/v1/"+item.path, nil, nil)
			if status != 404 || h.Get("Cache-Control") != "private, no-store" {
				t.Fatal("current ACL changed", status)
			}
		}
	}
}
