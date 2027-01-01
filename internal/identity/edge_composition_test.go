package identity_test

import (
	"go/ast"
	"go/parser"
	"go/token"
	"io"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync/atomic"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/privaterouting"
	"mapsservice.local/maps/internal/relations"
	"mapsservice.local/maps/internal/releaseadmin"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/savedroutes"
)

// These tests drive the production edge compositions (internal/edge) behind the
// real Java guard. Each body-accepting route must refuse a declared oversize
// body before identity, and must admit a body of exactly its domain limit.

type bodyRoute struct {
	pattern string // as mounted in internal/edge
	limit   int64  // the owning domain's constant
}

var bodyRoutes = []bodyRoute{
	{"/api/v1/areas", areas.RequestBytes},
	{"/api/v1/areas/", areas.RequestBytes},
	{"POST /api/v1/places", httpapi.ObjectBytes},
	{"PUT /api/v1/places/{id}", httpapi.ObjectBytes},
	{"POST /api/v1/places/{id}/archive", httpapi.ObjectBytes},
	{"POST /api/v1/places/{id}/restore", httpapi.ObjectBytes},
	{"/api/v1/area-editor/import", areas.RequestBytes},
	{"/api/v1/area-editor/validate", areas.RequestBytes},
	{"/api/v1/area-editor/repair", areas.RequestBytes},
	{"POST /api/v1/metadata/records", metadata.RecordBytes},
	{"PUT /api/v1/metadata/records/{id}", metadata.RecordBytes},
	{"POST /api/v1/metadata/records/{id}/publish", metadata.RecordBytes},
	{"POST /api/v1/metadata/records/{id}/withdraw", metadata.RecordBytes},
	{"POST /api/v1/metadata/templates", metadata.RecordBytes},
	{"PUT /api/v1/metadata/templates/{id}", metadata.RecordBytes},
	{"POST /api/v1/metadata/templates/{id}/retire", metadata.RecordBytes},
	{"POST /api/v1/spatial/relations", relations.ByteLimit},
	{"POST /api/v1/resource-grants/{kind}/{id}", httpapi.ObjectBytes},
	{"POST /api/v1/resources/{id}/export-jobs", httpapi.EmptyBodyBytes},
	{"POST /api/v1/resource-jobs/{id}/execute", httpapi.EmptyBodyBytes},
	{"POST /api/v1/saved-routes", httpapi.ObjectBytes},
	{"POST /api/v1/saved-routes/{id}/name", httpapi.ObjectBytes},
	{"POST /api/v1/saved-routes/{id}/path", httpapi.ObjectBytes},
	{"POST /api/v1/saved-routes/{id}/archive", httpapi.ObjectBytes},
	{"POST /api/v1/saved-routes/{id}/restore", httpapi.ObjectBytes},
	{"POST /api/v1/saved-routes/{id}/annotations/{note}/remove", httpapi.ObjectBytes},
	{"POST /api/v1/saved-routes/{id}/annotations", savedroutes.AnnotationBytes},
	{"POST /api/v1/roads/preview", httpapi.RoadObjectBytes},
	{"POST /api/v1/roads/sections", httpapi.RoadObjectBytes},
	{"POST /api/v1/road-metadata/records", metadata.RecordBytes},
	{"PUT /api/v1/road-metadata/records/{id}", metadata.RecordBytes},
	{"POST /api/v1/road-metadata/templates", metadata.RecordBytes},
	{"PUT /api/v1/road-metadata/templates/{id}", metadata.RecordBytes},
	{"POST /api/v1/road-metadata/templates/{id}/retire", metadata.RecordBytes},
	{"POST /api/v1/road-metadata/records/{id}/publish", metadata.RecordBytes},
	{"POST /api/v1/road-metadata/records/{id}/withdraw", metadata.RecordBytes},
	{"POST /api/v1/releases/candidates", releases.MaxManifestBytes},
	{"POST /api/v1/releases/candidates/{sha}/review", httpapi.ObjectBytes},
	{"POST /api/v1/releases/active", httpapi.ObjectBytes},
	{"POST /api/v1/catalogue/candidates", catalogue.MaxBundleBytes},
	{"POST /api/v1/catalogue/candidates/{id}/jobs", httpapi.ObjectBytes},
	{"POST /api/v1/catalogue/candidates/{id}/jobs/{job}/steps", httpapi.ObjectBytes},
	{"POST /api/v1/catalogue/candidates/{id}/jobs/{job}/reviews", httpapi.ObjectBytes},
	{"POST /api/v1/catalogue/candidates/{id}/review", httpapi.ObjectBytes},
	{"POST /api/v1/catalogue/active", httpapi.ObjectBytes},
}

// Private read-only representations and derivatives (P15-T005). Each must be
// mounted behind the guard: an anonymous request is refused without authority.
var privateReadRoutes = []string{
	"GET /api/v1/areas/overlay/{z}/{x}/{y}",
	"GET /api/v1/places",
	"GET /api/v1/places/{id}",
	"GET /api/v1/metadata/areas/{id}",
	"GET /api/v1/metadata/records/{id}",
	"GET /api/v1/metadata/records/{id}/{revision}",
	"GET /api/v1/metadata/records/{id}/history",
	"GET /api/v1/metadata/templates",
	"GET /api/v1/metadata/templates/{id}/{revision}",
	"GET /api/v1/inspection/areas/{id}/{revision}",
	"GET /api/v1/resources",
	"GET /api/v1/search/resources",
	"GET /api/v1/resources/{id}",
	"GET /api/v1/resources/{id}/history",
	"GET /api/v1/resources/{id}/export",
	"GET /api/v1/resources/{id}/tiles/{z}/{x}/{y}",
	"GET /api/v1/resource-jobs",
	"GET /api/v1/resource-jobs/{id}",
	"GET /api/v1/resource-jobs/{id}/download",
	"GET /api/v1/saved-routes/{id}",
	"GET /api/v1/saved-routes/{id}/revisions/{revision}",
	"GET /api/v1/roads/catalog",
	"GET /api/v1/roads/catalog/{id}",
	"GET /api/v1/roads/sections/{id}",
	"GET /api/v1/road-metadata/sections/{id}",
	"GET /api/v1/road-metadata/records/{id}",
	"GET /api/v1/road-metadata/records/{id}/{revision}",
	"GET /api/v1/road-metadata/templates",
	"GET /api/v1/road-metadata/templates/{id}/{revision}",
	"GET /api/v1/inspection/saved-routes/{id}/{revision}",
	"GET /api/v1/inspection/road-sections/{id}/{revision}",
	"GET /api/v1/inspection/routes/{selection}/{alternative}",
	"GET /api/v1/inspection/saved-route-roads/{id}/{revision}",
	"GET /api/v1/catalogue/candidates",
	"GET /api/v1/catalogue/reviews",
	"GET /api/v1/catalogue/candidates/{id}",
	"GET /api/v1/catalogue/candidates/{id}/jobs",
}

// Routes mounted in internal/edge that are deliberately outside these two
// guard-matrix tables, with the reason.
var otherMountedRoutes = map[string]string{
	"GET /api/v1/metadata/public/{id}":                               "published public projection with no cookie access",
	"POST /api/v1/machine/resource-jobs/{id}/execute":                "machine mTLS wrapper, mounted only when reviewed machine exports are enabled",
	"GET /api/v1/inspection/public-routes/{selection}/{alternative}": "public reader with no cookie access, mounted only with reviewed road publication",
	"/api/v1/auth/":                      "Java adapter session endpoints; pre-identity by design, bodies capped by DecodeObject (httpapi.ObjectBytes)",
	"/api/v1/maps-session/":              "Java adapter session endpoints; pre-identity by design, bodies capped by DecodeObject (httpapi.ObjectBytes)",
	"/api/v1/auth/session":               "GET-only unavailable session stub when no identity adapter is configured",
	"/api/v1/maps-session/session":       "GET-only unavailable session stub when no identity adapter is configured",
	"/api/v1/capabilities":               "public GET capability document",
	"GET /api/v1/catalogue":              "anonymous active public layer catalogue (catalogue.Store.Public), no cookie access",
	"/api/v1/resources":                  "HandlerWithResources caller-supplied adapter; production passes nil",
	"/api/v1/resources/":                 "HandlerWithResources caller-supplied adapter; production passes nil",
	"/api/v1/search/resources":           "HandlerWithResources caller-supplied adapter; production passes nil",
	"/api/v1/resource-jobs/":             "HandlerWithResources caller-supplied adapter; production passes nil",
	"/api/v1/machine/resource-jobs/":     "HandlerWithResources caller-supplied adapter; production passes nil",
	"/api/v1/marketplace/":               "relay with its own exact list (marketplace.routes); its matrix is services_composition_test.go",
	"/api/v1/chat/":                      "relay with its own exact list (marketplace.routes); its matrix is services_composition_test.go",
	"/api/v1/marketplace/map-places":     "answers 404 to every method but GET, and to GET without a services door",
	"GET /api/v1/marketplace/map-places": "public places that can be booked (businessplaces), no cookie access",
}

// Heavy route operations proxied by edge.HandlerWithHeavyAdmission. Limits are
// ApiGateway MapsGatewayFilter's per-operation envelope (route-calculate and
// route-directions 4096; analysis-* 1048576); editor routes need a verified actor.
var heavyRouteOracle = []struct {
	pattern string
	limit   int64
	editor  bool
}{
	{"POST /api/v1/routes/calculate", 4096, false},
	{"POST /api/v1/routes/directions", 4096, false},
	{"POST /api/v1/routes/matrix", 1048576, false},
	{"POST /api/v1/routes/match", 1048576, false},
	{"POST /api/v1/routes/isochrones", 1048576, false},
	{"POST /api/v1/routes/optimise", 1048576, false},
	{"POST /api/v1/routes/elevation", 1048576, false},
	{"POST /api/v1/editor-routes/calculate", 4096, true},
	{"POST /api/v1/editor-routes/directions", 4096, true},
	{"POST /api/v1/editor-routes/matrix", 1048576, true},
	{"POST /api/v1/editor-routes/match", 1048576, true},
	{"POST /api/v1/editor-routes/isochrones", 1048576, true},
	{"POST /api/v1/editor-routes/optimise", 1048576, true},
	{"POST /api/v1/editor-routes/elevation", 1048576, true},
}

var heavyReadOracle = []string{"GET /api/v1/routes/capabilities", "GET /api/v1/routes/analyses/capabilities"}

const anID = "11111111-1111-4111-8111-111111111111"

func concrete(pattern string) (method, path string) {
	method, path = http.MethodPost, pattern
	if m, p, ok := strings.Cut(pattern, " "); ok {
		method, path = m, p
	}
	if path == "/api/v1/areas/" {
		path += anID
	}
	return method, strings.NewReplacer("{id}", anID, "{note}", anID, "{kind}", "area", "{revision}", "1",
		"{z}", "0", "{x}", "0", "{y}", "0", "{selection}", strings.Repeat("a", 64), "{alternative}", "0", "{sha}", strings.Repeat("a", 64), "{job}", anID).Replace(path)
}

// compositions are the two production handler chains; mount routes conditional
// on runtime configuration so the whole route set is exercised.
func compositions(t *testing.T, fx identity.EdgeFixture) []http.Handler {
	t.Helper()
	repo := &areas.Repository{Authority: access.Store{DB: &pgxpool.Pool{}}, RecordPublication: true}
	routing := &privaterouting.Runtime{Roads: &roads.Store{}, RoadInspection: &roads.Store{}, ReviewedRoadPublication: true}
	return []http.Handler{
		edge.HandlerWithAreasAndRoutingSearch(fx.Adapter, repo, "https://maps.test", nil),
		edge.HandlerWithRouting(fx.Adapter, routing, http.NotFoundHandler()),
		edge.HandlerWithReleaseAdmin(fx.Adapter, &releaseadmin.Runtime{Releases: releases.Store{DB: &pgxpool.Pool{}}, Catalogue: catalogue.Store{DB: &pgxpool.Pool{}}}, http.NotFoundHandler()),
	}
}

// serve sends r to whichever composition mounts it; an unmounted route is a
// test failure, not a silent pass.
func serve(t *testing.T, handlers []http.Handler, newRequest func() *http.Request) *httptest.ResponseRecorder {
	t.Helper()
	for _, h := range handlers {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, newRequest())
		if w.Code != http.StatusNotFound {
			return w
		}
	}
	t.Fatal("route is not mounted by any edge composition")
	return nil
}

type countedZeros struct {
	remaining int64
	read      *atomic.Int64
}

func (c *countedZeros) Read(p []byte) (int, error) {
	if c.remaining <= 0 {
		return 0, io.EOF
	}
	if int64(len(p)) > c.remaining {
		p = p[:c.remaining]
	}
	clear(p)
	c.remaining -= int64(len(p))
	c.read.Add(int64(len(p)))
	return len(p), nil
}
func (*countedZeros) Close() error { return nil }

func TestEdgeBodyRoutesApplyDomainLimitBeforeIdentity(t *testing.T) {
	fx := identity.NewEdgeFixture(t)
	handlers := compositions(t, fx)
	for _, route := range bodyRoutes {
		for _, tc := range []struct {
			name   string
			size   int64
			status int
		}{
			// Anonymous at exactly the limit: admission passes, identity refuses.
			{"exact-limit", route.limit, http.StatusUnauthorized},
			// Signed in, one byte over: refused before identity is consulted.
			{"declared-overflow", route.limit + 1, http.StatusRequestEntityTooLarge},
		} {
			t.Run(route.pattern+"/"+tc.name, func(t *testing.T) {
				method, path := concrete(route.pattern)
				var read atomic.Int64
				cookie := fx.Cookie
				if tc.status == http.StatusUnauthorized {
					cookie = ""
				}
				before := fx.AuthorityCalls()
				w := serve(t, handlers, func() *http.Request {
					r := fx.Request(method, path, cookie)
					r.Body = &countedZeros{remaining: tc.size, read: &read}
					r.ContentLength = tc.size
					r.Header.Set("Content-Type", "application/json")
					r.Header.Set("Origin", "https://maps.test")
					r.Header.Set("X-CSRF-Token", fx.CSRF)
					return r
				})
				if w.Code != tc.status {
					t.Fatalf("%s %s with %d declared bytes: status %d, want %d (limit %d)", method, path, tc.size, w.Code, tc.status, route.limit)
				}
				if calls := fx.AuthorityCalls() - before; calls != 0 {
					t.Fatalf("refusal consulted Java authority %d times", calls)
				}
				if read.Load() != 0 {
					t.Fatalf("refusal consumed %d body bytes", read.Load())
				}
				if tc.status == http.StatusRequestEntityTooLarge && !strings.Contains(w.Body.String(), `"code":"PAYLOAD_TOO_LARGE"`) {
					t.Fatalf("overflow lost its code: %s", w.Body.String())
				}
			})
		}
	}
}

func TestEdgePrivateReadRoutesRequireIdentity(t *testing.T) {
	fx := identity.NewEdgeFixture(t)
	handlers := compositions(t, fx)
	for _, pattern := range privateReadRoutes {
		t.Run(pattern, func(t *testing.T) {
			method, path := concrete(pattern)
			before := fx.AuthorityCalls()
			w := serve(t, handlers, func() *http.Request { return fx.Request(method, path, "") })
			if w.Code != http.StatusUnauthorized || fx.AuthorityCalls() != before {
				t.Fatalf("anonymous %s %s: status %d, authority %d; want 401 without a decision", method, path, w.Code, fx.AuthorityCalls()-before)
			}
			if w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatalf("refusal is cacheable: %q", w.Header().Get("Cache-Control"))
			}
			// A signed-in read from a foreign browser origin is refused before identity.
			foreign := fx.Request(method, path, fx.Cookie)
			foreign.Header.Set("Origin", "https://attacker.test")
			w = serve(t, handlers, func() *http.Request { return foreign })
			if w.Code != http.StatusForbidden || fx.AuthorityCalls() != before {
				t.Fatalf("foreign origin %s %s: status %d; want 403 without a decision", method, path, w.Code)
			}
			// Without the verified gateway peer the request never reaches identity.
			r := fx.Request(method, path, fx.Cookie)
			r.TLS = nil
			w = serve(t, handlers, func() *http.Request { return r })
			if w.Code != http.StatusForbidden || fx.AuthorityCalls() != before {
				t.Fatalf("untrusted peer %s %s: status %d; want 403 without a decision", method, path, w.Code)
			}
		})
	}
}

// Every route literal mounted in internal/edge must be classified above, so a
// newly mounted route cannot skip the body-limit or guard matrix.
func TestEdgeRouteTablesCoverEveryMountedRoute(t *testing.T) {
	files, err := filepath.Glob("../edge/*.go")
	if err != nil || len(files) == 0 {
		t.Fatal("edge sources unavailable", err)
	}
	mounted := map[string]bool{}
	fset := token.NewFileSet()
	for _, file := range files {
		if strings.HasSuffix(file, "_test.go") {
			continue
		}
		f, err := parser.ParseFile(fset, file, nil, 0)
		if err != nil {
			t.Fatal(err)
		}
		ast.Inspect(f, func(n ast.Node) bool {
			if b, ok := n.(*ast.BinaryExpr); ok && b.Op == token.ADD {
				// "/api/v1/area-editor/"+action over the literal action list.
				if lit, ok := b.X.(*ast.BasicLit); ok && lit.Kind == token.STRING {
					if prefix, _ := strconv.Unquote(lit.Value); prefix == "/api/v1/area-editor/" {
						for _, action := range []string{"import", "validate", "repair"} {
							mounted[prefix+action] = true
						}
						return false
					}
				}
			}
			lit, ok := n.(*ast.BasicLit)
			if !ok || lit.Kind != token.STRING {
				return true
			}
			value, _ := strconv.Unquote(lit.Value)
			_, path, hasMethod := strings.Cut(value, " ")
			if !hasMethod {
				path = value
			}
			if strings.HasPrefix(path, "/api/v1/") && !strings.HasPrefix(value, "/api/v1/area-editor/") && !strings.Contains(path, "%") {
				mounted[value] = true
			}
			return true
		})
	}
	classified := map[string]bool{}
	for _, r := range bodyRoutes {
		classified[r.pattern] = true
	}
	for _, r := range privateReadRoutes {
		classified[r] = true
	}
	for r := range otherMountedRoutes {
		classified[r] = true
	}
	for _, r := range heavyRouteOracle {
		classified[r.pattern] = true
	}
	for _, r := range heavyReadOracle {
		classified[r] = true
	}
	var missing, stale []string
	for r := range mounted {
		if !classified[r] {
			missing = append(missing, r)
		}
	}
	for r := range classified {
		if !mounted[r] {
			stale = append(stale, r)
		}
	}
	sort.Strings(missing)
	sort.Strings(stale)
	if len(missing) != 0 || len(stale) != 0 {
		t.Fatalf("unclassified mounted routes: %q; classified but not mounted: %q", missing, stale)
	}
}

// Publishing notes stays closed until the adopted policy is built (G-PUBLICATION-RETENTION): without the operator's
// explicit setting the route does not exist, whatever role the caller holds. Withdrawing is never closed.
func TestPublishingRecordsIsClosedUnlessConfigured(t *testing.T) {
	fx := identity.NewEdgeFixture(t)
	for _, open := range []bool{false, true} {
		repo := &areas.Repository{Authority: access.Store{DB: &pgxpool.Pool{}}, RecordPublication: open}
		h := edge.HandlerWithAreasAndRoutingSearch(fx.Adapter, repo, "https://maps.test", nil)
		status := func(action string) int {
			w := httptest.NewRecorder()
			h.ServeHTTP(w, fx.Request(http.MethodPost, "/api/v1/metadata/records/"+anID+"/"+action, ""))
			return w.Code
		}
		if got := status("publish"); (got == http.StatusNotFound) == open {
			t.Errorf("publish with record_publication=%t answered %d", open, got)
		}
		if got := status("withdraw"); got == http.StatusNotFound {
			t.Errorf("withdraw is closed with record_publication=%t", open)
		}
	}
}
