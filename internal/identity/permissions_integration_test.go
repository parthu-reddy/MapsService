//go:build integration

package identity

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
)

// This is an explicitly isolated HTTP/domain adapter for W02 native tests.
// It is not mounted by a product binary, a rendered journey or P08 geometry.
func TestNativeResourcePermissions(t *testing.T) {
	path := os.Getenv("MAPS_IDENTITY_FIXTURE")
	if path == "" {
		t.Skip("use make permissions-test")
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
	ctx, cancel := context.WithTimeout(context.Background(), 105*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, material.OperatorDSN)
	if e != nil {
		t.Fatal("owned database unavailable")
	}
	defer admin.Close(context.Background())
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
	for name, dsn := range map[string]string{"spatial": material.SpatialDSN, "martin": material.DeniedDSNs["martin"], "ingest": material.DeniedDSNs["ingest"], "routing": material.DeniedDSNs["routing"]} {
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
	for name, role := range map[string]string{"viewer": "viewer", "editor-a": "editor", "editor-b": "editor", "publisher": "publisher"} {
		exec(t, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,$3,$4)`, c.Issuer, material.Subjects[name], role, role != "viewer")
	}
	pool, e := pgxpool.New(ctx, material.SpatialDSN)
	if e != nil {
		t.Fatal("service pool unavailable")
	}
	defer pool.Close()
	s := access.Store{DB: pool}
	doc := func(label string) access.Effect {
		return func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			_, err := tx.Exec(ctx, `INSERT INTO spatial.permissions_fixture_documents VALUES($1,$2,'SECRET_FIXTURE_NEVER_PUBLIC',$3)`, r.ID, label, r.Revision)
			return err
		}
	}
	edit := func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		_, err := tx.Exec(ctx, `UPDATE spatial.permissions_fixture_documents SET public_label='edited',revision=$2 WHERE id=$1`, r.ID, r.Revision)
		return err
	}
	mux := http.NewServeMux()
	mux.Handle("/api/v1/auth/", b)
	mux.HandleFunc("/fixture/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "private, no-store")
		p, err := b.Resolve(r)
		if err != nil {
			w.WriteHeader(503)
			return
		}
		action := strings.TrimPrefix(r.URL.Path, "/fixture/")
		id := r.URL.Query().Get("id")
		var payload struct {
			ID       string `json:"id"`
			Kind     string `json:"kind"`
			Revision int64  `json:"revision"`
			Role     string `json:"role"`
			Owner    string `json:"owner"`
			Approved bool   `json:"approved"`
		}
		if r.Method != "GET" {
			ss, ok, _ := b.current(r)
			if ok && (r.Header.Get("Origin") != c.PublicOrigin || r.Header.Get("X-CSRF-Token") != ss.csrf) {
				w.WriteHeader(403)
				return
			}
			if json.NewDecoder(http.MaxBytesReader(w, r.Body, 2048)).Decode(&payload) != nil {
				w.WriteHeader(400)
				return
			}
			id = payload.ID
		}
		var response []byte
		if action == "create" {
			err = s.Create(r.Context(), p, id, payload.Kind, doc("created"))
		} else {
			var effect access.Effect
			if action == "edit" {
				effect = edit
			}
			if action == "read" {
				effect = func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
					var label string
					err := tx.QueryRow(ctx, `SELECT public_label FROM spatial.permissions_fixture_documents WHERE id=$1`, r.ID).Scan(&label)
					response, _ = json.Marshal(map[string]string{"label": label})
					return err
				}
			}
			err = s.Apply(r.Context(), p, action, id, payload.Revision, effect)
		}
		status := 200
		switch {
		case errors.Is(err, access.ErrUnauthenticated):
			status = 401
		case errors.Is(err, access.ErrNotFound):
			status = 404
		case errors.Is(err, access.ErrDenied):
			status = 403
		case errors.Is(err, access.ErrConflict):
			status = 409
		case err != nil:
			status = 503
		}
		if status != 200 {
			response = []byte(`{"error":"Unavailable"}`)
		}
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(status)
		w.Write(response)
	})
	u, _ := url.Parse(c.PublicOrigin)
	listener, e := net.Listen("tcp", u.Host)
	if e != nil {
		t.Fatal(e)
	}
	server := httptest.NewUnstartedServer(mux)
	server.Listener.Close()
	server.Listener = listener
	server.StartTLS()
	defer server.Close()
	f := &nativeFixture{b: b, server: server, origin: c.PublicOrigin, password: material.Password, otp: material.OTP, subjects: material.Subjects}
	browsers := map[string]*nativeBrowser{"anonymous": f.browser(t)}
	principals := map[string]Principal{}
	for _, name := range []string{"viewer", "editor-a", "editor-b", "publisher"} {
		if name == "publisher" && time.Now().Unix()%30 > 21 {
			select {
			case <-time.After(time.Duration(31-time.Now().Unix()%30) * time.Second):
			case <-ctx.Done():
				t.Fatal("fixture deadline")
			}
		}
		n := f.browser(t)
		f.begin(t, n)
		f.authorize(t, n, name)
		f.complete(t, n, 303)
		browsers[name] = n
		r, _ := http.NewRequest("GET", f.origin+"/", nil)
		for _, cookie := range n.client.Jar.Cookies(u) {
			r.AddCookie(cookie)
		}
		principals[name], e = b.Resolve(r)
		if e != nil {
			t.Fatal(e)
		}
	}
	newID := func(n int) string { return fmt.Sprintf("05000000-0000-4000-8000-%012d", n) }
	create := func(t *testing.T, who string, n int) string {
		id := newID(n)
		if err := s.Create(ctx, principals[who], id, "area", doc(who)); err != nil {
			t.Fatal(err)
		}
		return id
	}
	revision := func(t *testing.T, id string) int64 {
		var n int64
		if err := admin.QueryRow(ctx, `SELECT revision FROM spatial.resource_authorities WHERE id=$1`, id).Scan(&n); err != nil {
			t.Fatal(err)
		}
		return n
	}
	snapshot := func(t *testing.T) string {
		var v string
		if err := admin.QueryRow(ctx, `SELECT jsonb_build_array((SELECT jsonb_agg(to_jsonb(a) ORDER BY id) FROM spatial.resource_authorities a),(SELECT jsonb_agg(to_jsonb(d) ORDER BY id) FROM spatial.permissions_fixture_documents d),(SELECT jsonb_agg(to_jsonb(g) ORDER BY resource_id,issuer,subject) FROM spatial.resource_grants g),(SELECT count(*) FROM spatial.permission_events))::text`).Scan(&v); err != nil {
			t.Fatal(err)
		}
		return v
	}
	request := func(t *testing.T, who, action, id, body string, want int) string {
		t.Helper()
		n := browsers[who]
		method := "POST"
		location := f.origin + "/fixture/" + action + "?id=" + id + "&role=publisher&approved=true"
		if action == "read" {
			method = "GET"
			body = ""
		}
		r, _ := http.NewRequest(method, location, strings.NewReader(body))
		r.Header.Set("Origin", f.origin)
		r.Header.Set("Content-Type", "application/json")
		if who != "anonymous" {
			r.Header.Set("X-CSRF-Token", f.view(t, n).CSRF)
		}
		r.Header.Set("Authorization", "Bearer browser-role-publisher")
		res, err := n.client.Do(r)
		if err != nil {
			t.Fatal("fixture invocation failed")
		}
		defer res.Body.Close()
		data, _ := io.ReadAll(io.LimitReader(res.Body, 8192))
		if res.StatusCode != want {
			t.Fatalf("%s %s got %d want %d", who, action, res.StatusCode, want)
		}
		if strings.Contains(string(data), "SECRET_") {
			t.Fatal("private fixture leaked")
		}
		return string(data)
	}
	body := func(id string, rev int64) string {
		return fmt.Sprintf(`{"id":%q,"kind":"area","revision":%d,"role":"publisher","owner":"forged-owner","approved":true}`, id, rev)
	}
	t.Run("P05T001AnonymousPublicAndNoMutation", func(t *testing.T) {
		id := create(t, "publisher", 1)
		if e := s.Apply(ctx, principals["publisher"], "publish", id, 1, nil); e != nil {
			t.Fatal(e)
		}
		request(t, "anonymous", "read", id, "", 200)
		before := snapshot(t)
		request(t, "anonymous", "create", newID(2), body(newID(2), 0), 401)
		if snapshot(t) != before {
			t.Fatal("anonymous mutation")
		}
	})
	t.Run("P05T002ViewerForgeryAndNoSelfApproval", func(t *testing.T) {
		before := snapshot(t)
		request(t, "viewer", "create", newID(3), body(newID(3), 0), 403)
		request(t, "viewer", "approve_editor", newID(3), body(newID(3), 0), 403)
		if before != snapshot(t) {
			t.Fatal("viewer mutation")
		}
		var role string
		admin.QueryRow(ctx, `SELECT role FROM spatial.actor_authorities WHERE subject=$1`, material.Subjects["viewer"]).Scan(&role)
		if role != "viewer" {
			t.Fatal("approval changed")
		}
	})
	t.Run("P05T003OwnerIsolationAndRevision", func(t *testing.T) {
		id := newID(4)
		request(t, "editor-a", "create", id, body(id, 0), 200)
		var owner, visibility, publication string
		if err := admin.QueryRow(ctx, `SELECT owner_subject,visibility,publication FROM spatial.resource_authorities WHERE id=$1`, id).Scan(&owner, &visibility, &publication); err != nil || owner != material.Subjects["editor-a"] || visibility != "private" || publication != "draft" {
			t.Fatal("server-derived private draft ownership")
		}
		request(t, "editor-a", "edit", id, body(id, 1), 200)
		before := snapshot(t)
		a := request(t, "editor-b", "edit", id, body(id, 2), 404)
		z := request(t, "editor-b", "edit", newID(999), body(newID(999), 2), 404)
		if a != z || snapshot(t) != before || revision(t, id) != 2 {
			t.Fatal("owner/existence isolation")
		}
		request(t, "editor-a", "edit", id, body(id, 1), 409)
		if snapshot(t) != before {
			t.Fatal("stale edit changed state")
		}
	})
	t.Run("P05T004SeparatePublisherAndRedactedJournal", func(t *testing.T) {
		id := create(t, "editor-a", 5)
		before := snapshot(t)
		request(t, "editor-a", "publish", id, body(id, 1), 404)
		request(t, "publisher", "publish", id, body(id, 1), 404)
		if snapshot(t) != before {
			t.Fatal("unauthorised publication")
		}
		if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["publisher"], []string{"publish"}); e != nil {
			t.Fatal(e)
		}
		request(t, "publisher", "publish", id, body(id, 1), 404)
		if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["publisher"], []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		request(t, "publisher", "publish", id, body(id, 1), 200)
		request(t, "anonymous", "read", id, "", 200)
		var count int
		var hash string
		admin.QueryRow(ctx, `SELECT count(*),min(actor_hash) FROM spatial.permission_events WHERE resource_id=$1 AND operation='publish'`, id).Scan(&count, &hash)
		if count != 1 || len(hash) != 64 || strings.Contains(hash, material.Subjects["publisher"]) {
			t.Fatal("publication journal")
		}
		if e := s.Apply(ctx, principals["publisher"], "withdraw", id, 2, nil); e != nil {
			t.Fatal(e)
		}
		privateDenied := request(t, "anonymous", "read", id, "", 404)
		missingDenied := request(t, "anonymous", "read", newID(999), "", 404)
		if privateDenied != missingDenied {
			t.Fatal("anonymous private existence disclosure")
		}
	})
	t.Run("ExplicitGrantsDoNotApproveOrDelegate", func(t *testing.T) {
		id := create(t, "editor-a", 6)
		if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["viewer"], []string{"read", "edit", "export", "publish"}); e != nil {
			t.Fatal(e)
		}
		request(t, "viewer", "read", id, "", 200)
		before := snapshot(t)
		request(t, "viewer", "edit", id, body(id, 1), 404)
		if e := s.Grant(ctx, principals["editor-b"], id, 1, c.Issuer, material.Subjects["viewer"], []string{"read"}); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("grant delegation allowed")
		}
		if before != snapshot(t) {
			t.Fatal("denied effect")
		}
		for _, perms := range [][]string{{"owner"}, {"read", "read"}, {}} {
			if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["viewer"], perms); !errors.Is(e, access.ErrDenied) {
				t.Fatal("invalid grant")
			}
		}
		if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["editor-b"], []string{"edit"}); e != nil {
			t.Fatal(e)
		}
		request(t, "editor-b", "edit", id, body(id, 1), 200)
		if e := s.Revoke(ctx, principals["editor-a"], id, 2, c.Issuer, material.Subjects["editor-b"]); e != nil {
			t.Fatal(e)
		}
		request(t, "editor-b", "edit", id, body(id, 2), 404)
	})
	t.Run("CallbackFailureRollsBackAllEffects", func(t *testing.T) {
		id := create(t, "editor-a", 7)
		before := snapshot(t)
		stop := errors.New("controlled domain failure")
		e := s.Apply(ctx, principals["editor-a"], "edit", id, 1, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			if e := edit(ctx, tx, r); e != nil {
				return e
			}
			return stop
		})
		if !errors.Is(e, stop) || snapshot(t) != before {
			t.Fatal("failed callback committed")
		}
		if e = s.Create(ctx, principals["editor-a"], newID(8), "area", func(context.Context, pgx.Tx, access.Resource) error { return stop }); !errors.Is(e, stop) || snapshot(t) != before {
			t.Fatal("failed create committed")
		}
	})
	waiters := func(t *testing.T, want int) {
		t.Helper()
		deadline := time.Now().Add(4 * time.Second)
		for time.Now().Before(deadline) {
			var count int
			if _, err := admin.Exec(ctx, `SELECT pg_stat_clear_snapshot()`); err != nil {
				t.Fatal("statistics barrier failed", err)
			}
			if err := admin.QueryRow(ctx, `SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND wait_event_type='Lock' AND query LIKE 'SELECT id::text,kind,owner_issuer%'`).Scan(&count); err != nil {
				t.Fatal("lock observation failed", err)
			}
			if count >= want {
				return
			}
			time.Sleep(10 * time.Millisecond)
		}
		t.Fatal("lock barrier not reached")
	}
	t.Run("P05T023RevokeFirstDeniesWaitingEdit", func(t *testing.T) {
		id := create(t, "editor-a", 9)
		if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["editor-b"], []string{"edit"}); e != nil {
			t.Fatal(e)
		}
		gate, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer gate.Rollback(context.Background())
		gate.Exec(ctx, `SELECT id FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, id)
		revoked := make(chan error, 1)
		edited := make(chan error, 1)
		go func() {
			revoked <- s.Revoke(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["editor-b"])
		}()
		waiters(t, 1)
		go func() { edited <- s.Apply(ctx, principals["editor-b"], "edit", id, 1, edit) }()
		waiters(t, 2)
		if e = gate.Commit(ctx); e != nil {
			t.Fatal(e)
		}
		if e = <-revoked; e != nil {
			t.Fatal(e)
		}
		if e = <-edited; !errors.Is(e, access.ErrNotFound) || revision(t, id) != 1 {
			t.Fatal("revoke-first write committed")
		}
		t.Log("observed two database lock waiters; revoke committed before edit authorisation; domain revision unchanged")
	})
	t.Run("P05T023EditFirstRetainsAcknowledgedRevision", func(t *testing.T) {
		id := create(t, "editor-a", 10)
		if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["editor-b"], []string{"edit"}); e != nil {
			t.Fatal(e)
		}
		entered := make(chan struct{})
		release := make(chan struct{})
		edited := make(chan error, 1)
		revoked := make(chan error, 1)
		go func() {
			edited <- s.Apply(ctx, principals["editor-b"], "edit", id, 1, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
				close(entered)
				select {
				case <-release:
					return edit(ctx, tx, r)
				case <-ctx.Done():
					return ctx.Err()
				}
			})
		}()
		select {
		case <-entered:
		case <-ctx.Done():
			t.Fatal("effect barrier deadline")
		}
		go func() {
			revoked <- s.Revoke(ctx, principals["editor-a"], id, 2, c.Issuer, material.Subjects["editor-b"])
		}()
		waiters(t, 1)
		close(release)
		if e := <-edited; e != nil {
			t.Fatal(e)
		}
		if e := <-revoked; e != nil {
			t.Fatal(e)
		}
		if revision(t, id) != 2 {
			t.Fatal("acknowledged edit lost")
		}
		request(t, "editor-b", "edit", id, body(id, 2), 404)
		t.Log("edit held resource lock through domain commit; subsequent revoke denied next write")
	})
	t.Run("ServiceCredentialsAndActorIssuerIsolation", func(t *testing.T) {
		for name, dsn := range material.DeniedDSNs {
			conn, e := pgx.Connect(ctx, dsn)
			if e != nil {
				t.Fatal("fixture connection")
			}
			for _, sql := range []string{`SELECT * FROM spatial.actor_authorities`, `SELECT * FROM spatial.resource_authorities`, `SELECT * FROM spatial.resource_grants`, `SELECT * FROM spatial.permission_events`} {
				_, e = conn.Exec(ctx, sql)
				if e == nil {
					t.Fatal(name + " read private authority")
				}
			}
			conn.Close(context.Background())
		}
		for _, sql := range []string{`UPDATE spatial.actor_authorities SET role='publisher'`, `INSERT INTO spatial.actor_authorities VALUES('forged','forged','publisher',true,true,1,false)`, `DELETE FROM spatial.permission_events`, `UPDATE spatial.permission_events SET operation='publish'`} {
			if _, e = pool.Exec(ctx, sql); e == nil {
				t.Fatal("service elevated or rewrote journal")
			}
		}
		id := create(t, "editor-a", 11)
		exec(t, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('other-issuer',$1,'editor',true)`, material.Subjects["editor-a"])
		wrong := principals["editor-a"]
		wrong.issuer = "other-issuer"
		if e = s.Apply(ctx, wrong, "read", id, 0, nil); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("issuer conflation")
		}
	})
	t.Run("CurrentApprovalMFAAndSessionExpiry", func(t *testing.T) {
		id := create(t, "editor-a", 12)
		exec(t, `UPDATE spatial.actor_authorities SET approved=false,epoch=epoch+1 WHERE issuer=$1 AND subject=$2`, c.Issuer, material.Subjects["editor-a"])
		request(t, "editor-a", "edit", id, body(id, 1), 404)
		exec(t, `UPDATE spatial.actor_authorities SET approved=true,epoch=epoch+1 WHERE issuer=$1 AND subject=$2`, c.Issuer, material.Subjects["editor-a"])
		weak := principals["publisher"]
		weak.mfa = false
		if e := s.Create(ctx, weak, newID(13), "area", doc("weak")); !errors.Is(e, access.ErrDenied) {
			t.Fatal("weak publisher")
		}
		exec(t, `UPDATE spatial.actor_authorities SET role='operator' WHERE issuer=$1 AND subject=$2`, c.Issuer, material.Subjects["viewer"])
		if e := s.Apply(ctx, principals["viewer"], "read", id, 0, nil); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("operator bypass")
		}
		expired := principals["editor-a"]
		expired.expires = time.Now().Add(-time.Second)
		before := snapshot(t)
		if e := s.Apply(ctx, expired, "edit", id, 1, edit); !errors.Is(e, access.ErrUnauthenticated) || before != snapshot(t) {
			t.Fatal("expired principal changed state")
		}
		b.mu.Lock()
		for key, ss := range b.sessions {
			if ss.subject == material.Subjects["editor-a"] {
				delete(b.sessions, key)
			}
		}
		b.mu.Unlock()
		request(t, "editor-a", "edit", id, body(id, 1), 401)
	})
	t.Log("actual OIDC/BFF sessions + dedicated nonprivileged PostgreSQL credentials; private drafts, grants, revisions and redacted journal inspected; no product route or publication activated")
}
