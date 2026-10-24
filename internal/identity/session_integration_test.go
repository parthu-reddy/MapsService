//go:build integration

package identity

import (
	"context"
	"encoding/json"
	"errors"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
	"mapsservice.local/maps/internal/platform/database"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"sync"
	"testing"
	"time"
)

type recoveryFixture struct {
	b        *BFF
	store    access.Store
	admin    *pgx.Conn
	pool     *pgxpool.Pool
	config   Config
	subjects map[string]string
	ctx      context.Context
	native   *nativeFixture
	mu       sync.Mutex
	policy   []byte
}

func newRecoveryFixture(t *testing.T) *recoveryFixture {
	path := os.Getenv("MAPS_IDENTITY_FIXTURE")
	if path == "" {
		t.Skip("use make delivery-test")
	}
	var material struct {
		Password    string            `json:"password"`
		OTP         string            `json:"otp_secret"`
		Config      string            `json:"config"`
		Subjects    map[string]string `json:"subjects"`
		OperatorDSN string            `json:"operator_dsn"`
		SpatialDSN  string            `json:"spatial_dsn"`
		DeniedDSNs  map[string]string `json:"denied_dsns"`
	}
	raw, e := os.ReadFile(path)
	if e != nil || json.Unmarshal(raw, &material) != nil || material.OperatorDSN == "" {
		t.Fatal("owned permissions fixture missing")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 650*time.Second)
	t.Cleanup(cancel)
	admin, e := pgx.Connect(ctx, material.OperatorDSN)
	if e != nil {
		t.Fatal("owned database unavailable")
	}
	t.Cleanup(func() { admin.Close(context.Background()) })
	exec := func(t *testing.T, sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	for name, dsn := range map[string]string{"spatial": material.SpatialDSN} {
		c, err := pgx.ParseConfig(dsn)
		if err != nil {
			t.Fatal("fixture DSN invalid")
		}
		var sql string
		if err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password).Scan(&sql); err != nil {
			t.Fatal(err)
		}
		exec(t, sql)
		exec(t, `GRANT maps_`+name+` TO `+pgx.Identifier{c.User}.Sanitize())
	}
	exec(t, `CREATE TABLE spatial.permissions_fixture_documents(id uuid PRIMARY KEY,public_label text NOT NULL,private_note text NOT NULL,revision bigint NOT NULL); GRANT SELECT,INSERT,UPDATE ON spatial.permissions_fixture_documents TO maps_spatial`)
	c, e := LoadConfig(material.Config)
	if e != nil {
		t.Fatal(e)
	}
	b, e := New(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	for name, role := range map[string]string{"viewer": "viewer", "editor-a": "editor", "editor-b": "editor", "publisher": "publisher", "privileged-weak": "unapproved"} {
		exec(t, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,$3,$4)`, c.Issuer, material.Subjects[name], role, role != "viewer")
	}
	for name, subject := range material.Subjects {
		if strings.HasPrefix(name, "viewer-") || strings.HasPrefix(name, "publisher-") {
			exec(t, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true)`, c.Issuer, subject)
		}
	}
	pool, e := pgxpool.New(ctx, material.SpatialDSN)
	if e != nil {
		t.Fatal("service pool unavailable")
	}
	t.Cleanup(pool.Close)
	// The same pool is shared by all actors; no actor context is retained.
	s := access.Store{DB: pool}
	b.AccountActive = func(ctx context.Context, p Principal) (bool, error) { return s.Active(ctx, p) }
	exec(t, `ALTER TABLE spatial.permissions_fixture_documents ADD COLUMN geom geometry(Polygon,4326); CREATE TABLE spatial.delivery_fixture_history(id uuid,revision bigint,note text); GRANT SELECT,INSERT ON spatial.delivery_fixture_history TO maps_spatial`)
	h, e := delivery.New(s, deliveryFixtureDomain{}, func(r *http.Request) (access.Identity, error) { return b.Resolve(r) }, c.PublicOrigin)
	if e != nil {
		t.Fatal(e)
	}
	h.AuthorizeMutation = b.AuthorizeMutation
	mux := http.NewServeMux()
	mux.Handle("/api/v1/auth/", b)
	mux.Handle("/", h)
	rf := &recoveryFixture{b: b, store: s, admin: admin, pool: pool, config: c, subjects: material.Subjects, ctx: ctx}
	mux.HandleFunc("/api/v1/fixture/", rf.control)
	mux.HandleFunc("/api/v1/public-fixture", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "public, max-age=60")
		w.Write([]byte("PUBLIC_FIXTURE"))
	})
	u, _ := url.Parse(c.PublicOrigin)
	listen := u.Host
	if os.Getenv("MAPS_SESSION_BROWSER_READY") != "" {
		listen = "127.0.0.1:0"
	}
	listener, e := net.Listen("tcp", listen)
	if e != nil {
		t.Fatal(e)
	}
	server := httptest.NewUnstartedServer(mux)
	server.Listener.Close()
	server.Listener = listener
	server.StartTLS()
	t.Cleanup(server.Close)
	f := &nativeFixture{b: b, server: server, origin: c.PublicOrigin, password: material.Password, otp: material.OTP, subjects: material.Subjects}

	rf.native = f
	rf.policy, _ = os.ReadFile(c.KeyPolicyFile)
	// Each browser actor owns an isolated synthetic resource, initially granted
	// by a separate owner. Seeding is integration setup, never a user journey.
	for _, subject := range material.Subjects {
		key := subject
		exec(t, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES($1,'area',$2,$3)`, key, c.Issuer, material.Subjects["editor-a"])
		exec(t, `INSERT INTO spatial.resource_grants VALUES($1,$2,$3,ARRAY['read','export','edit'])`, key, c.Issuer, subject)
		exec(t, `INSERT INTO spatial.permissions_fixture_documents VALUES($1,'Session fixture','PRIVATE_CANARY',1,ST_GeomFromText('POLYGON((76 12,77 12,77 13,76 13,76 12))',4326))`, key)
		exec(t, `INSERT INTO spatial.delivery_fixture_history VALUES($1,1,'HISTORY_CANARY')`, key)
	}
	return rf

}

// Fixture-only fault controls. These routes are never compiled into a product
// binary. Browser tests use rendered operator buttons; they are not end-user
// permission-management journeys. Controls are bounded and same-origin only.
func (f *recoveryFixture) control(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	if r.Method != "POST" || r.Header.Get("Origin") != f.config.PublicOrigin {
		w.WriteHeader(403)
		return
	}
	// Restore remains available during a deliberately broken policy/session.
	f.mu.Lock()
	defer f.mu.Unlock()
	command := strings.TrimPrefix(r.URL.Path, "/api/v1/fixture/")
	if command == "restore-policy" {
		raw := f.policy
		if os.WriteFile(f.config.KeyPolicyFile, raw, 0600) != nil {
			w.WriteHeader(503)
			return
		}
		w.WriteHeader(204)
		return
	}
	s, ok, err := f.b.current(r)
	if err != nil || !ok {
		w.WriteHeader(401)
		return
	}
	switch command {
	case "expire":
		f.b.mu.Lock()
		for id, current := range f.b.sessions {
			if current.subject == s.subject {
				current.expires = time.Now().Add(-time.Second)
				f.b.sessions[id] = current
			}
		}
		f.b.mu.Unlock()
	case "break-policy":
		if os.WriteFile(f.config.KeyPolicyFile, []byte("invalid"), 0600) != nil {
			w.WriteHeader(503)
			return
		}
	case "disable":
		if _, e := f.admin.Exec(r.Context(), `UPDATE spatial.actor_authorities SET active=false,epoch=epoch+1 WHERE issuer=$1 AND subject=$2`, f.config.Issuer, s.subject); e != nil {
			w.WriteHeader(503)
			return
		}
	case "revoke":
		// Independent owner principal, held only in this test fixture.
		p := recoveryOwner{f.config.Issuer, f.subjects["editor-a"]}
		if f.store.Revoke(r.Context(), p, s.subject, 1, f.config.Issuer, s.subject) != nil {
			w.WriteHeader(503)
			return
		}
	default:
		w.WriteHeader(404)
		return
	}
	w.WriteHeader(204)
}

type recoveryOwner struct{ issuer, subject string }

func (p recoveryOwner) Authority() (string, string, bool, time.Time) {
	return p.issuer, p.subject, false, time.Now().Add(time.Minute)
}

func TestSessionBrowserFixture(t *testing.T) {
	ready := os.Getenv("MAPS_SESSION_BROWSER_READY")
	if ready == "" {
		t.Skip("use scripts/e2e/session_recovery.py")
	}
	f := newRecoveryFixture(t)
	if e := os.WriteFile(ready, []byte(f.native.server.URL), 0600); e != nil {
		t.Fatal(e)
	}
	deadline := time.NewTimer(600 * time.Second)
	defer deadline.Stop()
	ticker := time.NewTicker(200 * time.Millisecond)
	defer ticker.Stop()
	for {
		select {
		case <-deadline.C:
			t.Fatal("bounded browser fixture deadline")
		case <-ticker.C:
			if _, e := os.Stat(ready + ".stop"); e == nil {
				return
			}
		}
	}
}

func TestNativeSessionRecovery(t *testing.T) {
	f := newRecoveryFixture(t)
	ctx := f.ctx
	browsers := map[string]*nativeBrowser{}
	for _, name := range []string{"viewer", "editor-a", "editor-b"} {
		n := f.native.browser(t)
		f.native.begin(t, n)
		f.native.authorize(t, n, name)
		f.native.complete(t, n, 303)
		browsers[name] = n
	}
	request := func(t *testing.T, who, path string, want int) []byte {
		t.Helper()
		r := browsers[who].call(t, "GET", f.config.PublicOrigin+path, nil, nil)
		defer r.Body.Close()
		raw, _ := io.ReadAll(r.Body)
		if r.StatusCode != want {
			t.Fatalf("%s status %d want %d", path, r.StatusCode, want)
		}
		if r.Header.Get("Cache-Control") != "private, no-store" {
			t.Fatal("cache contract")
		}
		return raw
	}
	route := func(who, suffix string) string { return "/api/v1/resources/" + f.subjects[who] + suffix }
	principal := func(who string) Principal {
		r, _ := http.NewRequest("GET", f.config.PublicOrigin, nil)
		u, _ := url.Parse(f.config.PublicOrigin)
		for _, c := range browsers[who].client.Jar.Cookies(u) {
			r.AddCookie(c)
		}
		p, e := f.b.Resolve(r)
		if e != nil {
			t.Fatal(e)
		}
		return p
	}
	t.Run("WarmAllRepresentationsThenRevoke", func(t *testing.T) {
		for _, suffix := range []string{"", "/export", "/history", "/tiles/0/0/0.mvt"} {
			request(t, "viewer", route("viewer", suffix), 200)
		}
		for _, path := range []string{"/api/v1/resources", "/api/v1/search/resources?q=Session"} {
			if !strings.Contains(string(request(t, "viewer", path, 200)), f.subjects["viewer"]) {
				t.Fatal("fixture invisible")
			}
		}
		if e := f.store.Revoke(ctx, principal("editor-a"), f.subjects["viewer"], 1, f.config.Issuer, f.subjects["viewer"]); e != nil {
			t.Fatal(e)
		}
		for _, suffix := range []string{"", "/export", "/history", "/tiles/0/0/0.mvt"} {
			raw := request(t, "viewer", route("viewer", suffix), 404)
			if strings.Contains(string(raw), "CANARY") {
				t.Fatal("stale leak")
			}
		}
		for _, path := range []string{"/api/v1/resources", "/api/v1/search/resources?q=Session"} {
			if strings.Contains(string(request(t, "viewer", path, 200)), f.subjects["viewer"]) {
				t.Fatal("stale list")
			}
		}
	})
	t.Run("AlternatingActorsSamePoolAndIssuerIsolation", func(t *testing.T) {
		for i := 0; i < 4; i++ {
			for _, who := range []string{"editor-a", "editor-b", "editor-a"} {
				want := 404
				if who == "editor-a" {
					want = 200
				}
				request(t, who, route("viewer", ""), want)
			}
		}
		var calls int
		foreign := recoveryOwner{f.config.Issuer + "/other", f.subjects["editor-a"]}
		e := f.store.Apply(ctx, foreign, "read", f.subjects["viewer"], 0, func(context.Context, pgx.Tx, access.Resource) error { calls++; return nil })
		if !errors.Is(e, access.ErrNotFound) || calls != 0 {
			t.Fatal("issuer isolation")
		}
	})
	t.Run("InactiveAccountInvalidatesCookieAndAllPrivatePaths", func(t *testing.T) {
		who := "editor-b"
		p := principal(who)
		if _, e := f.admin.Exec(ctx, `UPDATE spatial.actor_authorities SET active=false,epoch=epoch+1 WHERE issuer=$1 AND subject=$2`, f.config.Issuer, f.subjects[who]); e != nil {
			t.Fatal(e)
		}
		for _, suffix := range []string{"", "/export", "/history", "/tiles/0/0/0.mvt"} {
			request(t, who, route(who, suffix), 404)
		}
		for _, action := range []string{"edit", "publish"} {
			if e := f.store.Apply(ctx, p, action, f.subjects[who], 1, nil); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("disabled mutation")
			}
		}
		if f.native.view(t, browsers[who]).Authenticated {
			t.Fatal("disabled session survived")
		}
		if _, e := f.admin.Exec(ctx, `UPDATE spatial.actor_authorities SET active=true WHERE issuer=$1 AND subject=$2`, f.config.Issuer, f.subjects[who]); e != nil {
			t.Fatal(e)
		}
		if f.native.view(t, browsers[who]).Authenticated {
			t.Fatal("cookie resurrected")
		}
	})
	t.Run("PolicyOutageFailsProtectedPublicIndependent", func(t *testing.T) {
		policy, e := os.ReadFile(f.config.KeyPolicyFile)
		if e != nil {
			t.Fatal(e)
		}
		defer os.WriteFile(f.config.KeyPolicyFile, policy, 0600)
		if os.WriteFile(f.config.KeyPolicyFile, []byte("invalid"), 0600) != nil {
			t.Fatal("fault setup")
		}
		request(t, "editor-a", route("viewer", ""), 503)
		r := browsers["editor-a"].call(t, "GET", f.config.PublicOrigin+"/api/v1/auth/session", nil, nil)
		r.Body.Close()
		if r.StatusCode != 503 {
			t.Fatal("policy outage downgraded")
		}
		r = browsers["viewer"].call(t, "GET", f.config.PublicOrigin+"/api/v1/public-fixture", nil, nil)
		r.Body.Close()
		if r.StatusCode != 200 {
			t.Fatal("public outage")
		}
	})
	t.Run("AbsoluteAndIdleExpiryCannotBeExtended", func(t *testing.T) {
		for _, kind := range []string{"absolute", "idle"} {
			n := f.native.browser(t)
			f.native.begin(t, n)
			f.native.authorize(t, n, "editor-a")
			f.native.complete(t, n, 303)
			f.b.mu.Lock()
			for id, s := range f.b.sessions {
				if s.subject == f.subjects["editor-a"] {
					if kind == "absolute" {
						s.expires = time.Now().Add(-time.Second)
					} else {
						s.lastRead = time.Now().Add(-IdleTTL)
					}
					f.b.sessions[id] = s
				}
			}
			f.b.mu.Unlock()
			if f.native.view(t, n).Authenticated {
				t.Fatal("expiry survived")
			}
			// Reuse the stale browser cookie: the next login must recover without
			// weakening the existing live-session binding or callback replay policy.
			f.native.begin(t, n)
			f.native.authorize(t, n, "editor-a")
			f.native.complete(t, n, 303)
			if !f.native.view(t, n).Authenticated {
				t.Fatal("fresh login after expiry failed")
			}
		}
	})
}
