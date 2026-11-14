//go:build integration

package releasepool_test

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"strconv"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/releasegraph"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releasepostal"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/releasesearch"
	"mapsservice.local/maps/internal/releasetiles"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/searchindex"
)

// Actual successor discovery/native namespace. The remote URL and configure
// control exist only in this owned integration executable, never product code.
func TestNativeSearchSkewPeer(t *testing.T) {
	if os.Getenv("MAPS_SEARCH_SKEW") != "owned-disposable" {
		t.Skip("owned skew fixture only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Minute)
	defer cancel()
	admin, e := pgx.Connect(ctx, "host=/var/run/postgresql user=nominatim dbname=maps sslmode=disable")
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Fixtures(ctx, admin, true); e != nil {
		t.Fatal(e)
	}
	must := func(q string, args ...any) {
		if _, e := admin.Exec(ctx, q, args...); e != nil {
			t.Fatal(e)
		}
	}
	must(`GRANT maps_spatial TO "www-data"`)
	must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, compositionReleaseID)
	must(`INSERT INTO spatial.postal_coverage VALUES($1,'skew','product_supported',public.ST_GeomFromText('MULTIPOLYGON(((77.58 12.96,77.62 12.96,77.62 13,77.58 13,77.58 12.96)))',4326))`, compositionReleaseID)
	root, e := os.OpenRoot("/candidate")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	index, e := searchindex.Verify(ctx, root)
	if e != nil {
		t.Fatal(e)
	}
	acquired, e := os.OpenRoot("/acquired")
	if e != nil {
		t.Fatal(e)
	}
	defer acquired.Close()
	source, _ := acquired.ReadFile("source-manifest.json")
	config, _ := acquired.ReadFile("osm-config.json")
	input, e := ingestion.ValidateOSM(ctx, acquired, source, config)
	if e != nil {
		t.Fatal(e)
	}
	if e = discovery.BuildCandidate(ctx, admin, compositionReleaseID, compositionReleaseID, input, root); e != nil {
		t.Fatal(e)
	}
	db, e := pgxpool.New(ctx, "host=/var/run/postgresql user=www-data dbname=maps sslmode=disable pool_max_conns=2")
	if e != nil {
		t.Fatal(e)
	}
	defer db.Close()
	store, e := discovery.New(db, compositionReleaseID, index.Release, bytes.Repeat([]byte{47}, 32))
	if e != nil {
		t.Fatal(e)
	}
	binding, e := store.Binding(ctx)
	if e != nil {
		t.Fatal(e)
	}
	var mu sync.RWMutex
	var adapter *releasesearch.Adapter
	mux := http.NewServeMux()
	mux.HandleFunc("GET /binding", func(w http.ResponseWriter, r *http.Request) {
		_ = json.NewEncoder(w).Encode(map[string]any{"index": index, "binding": binding})
	})
	mux.HandleFunc("POST /configure", func(w http.ResponseWriter, r *http.Request) {
		var config struct {
			Manifest    releases.Manifest
			Descriptors map[string][]byte
		}
		if json.NewDecoder(io.LimitReader(r.Body, 1<<20)).Decode(&config) != nil {
			w.WriteHeader(400)
			return
		}
		a, e := releasesearch.New(r.Context(), releasesearch.Config{Manifest: config.Manifest, Descriptors: config.Descriptors, Store: store, Native: discovery.Native{Root: root, Expected: index.Release}})
		if e != nil {
			w.WriteHeader(503)
			return
		}
		mu.Lock()
		adapter = a
		mu.Unlock()
		w.WriteHeader(204)
	})
	mux.HandleFunc("GET /probe", func(w http.ResponseWriter, r *http.Request) {
		mu.RLock()
		a := adapter
		mu.RUnlock()
		if a == nil || a.Backend().Probe(r.Context()) != nil {
			w.WriteHeader(503)
			return
		}
		w.WriteHeader(204)
	})
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		mu.RLock()
		a := adapter
		mu.RUnlock()
		if a == nil {
			w.WriteHeader(503)
			return
		}
		a.Backend().Handler.ServeHTTP(w, r)
	})
	listener, e := net.Listen("tcp", "0.0.0.0:8782")
	if e != nil {
		t.Fatal(e)
	}
	server := &http.Server{Handler: mux, ReadHeaderTimeout: 3 * time.Second}
	defer server.Close()
	mux.HandleFunc("POST /_fixture/stop", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(204)
		go func() { time.Sleep(50 * time.Millisecond); _ = server.Close() }()
	})
	timer := time.AfterFunc(4*time.Minute, func() { _ = server.Close() })
	defer timer.Stop()
	if e = server.Serve(listener); e != http.ErrServerClosed {
		t.Fatal(e)
	}
}

func serveSearchSkew(t *testing.T, ctx context.Context, admin *pgx.Conn, db *pgxpool.Pool, graphContext releasegraph.Context, graphPool *routinggraph.Pool, nativeHandler http.Handler, store *discovery.Store, binding discovery.Binding, postalStore *postal.Store, postalBinding postal.Binding, index searchindex.Manifest, searchRoot *os.Root) {
	t.Helper()
	client := &http.Client{Timeout: 20 * time.Second}
	peer := os.Getenv("MAPS_SKEW_PEER")
	response, e := client.Get(peer + "/binding")
	if e != nil {
		t.Fatal(e)
	}
	var remote struct {
		Index   searchindex.Manifest `json:"index"`
		Binding discovery.Binding    `json:"binding"`
	}
	e = json.NewDecoder(response.Body).Decode(&remote)
	response.Body.Close()
	if e != nil || remote.Index.Release == index.Release {
		t.Fatal("successor actual index identity", e)
	}
	review, _ := os.ReadFile("/skew-review.json")
	var oracle struct {
		S1 string `json:"s1_source_sha256"`
		S2 string `json:"s2_source_sha256"`
	}
	if json.Unmarshal(review, &oracle) != nil || oracle.S1 != index.Files["source.osm"] || oracle.S2 != remote.Index.Files["source.osm"] {
		t.Fatal("actual source skew lineage")
	}
	execSQL := func(query string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, query, args...); err != nil {
			t.Fatal("owned source admission fixture", err)
		}
	}
	execSQL(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved)
		VALUES('urn:startup-fixture','author','editor',true),('urn:startup-fixture','publisher','publisher',true)`)
	mapSource, e := os.ReadFile("/skew-map-source.osm")
	if e != nil || compositionDigest(mapSource) != oracle.S2 {
		t.Fatal("basemap source bytes do not match the archived lineage", e)
	}
	localSource, e := searchRoot.ReadFile("source.osm")
	if e != nil || compositionDigest(localSource) != oracle.S1 {
		t.Fatal("first search source bytes do not match the index", e)
	}
	registry := releases.Store{DB: db, Engineering: true}
	manager, e := releasepool.New(registry, 10*time.Minute, 20*time.Second)
	if e != nil {
		t.Fatal(e)
	}
	hashes := []string{}
	manifests := []releases.Manifest{}
	for number := 0; number < 2; number++ {
		idx, b := index, binding
		if number == 1 {
			idx, b = remote.Index, remote.Binding
		}
		manifest, descriptors, payloads := compositionManifest(t, graphContext, idx, b, postalBinding)
		payloads["map_source"], payloads["search_source"] = mapSource, localSource
		if number == 1 {
			payloads["search_source"] = mapSource
		}
		manifest.Name = []string{"search_s1_tiles_t2", "search_s2_tiles_t2"}[number]
		manifest.MaxSourceSkewSeconds = 86400
		manifest.SkewEvidenceSHA256 = compositionDigest(review)
		// Bind actual source SHA payloads and explicit independent source clocks;
		// update every dependency ref in topological order before adapter warming.
		for _, kind := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_png", "sprite_json", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
			var a releases.Artifact
			if json.Unmarshal(descriptors[kind], &a) != nil {
				t.Fatal("descriptor")
			}
			if kind == "map_source" {
				a.PayloadSHA256 = oracle.S2
				a.SourceTime = "2026-10-26T00:00:00Z"
			}
			if kind == "search_source" {
				a.PayloadSHA256 = idx.Files["source.osm"]
				a.SourceTime = "2026-10-25T00:00:00Z"
				if number == 1 {
					a.SourceTime = "2026-10-26T00:00:00Z"
				}
			}
			for dependency := range a.Requires {
				a.Requires[dependency] = manifest.Components[dependency]
			}
			raw, _ := json.Marshal(a)
			descriptors[kind] = raw
			ref := manifest.Components[kind]
			ref.SHA256 = compositionDigest(raw)
			manifest.Components[kind] = ref
		}
		verified := decodeCompositionDescriptors(t, descriptors)
		if e := releases.Compatible(manifest, verified); e != nil {
			t.Fatal(e)
		}
		narrow := func(kinds ...string) map[string][]byte {
			out := map[string][]byte{}
			for _, k := range kinds {
				out[k] = descriptors[k]
			}
			return out
		}
		graph, e := releasegraph.New(ctx, releasegraph.Config{Manifest: manifest, Descriptors: narrow("graph", "profiles", "bindings", "controls"), Context: graphContext, Handler: nativeHandler, Probe: func(ctx context.Context) (routinggraph.Proof, error) {
			lease, e := graphPool.Pin(graphContext.GraphRelease)
			if e != nil {
				return routinggraph.Proof{}, e
			}
			return lease.Check(ctx)
		}})
		if e != nil {
			t.Fatal(e)
		}
		tiles, e := releasetiles.New(ctx, releasetiles.Config{Manifest: manifest, Descriptors: narrow("tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"), MapDirectory: "/tiles/snapshot", AssetsDirectory: "/tiles/assets", MartinURL: os.Getenv("MAPS_RELEASE_COMPOSITION_MARTIN"), PublicURL: os.Getenv("MAPS_RELEASE_WORKSPACE_ORIGIN") + os.Getenv("MAPS_POOL_BASE")})
		if e != nil {
			t.Fatal(e)
		}
		postalAdapter, e := releasepostal.New(ctx, releasepostal.Config{Manifest: manifest, Descriptors: narrow("coverage", "postal", "adjacency"), Store: postalStore})
		if e != nil {
			t.Fatal(e)
		}
		for kind, raw := range descriptors {
			execSQL(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256)
				VALUES($1,$2,$3,$4,true,true,$5) ON CONFLICT(sha256) DO NOTHING`, manifest.Components[kind].SHA256, raw, payloads[kind], verified[kind].PayloadSHA256, manifest.SkewEvidenceSHA256)
		}
		suffix := strconv.Itoa(number)
		prepared, err := registry.Prepare(ctx, startupPrincipal("author"), "skew-prepare-000"+suffix, manifest)
		if err != nil {
			t.Fatal("prepare actual source pair", err)
		}
		admitted, err := registry.Review(ctx, startupPrincipal("publisher"), "skew-admit-00000"+suffix, prepared.SHA256, prepared.CandidateRevision, true, manifest.SkewEvidenceSHA256)
		if err != nil {
			t.Fatal("admit actual source pair", err)
		}
		hash := admitted.SHA256
		var search releasepool.Backend
		if number == 0 {
			a, e := releasesearch.New(ctx, releasesearch.Config{Manifest: manifest, Descriptors: narrow("search", "poi"), Store: store, Native: discovery.Native{Root: searchRoot, Expected: index.Release}})
			if e != nil {
				t.Fatal(e)
			}
			search = a.Backend()
		} else {
			raw, _ := json.Marshal(map[string]any{"Manifest": manifest, "Descriptors": narrow("search", "poi")})
			response, e := client.Post(peer+"/configure", "application/json", bytes.NewReader(raw))
			if e != nil {
				t.Fatal(e)
			}
			response.Body.Close()
			if response.StatusCode != 204 {
				t.Fatal("successor adapter configuration refused")
			}
			u, _ := url.Parse(peer)
			proxy := httputil.NewSingleHostReverseProxy(u)
			search = releasepool.Backend{Components: map[string]releases.Ref{"search": manifest.Components["search"], "poi": manifest.Components["poi"]}, Handler: proxy, Probe: func(ctx context.Context) error {
				req, _ := http.NewRequestWithContext(ctx, "GET", peer+"/probe", nil)
				res, e := client.Do(req)
				if e != nil {
					return e
				}
				res.Body.Close()
				if res.StatusCode != 204 {
					return releasepool.ErrUnavailable
				}
				return nil
			}}
		}
		tileBackend := tiles.Backend()
		tileBackend.SourceTime, search.SourceTime = verified["map_source"].SourceTime, verified["search_source"].SourceTime
		if e := manager.Warm(ctx, hash, map[string]releasepool.Backend{"graph": graph.Backend(), "tiles": tileBackend, "search": search, "postal": postalAdapter.Backend()}); e != nil {
			t.Fatal(e)
		}
		hashes = append(hashes, hash)
		manifests = append(manifests, manifest)
	}
	publish := func(call context.Context, hash string) (releases.Receipt, error) {
		current, err := registry.Current(call)
		if err != nil {
			return releases.Receipt{}, err
		}
		return registry.Switch(call, startupPrincipal("publisher"), "search-skew-publish-"+strconv.FormatInt(current.Revision, 10), hash, current.Revision, false)
	}
	if _, err := publish(ctx, hashes[1]); err != nil {
		t.Fatal("establish initial matched-source release", err)
	}

	handler, e := manager.Handler(os.Getenv("MAPS_POOL_BASE"))
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile("/results/search-skew-manifests.json", mustSkewJSON(map[string]any{"manifests": manifests, "hashes": hashes, "review_sha256": compositionDigest(review), "old_binding": binding, "new_binding": remote.Binding}), 0600); e != nil {
		t.Fatal(e)
	}
	wrapped := http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		if req.URL.Path == "/_fixture/skew" && req.Method == "POST" {
			switch req.URL.Query().Get("set") {
			case "s1", "s2":
				n := 0
				if req.URL.Query().Get("set") == "s2" {
					n = 1
				}
				receipt, err := publish(req.Context(), hashes[n])
				if err != nil {
					t.Error("publish actual source pair", err)
					w.WriteHeader(503)
					return
				}
				_ = json.NewEncoder(w).Encode(map[string]any{"release": receipt.SHA256, "revision": receipt.ActiveRevision, "event": receipt.EventID})
			case "over-limit":
				call := req.Context()
				before, err := registry.Current(call)
				if err != nil || before.SHA256 != hashes[0] {
					t.Error("missing active allowed skew set", err)
					w.WriteHeader(503)
					return
				}
				count := func() int {
					var rows int
					if err := db.QueryRow(call, `SELECT count(*) FROM platform.release_events`).Scan(&rows); err != nil {
						t.Error("publication inventory", err)
						return -1
					}
					return rows
				}
				events := count()
				over := manifests[0]
				over.Name = "search_s1_tiles_t2_over_limit"
				over.MaxSourceSkewSeconds--
				_, rejected := registry.Prepare(call, startupPrincipal("author"), "skew-over-limit-0001", over)
				after, err := registry.Current(call)
				if !errors.Is(rejected, releases.ErrCompatibility) || err != nil || before.SHA256 != after.SHA256 || before.Revision != after.Revision || events < 0 || count() != events {
					t.Error("over-limit candidate changed durable serving state", rejected, err)
					w.WriteHeader(503)
					return
				}
				w.WriteHeader(409)
				_ = json.NewEncoder(w).Encode(map[string]any{"reason": "source_skew_limit", "observed_seconds": manifests[0].MaxSourceSkewSeconds, "limit_seconds": over.MaxSourceSkewSeconds, "active": after.SHA256, "revision": after.Revision, "events": events})
			default:
				w.WriteHeader(400)
			}
			return
		}
		if req.URL.Path == "/_fixture/skew-review" {
			_ = json.NewEncoder(w).Encode(map[string]any{"review": json.RawMessage(review), "hashes": hashes, "old_binding": binding, "new_binding": remote.Binding})
			return
		}
		handler.ServeHTTP(w, req)
	})
	serveCompositionWorkspace(t, wrapped, nil, hashes[0], os.Getenv("MAPS_POOL_BASE"), nil)
}
func mustSkewJSON(v any) []byte {
	raw, e := json.MarshalIndent(v, "", "  ")
	if e != nil {
		panic(e)
	}
	return raw
}
