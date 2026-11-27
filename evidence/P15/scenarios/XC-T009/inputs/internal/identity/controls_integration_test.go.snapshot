//go:build integration

package identity

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
)

// This is an explicitly isolated HTTP/domain adapter for W02 native tests.
// It is not mounted by a product binary, a rendered journey or P08 geometry.
func TestNativeMutationControls(t *testing.T) {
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
	ctx, cancel := context.WithTimeout(context.Background(), 145*time.Second)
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
	var calls atomic.Int32
	mux := http.NewServeMux()
	mux.Handle("/api/v1/auth/", b)
	controls := httpapi.NewControls(httpapi.DefaultControlPolicy(c.PublicOrigin))
	mux.Handle("/fixture/", controls.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		p, e := b.Resolve(r)
		if e != nil {
			w.WriteHeader(503)
			return
		}
		if !b.AuthorizeMutation(r) {
			w.WriteHeader(403)
			return
		}
		issuer, subject, _, _ := p.Authority()
		if !controls.AdmitActor(w, r, issuer, subject) {
			return
		}
		var input struct {
			Label    string `json:"label"`
			Expected int64  `json:"expected"`
		}
		if !httpapi.DecodeObject(w, r, &input) {
			return
		}
		parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/fixture/"), "/")
		if len(parts) != 2 {
			w.WriteHeader(400)
			return
		}
		body, _ := json.Marshal(input)
		receipt, e := s.Mutate(r.Context(), p, access.Mutation{Key: r.Header.Get("Idempotency-Key"), Action: parts[1], ID: parts[0], Kind: "area", Expected: input.Expected, Body: body}, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
			calls.Add(1)
			_, e := tx.Exec(ctx, `INSERT INTO spatial.permissions_fixture_documents VALUES($1,$2,'SECRET_MUTATION_CANARY',$3) ON CONFLICT(id) DO UPDATE SET public_label=EXCLUDED.public_label,revision=EXCLUDED.revision`, res.ID, input.Label, res.Revision)
			return e
		})
		if e != nil {
			status := 503
			switch {
			case errors.Is(e, access.ErrNotFound):
				status = 404
			case errors.Is(e, access.ErrConflict):
				status = 409
			case errors.Is(e, access.ErrDenied):
				status = 403
			case errors.Is(e, access.ErrUnauthenticated):
				status = 401
			}
			httpapi.Fail(w, r, status, "UNAVAILABLE", "Unavailable")
			return
		}
		// Deliberately close the real HTTPS connection after commit, before bytes.
		if r.Header.Get("X-Fixture-Lose-Response") == "1" {
			conn, _, e := w.(http.Hijacker).Hijack()
			if e == nil {
				conn.Close()
			}
			return
		}
		httpapi.JSON(w, 200, receipt)
	})))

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
	for _, name := range []string{"viewer", "editor-a", "editor-b"} {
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
	newID := func(n int) string { return fmt.Sprintf("05400000-0000-4000-8000-%012d", n) }
	count := func(table, id string) int {
		var n int
		if e := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.`+table+` WHERE resource_id=$1`, id).Scan(&n); e != nil {
			t.Fatal(e)
		}
		return n
	}
	request := func(who, id, action, key, body string, headers map[string]string) (*http.Response, error) {
		r, _ := http.NewRequest("POST", f.origin+"/fixture/"+id+"/"+action, strings.NewReader(body))
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("Origin", c.PublicOrigin)
		r.Header.Set("Idempotency-Key", key)
		// Session API returns only the session-bound CSRF proof, never a credential.
		if who != "anonymous" {
			ss := browsers[who].call(t, "GET", f.origin+"/api/v1/auth/session", nil, nil)
			var view SessionView
			json.NewDecoder(ss.Body).Decode(&view)
			ss.Body.Close()
			r.Header.Set("X-CSRF-Token", view.CSRF)
		}
		for k, v := range headers {
			r.Header.Set(k, v)
		}
		return browsers[who].client.Do(r)
	}
	receipt := func(t *testing.T, r *http.Response, e error, want int) access.Receipt {
		t.Helper()
		if e != nil {
			t.Fatal(e)
		}
		defer r.Body.Close()
		raw, _ := io.ReadAll(r.Body)
		if r.StatusCode != want {
			t.Fatalf("expected %d got %d: %s", want, r.StatusCode, raw)
		}
		var v access.Receipt
		if want == 200 && json.Unmarshal(raw, &v) != nil {
			t.Fatal("receipt invalid")
		}
		return v
	}
	t.Run("AtomicAuditOutboxAndRedaction", func(t *testing.T) {
		id := newID(1)
		r, e := request("editor-a", id, "create", "create-audit-key-0001", `{"label":"SECRET_BODY_CANARY"}`, nil)
		v := receipt(t, r, e, 200)
		if v.Revision != 1 || v.Epoch != 1 || count("permission_events", id) != 1 || count("mutation_outbox", id) != 1 {
			t.Fatal("atomic audit/outbox missing")
		}
		var raw string
		e = admin.QueryRow(ctx, `SELECT jsonb_build_array((SELECT jsonb_agg(to_jsonb(e)) FROM spatial.permission_events e WHERE resource_id=$1),(SELECT jsonb_agg(to_jsonb(o)) FROM spatial.mutation_outbox o WHERE resource_id=$1),(SELECT jsonb_agg(to_jsonb(m)) FROM spatial.mutation_receipts m))::text`, id).Scan(&raw)
		if e != nil {
			t.Fatal(e)
		}
		for _, secret := range []string{"SECRET_BODY_CANARY", "SECRET_MUTATION_CANARY", "create-audit-key-0001", material.Password, material.Subjects["editor-a"], c.Issuer} {
			if strings.Contains(raw, secret) {
				t.Fatal("audit/outbox/receipt leaked sensitive input")
			}
		}
		var auditID, outboxID string
		if e = admin.QueryRow(ctx, `SELECT e.id::text,o.event_id::text FROM spatial.permission_events e JOIN spatial.mutation_outbox o ON e.id=o.event_id WHERE e.resource_id=$1`, id).Scan(&auditID, &outboxID); e != nil || auditID != v.EventID || outboxID != v.EventID {
			t.Fatal("logical event identity differs")
		}
	})
	t.Run("LostResponseRetryAndFingerprintConflict", func(t *testing.T) {
		id := newID(2)
		before := calls.Load()
		r, e := request("editor-a", id, "create", "lost-response-key-0002", `{"label":"lost"}`, map[string]string{"X-Fixture-Lose-Response": "1"})
		if e == nil {
			r.Body.Close()
			t.Fatal("real connection loss absent")
		}
		r, e = request("editor-a", id, "create", "lost-response-key-0002", `{"label":"lost"}`, nil)
		first := receipt(t, r, e, 200)
		r, e = request("editor-a", id, "create", "lost-response-key-0002", `{"label":"lost"}`, nil)
		if receipt(t, r, e, 200) != first {
			t.Fatal("retry result changed")
		}
		r, e = request("editor-a", id, "create", "lost-response-key-0002", `{"label":"changed"}`, nil)
		receipt(t, r, e, 409)
		if calls.Load() != before+1 || count("permission_events", id) != 1 || count("mutation_outbox", id) != 1 {
			t.Fatal("response loss duplicated domain/audit/event")
		}
	})
	t.Run("ConcurrentDuplicateSerializesAndReauthorizes", func(t *testing.T) {
		id := newID(3)
		cmd := access.Mutation{Key: "concurrent-key-0003", Action: "create", ID: id, Kind: "area"}
		var effects atomic.Int32
		effect := func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			effects.Add(1)
			_, e := tx.Exec(ctx, `INSERT INTO spatial.permissions_fixture_documents VALUES($1,'concurrent','secret',1)`, id)
			return e
		}
		var wg sync.WaitGroup
		results := make(chan access.Receipt, 8)
		errs := make(chan error, 8)
		start := make(chan struct{})
		for i := 0; i < 8; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				<-start
				r, e := s.Mutate(ctx, principals["editor-a"], cmd, effect)
				results <- r
				errs <- e
			}()
		}
		close(start)
		wg.Wait()
		close(results)
		close(errs)
		for e := range errs {
			if e != nil {
				t.Fatal(e)
			}
		}
		var first access.Receipt
		for r := range results {
			if first.EventID == "" {
				first = r
			}
			if r != first {
				t.Fatal("concurrent receipts differ")
			}
		}
		if effects.Load() != 1 || count("permission_events", id) != 1 || count("mutation_outbox", id) != 1 {
			t.Fatal("duplicate commit")
		}
		// Actor-scoped keys do not disclose A's result to B.
		_, e := s.Mutate(ctx, principals["editor-b"], access.Mutation{Key: cmd.Key, Action: "edit", ID: id, Expected: 1}, nil)
		if !errors.Is(e, access.ErrNotFound) {
			t.Fatal("cross actor retry")
		}
	})
	t.Run("RevokedReplayDeniesWithoutNewEffects", func(t *testing.T) {
		id := newID(4)
		if e := s.Create(ctx, principals["editor-a"], id, "area", nil); e != nil {
			t.Fatal(e)
		}
		if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["editor-b"], []string{"edit", "read"}); e != nil {
			t.Fatal(e)
		}
		cmd := access.Mutation{Key: "revoked-replay-key-0004", Action: "edit", ID: id, Expected: 1, Body: []byte("SECRET_REPLAY")}
		first, e := s.Mutate(ctx, principals["editor-b"], cmd, nil)
		if e != nil {
			t.Fatal(e)
		}
		again, e := s.Mutate(ctx, principals["editor-b"], cmd, nil)
		if e != nil || again != first {
			t.Fatal("current access replay")
		}
		if e = s.Revoke(ctx, principals["editor-a"], id, 2, c.Issuer, material.Subjects["editor-b"]); e != nil {
			t.Fatal(e)
		}
		before := count("permission_events", id)
		got, e := s.Mutate(ctx, principals["editor-b"], cmd, nil)
		if !errors.Is(e, access.ErrNotFound) || got.EventID != "" || count("permission_events", id) != before || count("mutation_outbox", id) != before {
			t.Fatal("revoked receipt disclosed or reexecuted")
		}
	})
	t.Run("ReplayAuthorizationSerializesBothRevokeOrders", func(t *testing.T) {
		waiters := func(want int) {
			t.Helper()
			deadline := time.Now().Add(2 * time.Second)
			for time.Now().Before(deadline) {
				exec(t, `SELECT pg_stat_clear_snapshot()`)
				var n int
				if e := admin.QueryRow(ctx, `SELECT count(*) FROM pg_stat_activity WHERE wait_event_type='Lock' AND query LIKE 'SELECT id::text,kind,owner_issuer%'`).Scan(&n); e != nil {
					t.Fatal(e)
				}
				if n >= want {
					return
				}
				time.Sleep(5 * time.Millisecond)
			}
			t.Fatal("replay lock barrier absent")
		}
		for _, revokeFirst := range []bool{true, false} {
			num := 90
			if !revokeFirst {
				num = 91
			}
			id := newID(num)
			if e := s.Create(ctx, principals["editor-a"], id, "area", nil); e != nil {
				t.Fatal(e)
			}
			if e := s.Grant(ctx, principals["editor-a"], id, 1, c.Issuer, material.Subjects["editor-b"], []string{"edit"}); e != nil {
				t.Fatal(e)
			}
			cmd := access.Mutation{Key: fmt.Sprintf("ordered-replay-key-%d", num), Action: "edit", ID: id, Expected: 1}
			first, e := s.Mutate(ctx, principals["editor-b"], cmd, nil)
			if e != nil {
				t.Fatal(e)
			}
			gate, e := admin.Begin(ctx)
			if e != nil {
				t.Fatal(e)
			}
			defer gate.Rollback(context.Background())
			if _, e = gate.Exec(ctx, `SELECT id FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, id); e != nil {
				t.Fatal(e)
			}
			revoked := make(chan error, 1)
			replayed := make(chan error, 1)
			out := make(chan access.Receipt, 1)
			revoke := func() {
				revoked <- s.Revoke(ctx, principals["editor-a"], id, 2, c.Issuer, material.Subjects["editor-b"])
			}
			replay := func() { r, e := s.Mutate(ctx, principals["editor-b"], cmd, nil); out <- r; replayed <- e }
			if revokeFirst {
				go revoke()
			} else {
				go replay()
			}
			waiters(1)
			if revokeFirst {
				go replay()
			} else {
				go revoke()
			}
			waiters(2)
			if e = gate.Commit(ctx); e != nil {
				t.Fatal(e)
			}
			if e = <-revoked; e != nil {
				t.Fatal(e)
			}
			e = <-replayed
			r := <-out
			if revokeFirst {
				if !errors.Is(e, access.ErrNotFound) || r.EventID != "" {
					t.Fatal("revoke-first replay disclosed receipt")
				}
			} else if e != nil || r != first {
				t.Fatal("already authorized replay lost original result")
			}
			if _, e = s.Mutate(ctx, principals["editor-b"], cmd, nil); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("new replay survived revoke")
			}
			if count("permission_events", id) != 4 || count("mutation_outbox", id) != 4 {
				t.Fatal("ordered replay duplicated events")
			}
		}
		t.Log("observed actual SQL lock waiters for revoke-before-replay denial and authorized-replay-before-revoke receipt; every later replay denied")
	})

	t.Run("RollbackIncludesReceiptAuditAndOutbox", func(t *testing.T) {
		id := newID(5)
		cmd := access.Mutation{Key: "rollback-retry-key-0005", Action: "create", ID: id, Kind: "area"}
		_, e := s.Mutate(ctx, principals["editor-a"], cmd, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			_, err := tx.Exec(ctx, `SELECT 1/0`)
			return err
		})
		if e == nil {
			t.Fatal("fault did not fail")
		}
		if count("permission_events", id) != 0 || count("mutation_outbox", id) != 0 {
			t.Fatal("partial audit")
		}
		got, e := s.Mutate(ctx, principals["editor-a"], cmd, nil)
		if e != nil || got.Revision != 1 {
			t.Fatal("rolled back receipt consumed key")
		}
		// Fail AFTER event insertion by rejecting the receipt insert; every earlier
		// domain/audit/trigger effect must also roll back.
		exec(t, `CREATE FUNCTION spatial.reject_fixture_receipt() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'fixture receipt failure'; END $$; CREATE TRIGGER reject_receipt BEFORE INSERT ON spatial.mutation_receipts FOR EACH ROW EXECUTE FUNCTION spatial.reject_fixture_receipt()`)
		id = newID(6)
		cmd.ID = id
		cmd.Key = "receipt-failure-key-0006"
		_, e = s.Mutate(ctx, principals["editor-a"], cmd, nil)
		if e == nil || count("permission_events", id) != 0 || count("mutation_outbox", id) != 0 {
			t.Fatal("post-event failure committed partial state")
		}
		exec(t, `DROP TRIGGER reject_receipt ON spatial.mutation_receipts; DROP FUNCTION spatial.reject_fixture_receipt()`)
	})
	t.Run("SessionBoundCsrfAndHostileCorsHaveNoEffects", func(t *testing.T) {
		id := newID(7)
		before := calls.Load()
		ss := browsers["editor-b"].call(t, "GET", f.origin+"/api/v1/auth/session", nil, nil)
		var v SessionView
		json.NewDecoder(ss.Body).Decode(&v)
		ss.Body.Close()
		for _, headers := range []map[string]string{{"X-CSRF-Token": ""}, {"X-CSRF-Token": v.CSRF}, {"Origin": "https://attacker.invalid"}} {
			r, e := request("editor-a", id, "create", "csrf-protected-key-0007", `{"label":"safe"}`, headers)
			receipt(t, r, e, 403)
		}
		if calls.Load() != before || count("permission_events", id) != 0 {
			t.Fatal("rejected CSRF reached domain")
		}
		r, e := request("editor-a", id, "create", "csrf-protected-key-0007", `{"label":"safe"}`, nil)
		receipt(t, r, e, 200)
	})
	t.Run("OversizeRejectedBeforeIdentityOrParser", func(t *testing.T) {
		id := newID(8)
		before := calls.Load()
		r, e := request("anonymous", id, "create", "oversize-key-0008", strings.Repeat("x", 4097), nil)
		receipt(t, r, e, 413)
		if calls.Load() != before || count("permission_events", id) != 0 {
			t.Fatal("oversize effect")
		}
	})
	t.Run("OutboxFailureRetryAndConsumerDeduplication", func(t *testing.T) {
		var failedID string
		n, e := s.Dispatch(ctx, 1, func(ctx context.Context, r access.Receipt) error {
			failedID = r.EventID
			return errors.New("fixture sink failed")
		})
		if e == nil || n != 0 || failedID == "" {
			t.Fatal("sink failure lost")
		}
		seen := map[string]bool{}
		deliveries := map[string]int{}
		n, e = s.Dispatch(ctx, 100, func(ctx context.Context, r access.Receipt) error {
			deliveries[r.EventID]++
			seen[r.EventID] = true
			return nil
		})
		if e != nil || n < 1 || !seen[failedID] {
			t.Fatal("pending retry missing")
		}
		n, e = s.Dispatch(ctx, 100, func(ctx context.Context, r access.Receipt) error { t.Fatal("delivered row retried"); return nil })
		if e != nil || n != 0 {
			t.Fatal("empty queue")
		}
		var attempts int
		if e = admin.QueryRow(ctx, `SELECT attempts FROM spatial.mutation_outbox WHERE event_id=$1`, failedID).Scan(&attempts); e != nil || attempts != 2 {
			t.Fatal("failed attempt not retained")
		}
		// Simulate a commit acknowledgement loss: same durable event may be delivered
		// again, consumer identity must remain stable. This is at-least-once delivery.
		exec(t, `UPDATE spatial.mutation_outbox SET delivered_at=NULL WHERE event_id=$1`, failedID)
		logical := len(seen)
		_, e = s.Dispatch(ctx, 1, func(ctx context.Context, r access.Receipt) error {
			deliveries[r.EventID]++
			seen[r.EventID] = true
			return nil
		})
		if e != nil || len(seen) != logical || deliveries[failedID] != 2 {
			t.Fatal("consumer deduplication oracle")
		}
	})
	t.Run("AuditAndReceiptImmutabilityAndServiceIsolation", func(t *testing.T) {
		for _, sql := range []string{`DELETE FROM spatial.permission_events`, `UPDATE spatial.permission_events SET operation='edit'`, `DELETE FROM spatial.mutation_receipts`, `UPDATE spatial.mutation_outbox SET operation='withdraw'`, `INSERT INTO spatial.mutation_outbox(event_id) VALUES(gen_random_uuid())`} {
			if _, e := pool.Exec(ctx, sql); e == nil {
				t.Fatal("service changed immutable event/receipt")
			}
		}
		for _, dsn := range material.DeniedDSNs {
			db, e := pgx.Connect(ctx, dsn)
			if e != nil {
				t.Fatal("role connection")
			}
			for _, table := range []string{"permission_events", "mutation_receipts", "mutation_outbox"} {
				if _, e = db.Exec(ctx, `SELECT * FROM spatial.`+table); e == nil {
					t.Fatal("unrelated service accessed audit")
				}
			}
			db.Close(ctx)
		}
	})
	t.Log("real_https_response_lost_after_commit=true atomic_domain_audit_outbox_receipt=true current_grant_checked_before_retry=true redacted_canaries_absent=true outbox_delivery=at_least_once_consumer_deduplication")
}
