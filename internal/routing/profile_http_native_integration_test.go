//go:build integration

package routing

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/releasegraph"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/routinggraph"
)

type profileObservedContext struct {
	context.Context
	entered chan struct{}
}

func (c profileObservedContext) Done() <-chan struct{} {
	select {
	case c.entered <- struct{}{}:
	default:
	}
	return c.Context.Done()
}

func profileHTTP(t *testing.T, ctx context.Context, pool *routinggraph.Pool, gate *routinggraph.ProfileGate, raw []byte, lease routinggraph.Lease, nativeCalls func() int32) {
	t.Helper()
	secret, _ := os.ReadFile("/secrets/operator_dsn")
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(secret)))
	if e != nil {
		t.Fatal("database connection")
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
	must := func(sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	secret, _ = os.ReadFile("/secrets/spatial_dsn")
	cfg, e := pgxpool.ParseConfig(strings.TrimSpace(string(secret)))
	if e != nil {
		t.Fatal("read config")
	}
	var sql string
	if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.ConnConfig.User, cfg.ConnConfig.Password).Scan(&sql); e != nil {
		t.Fatal(e)
	}
	must(sql)
	must(`GRANT maps_spatial TO ` + pgx.Identifier{cfg.ConnConfig.User}.Sanitize())
	cfg.MaxConns = 2
	db, e := pgxpool.NewWithConfig(ctx, cfg)
	if e != nil {
		t.Fatal(e)
	}
	defer db.Close()
	root, e := os.OpenRoot("/fixtures/coverage")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	manifests := map[string]json.RawMessage{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		manifests[role], e = root.ReadFile(role + "-manifest.json")
		if e != nil {
			t.Fatal(e)
		}
	}
	candidate, e := ingestion.ValidatePostal(ctx, root, manifests)
	if e != nil {
		t.Fatal(e)
	}
	const release = "00000000-0000-4000-8000-000000000904"
	if _, e = ingestion.StagePostal(ctx, admin, release, candidate); e != nil {
		t.Fatal(e)
	}
	must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
	must(`INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$1`, release)
	must(`INSERT INTO spatial.postal_coverage SELECT release_id,region_id,purpose,canonical FROM ingest.postal_coverage WHERE release_id=$1`, release)
	coverage, e := NewCandidateCoverage(ctx, db, release, lease.GraphRelease)
	if e != nil {
		t.Fatal(e)
	}
	logs := &routeLog{}
	rows := []map[string]any{}
	start := func(h http.Handler) *httptest.Server {
		s := httptest.NewTLSServer(server.HandlerWithTelemetry("routing", h, nil, httpapi.NewTelemetry("routing", logs)))
		t.Cleanup(s.Close)
		return s
	}
	h := ProfileCandidateHandler(pool, coverage, gate)
	entered, released := make(chan struct{}, 1), make(chan struct{}, 1)
	s := start(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("X-Cancel-Test") == "owned" {
			r = r.WithContext(profileObservedContext{r.Context(), entered})
			defer func() { released <- struct{}{} }()
		}
		h.ServeHTTP(w, r)
	}))
	request := func(s *httptest.Server, method, path, body string, status int, code string) json.RawMessage {
		t.Helper()
		req, _ := http.NewRequest(method, s.URL+path, strings.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("X-Request-ID", "profile-sensitive-canary")
		resp, e := s.Client().Do(req)
		if e != nil {
			t.Fatal(e)
		}
		data, e := io.ReadAll(resp.Body)
		resp.Body.Close()
		if e != nil || resp.StatusCode != status {
			t.Fatalf("%s status=%d want=%d body=%s err=%v", path, resp.StatusCode, status, data, e)
		}
		if resp.Header.Get("Cache-Control") != "no-store" {
			t.Fatal("no-store")
		}
		if code != "" {
			var envelope httpapi.ErrorEnvelope
			_ = json.Unmarshal(data, &envelope)
			if envelope.Error.Code != code || envelope.Error.RequestID != resp.Header.Get("X-Request-ID") {
				t.Fatal(string(data))
			}
		}
		rows = append(rows, map[string]any{"method": method, "path": strings.Split(path, "?")[0], "status": status, "body": json.RawMessage(data), "request_id": resp.Header.Get("X-Request-ID")})
		return data
	}
	t.Run("W04OnlyCertifiedProfilesAreAdvertised", func(t *testing.T) {
		data := request(s, "GET", "/api/v1/routes/capabilities", "", 200, "")
		var caps ProfileCandidateCapabilities
		if json.Unmarshal(data, &caps) != nil || caps.ProfileGate != gate.Release() || caps.GraphRelease != lease.GraphRelease || caps.LiveTraffic || caps.DepartureTime || !caps.FerryExclusion || len(caps.TruckDimensions) != 4 || caps.ProductionAdmitted {
			t.Fatal(string(data))
		}
		for _, mode := range caps.Modes {
			if mode.Available != (mode.Profile != "motorcycle" && mode.Profile != "transit") {
				t.Fatal(mode)
			}
		}
		missing := start(ProfileCandidateHandler(pool, coverage, nil))
		data = request(missing, "GET", "/api/v1/routes/capabilities", "", 200, "")
		_ = json.Unmarshal(data, &caps)
		for _, m := range caps.Modes {
			if m.Available {
				t.Fatal("nil certificate accepted")
			}
		}
	})
	var corpus struct {
		Cases []routinggraph.ProfileCase `json:"cases"`
	}
	if json.Unmarshal(raw, &corpus) != nil {
		t.Fatal("corpus")
	}
	body := func(c routinggraph.ProfileCase) string {
		q := map[string]any{"locations": c.Locations, "profile": c.Profile, "exclude_ferries": c.ExcludeFerries, "graph_release": lease.GraphRelease, "coverage_snapshot": coverage.id, "profile_gate": gate.Release()}
		if c.Vehicle != nil {
			q["vehicle"] = c.Vehicle
		}
		b, _ := json.Marshal(q)
		return string(b)
	}
	t.Run("P13ReleaseGraphAdapterBindsLiveCandidate", func(t *testing.T) {
		nativeReleaseGraphAdapter(t, ctx, pool, coverage, gate, lease, body(corpus.Cases[0]))
	})
	t.Run("W04AllCorpusRequestsPassCoveredHTTPSAPI", func(t *testing.T) {
		for _, c := range corpus.Cases {
			status, code := 200, ""
			if c.NoRoute {
				status, code = 422, "NO_ROUTE"
			}
			if c.AccessRejection {
				status, code = 422, "ROUTE_ACCESS_REJECTED"
			}
			data := request(s, "POST", "/api/v1/routes/calculate", body(c), status, code)
			if status == 200 {
				var v ProfileCandidateRoute
				if json.Unmarshal(data, &v) != nil || v.Profile != c.Profile || !v.CoverageValidated || v.ProductionAdmitted || v.ProfileGate != gate.Release() || v.CoverageSnapshot != coverage.id || len(v.ManeuverModes) != 1 || len(v.ManeuverModes[0]) != len(v.Legs[0].Maneuvers) {
					t.Fatal(c.ID, string(data))
				}
				expected, _ := (routinggraph.ProfileOptions{Profile: c.Profile, Vehicle: c.Vehicle, ExcludeFerries: c.ExcludeFerries}).Release(lease.GraphRelease)
				if v.ProfileRelease != expected {
					t.Fatal("profile fingerprint", c.ID)
				}
			}
		}
	})
	t.Run("StrongestPreferencesRespectNativeSourceLegality", func(t *testing.T) {
		nativePreferenceLegality(t, ctx, admin, db, pool, lease, gate, coverage, corpus.Cases)
	})
	base := body(corpus.Cases[0])
	t.Run("W04StrictControlsStaleReleaseAndProductIsolation", func(t *testing.T) {
		beforeInvalid := nativeCalls()
		for _, invalid := range []struct {
			body, code string
			status     int
		}{
			{`{}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":77.592,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":77.592},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":NaN,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":Infinity,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":1e309,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "UNSAFE_NUMBER", 422},
			{`{"locations":[{"lon":null,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":181,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":77.592,"lat":91},{"lon":77.608,"lat":12.97}],"profile":"car"}`, "MALFORMED_REQUEST", 400},
			{`{"locations":[{"lon":77.592,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car","profile":"truck"}`, "MALFORMED_REQUEST", 400},
			{base + `{}`, "MALFORMED_REQUEST", 400},
			{base + strings.Repeat(" ", 4097-len(base)), "PAYLOAD_TOO_LARGE", 413},
		} {
			request(s, "POST", "/api/v1/routes/calculate", invalid.body, invalid.status, invalid.code)
		}
		tooMany := corpus.Cases[0]
		tooMany.Locations = make([]routinggraph.Point, 17)
		for i := range tooMany.Locations {
			tooMany.Locations[i] = corpus.Cases[0].Locations[i%2]
		}
		request(s, "POST", "/api/v1/routes/calculate", body(tooMany), 400, "MALFORMED_REQUEST")
		if nativeCalls() != beforeInvalid {
			t.Fatal("invalid input reached native engine")
		}
		for _, size := range []int{4095, 4096} {
			request(s, "POST", "/api/v1/routes/calculate", base+strings.Repeat(" ", size-len(base)), 200, "")
		}
		if nativeCalls() <= beforeInvalid {
			t.Fatal("valid traffic did not reach real engine after input refusals")
		}
		for _, field := range []string{`"vehicle":null,`, `"exclude_ferries":null,`, `"profile_gate":"",`, `"profile_release":null,`, `"options":{"height_m":3},`, `"options":{"departure_time":"2026-10-20T12:00:00Z"},`, `"departure_time":"2026-10-20T12:00:00Z",`, `"options":{"ignore_access":true},`, `"options":{"speed_types":["current"]},`, `"EXCLUDE_FERRIES":true,`} {
			request(s, "POST", "/api/v1/routes/calculate", "{"+field+base[1:], 400, "MALFORMED_REQUEST")
		}
		for _, field := range []string{"profile_gate", "profile_release", "coverage_snapshot", "graph_release"} {
			var q map[string]any
			_ = json.Unmarshal([]byte(base), &q)
			q[field] = "sha256:" + strings.Repeat("0", 64)
			b, _ := json.Marshal(q)
			request(s, "POST", "/api/v1/routes/calculate", string(b), 409, "RELEASE_MISMATCH")
		}
		for _, mode := range []string{"motorcycle", "transit"} {
			request(s, "POST", "/api/v1/routes/calculate", strings.Replace(base, `"car"`, `"`+mode+`"`, 1), 422, "CAPABILITY_UNAVAILABLE")
		}
		request(s, "POST", "/api/v1/routes/calculate", strings.Replace(base, `"car"`, `"truck"`, 1), 400, "MALFORMED_REQUEST")
		request(s, "POST", "/api/v1/routes/calculate", `{"vehicle":{"height_m":2,"width_m":2,"length_m":6,"weight_kg":1000},`+base[1:], 400, "MALFORMED_REQUEST")
		for _, value := range []string{"3.001", "3.0000000000000001", "2.9999999999999999"} {
			unrepresentable := strings.Replace(base, `"car"`, `"truck"`, 1)
			request(s, "POST", "/api/v1/routes/calculate", `{"vehicle":{"height_m":`+value+`,"width_m":2,"length_m":6,"weight_kg":1000},`+unrepresentable[1:], 400, "MALFORMED_REQUEST")
		}
		missing := start(ProfileCandidateHandler(pool, coverage, nil))
		request(missing, "POST", "/api/v1/routes/calculate", base, 503, "PROFILE_UNAVAILABLE")
		product := start(Handler())
		request(product, "POST", "/api/v1/routes/calculate", `{"locations":[{"lon":77.592,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`, 503, "GRAPH_UNAVAILABLE")
		request(s, "GET", "/api/v1/routes/calculate", "", 405, "METHOD_NOT_ALLOWED")
		request(s, "GET", "/api/v1/routes/capabilities?costing=auto", "", 400, "MALFORMED_REQUEST")
	})
	if os.Getenv("MAPS_TEMPORAL_FIXTURE") == "owned-disposable" {
		t.Run("DepartureTimeNativeBoundariesAndStaticPublicContract", func(t *testing.T) { temporalBoundary(t, ctx, s, base, nativeCalls, request) })
	}
	t.Run("W04CancellationReleasesCapacityAndOutageDisablesCapabilities", func(t *testing.T) {
		a, e := db.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		b, e := db.Acquire(ctx)
		if e != nil {
			a.Release()
			t.Fatal(e)
		}
		cancelled, stop := context.WithCancel(ctx)
		req, _ := http.NewRequestWithContext(cancelled, "POST", s.URL+"/api/v1/routes/calculate", strings.NewReader(base))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("X-Cancel-Test", "owned")
		done := make(chan error, 1)
		go func() {
			response, e := s.Client().Do(req)
			if response != nil {
				response.Body.Close()
			}
			done <- e
		}()

		select {
		case <-entered:
		case <-time.After(time.Second):
			stop()
			a.Release()
			b.Release()
			t.Fatal("request did not enter bounded worker")
		}
		request(s, "POST", "/api/v1/routes/calculate", base, 429, "ROUTING_BUSY")
		stop()
		if <-done == nil {
			t.Fatal("cancelled request succeeded")
		}
		select {
		case <-released:
		case <-time.After(time.Second):
			a.Release()
			b.Release()
			t.Fatal("cancelled worker capacity retained")
		}
		a.Release()
		b.Release()
		request(s, "POST", "/api/v1/routes/calculate", base, 200, "")
		db.Close()
		data := request(s, "GET", "/api/v1/routes/capabilities", "", 200, "")
		var caps ProfileCandidateCapabilities
		_ = json.Unmarshal(data, &caps)
		for _, m := range caps.Modes {
			if m.Available {
				t.Fatal("closed coverage DB still advertised")
			}
		}
		request(s, "POST", "/api/v1/routes/calculate", base, 503, "COVERAGE_UNAVAILABLE")
	})
	for _, secret := range []string{"77.592", "12.97", "profile-sensitive-canary"} {
		if strings.Contains(logs.snapshot(), secret) {
			t.Fatal("sensitive telemetry")
		}
	}
	f, e := os.Create("/results/http.jsonl")
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	for _, row := range rows {
		if e = json.NewEncoder(f).Encode(row); e != nil {
			t.Fatal(e)
		}
	}
	if t.Failed() {
		return
	}
	t.Logf("profile_https_observations=%d", len(rows))
}

func releaseGraphDigest(value string) string {
	sum := sha256.Sum256([]byte(value))
	return hex.EncodeToString(sum[:])
}

// nativeReleaseGraphAdapter uses the same owned Valhalla, complete profile
// corpus and PostGIS coverage as the surrounding P09 profile proof. It adds no
// second routing API or fixture: the release adapter simply projects the
// existing candidate handler under its two public operation names.
func nativeReleaseGraphAdapter(t *testing.T, ctx context.Context, pool *routinggraph.Pool, coverage *Coverage, gate *routinggraph.ProfileGate, lease routinggraph.Lease, directionBody string) {
	t.Helper()
	candidate := releasegraph.Context{GraphRelease: lease.GraphRelease, ProfileRelease: lease.ProfileRelease, CoverageSnapshot: coverage.id, ProfileGate: gate.Release()}
	payloads, err := releasegraph.DescriptorPayloads(candidate)
	if err != nil {
		t.Fatal(err)
	}
	components := map[string]releases.Ref{}
	for _, kind := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		components[kind] = releases.Ref{Release: "native_" + kind, SHA256: releaseGraphDigest(kind)}
	}
	manifest := releases.Manifest{Version: 1, Name: "native_release_graph", Components: components, SkewEvidenceSHA256: releaseGraphDigest("native-release-graph-skew")}
	requires := map[string][]string{
		"profiles": {},
		"graph":    {"map_source", "profiles", "coverage"},
		"bindings": {"graph", "profiles", "metadata"},
		"controls": {"graph", "profiles", "bindings"},
	}
	descriptors := map[string][]byte{}
	for _, kind := range []string{"profiles", "graph", "bindings", "controls"} {
		artifact := releases.Artifact{Version: 1, Kind: kind, Release: manifest.Components[kind].Release, PayloadSHA256: releaseGraphDigest(string(payloads[kind])), Requires: map[string]releases.Ref{}}
		for _, dependency := range requires[kind] {
			artifact.Requires[dependency] = manifest.Components[dependency]
		}
		raw, err := json.Marshal(artifact)
		if err != nil {
			t.Fatal(err)
		}
		descriptors[kind] = raw
		ref := manifest.Components[kind]
		ref.SHA256 = releaseGraphDigest(string(raw))
		manifest.Components[kind] = ref
	}
	adapter, err := releasegraph.New(ctx, releasegraph.Config{
		Manifest:    manifest,
		Descriptors: descriptors,
		Context:     candidate,
		Handler:     DirectionsCandidateHandler(pool, coverage, gate),
		Probe: func(probe context.Context) (routinggraph.Proof, error) {
			pinned, err := pool.Pin(candidate.GraphRelease)
			if err != nil {
				return routinggraph.Proof{}, err
			}
			return pinned.Check(probe)
		},
	})
	if err != nil {
		t.Fatal(err)
	}
	backend := adapter.Backend()
	capabilities := httptest.NewRecorder()
	backend.Handler.ServeHTTP(capabilities, httptest.NewRequest(http.MethodGet, "/capabilities", nil))
	if capabilities.Code != http.StatusOK || !strings.Contains(capabilities.Body.String(), candidate.CoverageSnapshot) || !strings.Contains(capabilities.Body.String(), candidate.ProfileGate) {
		t.Fatalf("capabilities=%d %s", capabilities.Code, capabilities.Body.String())
	}
	directions := httptest.NewRecorder()
	directionRequest := httptest.NewRequest(http.MethodPost, "/directions", strings.NewReader(directionBody))
	directionRequest.Header.Set("Content-Type", "application/json")
	backend.Handler.ServeHTTP(directions, directionRequest)
	var result DirectionSet
	if directions.Code != http.StatusOK || json.Unmarshal(directions.Body.Bytes(), &result) != nil || len(result.Routes) == 0 || result.CoverageSnapshot != candidate.CoverageSnapshot || result.ProfileGate != candidate.ProfileGate || result.Routes[0].GraphRelease != candidate.GraphRelease {
		t.Fatalf("directions=%d %s", directions.Code, directions.Body.String())
	}
	for _, path := range []string{"/api/v1/routes/directions", "/directions?unexpected=1", "/private"} {
		w := httptest.NewRecorder()
		backend.Handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if w.Code != http.StatusNotFound {
			t.Fatalf("path=%s status=%d", path, w.Code)
		}
	}
	backend.Close()
	closed := httptest.NewRecorder()
	backend.Handler.ServeHTTP(closed, httptest.NewRequest(http.MethodGet, "/capabilities", nil))
	if closed.Code != http.StatusServiceUnavailable {
		t.Fatal("closed adapter served", closed.Code)
	}
}
