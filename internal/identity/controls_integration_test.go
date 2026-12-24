//go:build integration

package identity

import (
	"context"
	"crypto/ed25519"
	"crypto/sha512"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"encoding/pem"
	"errors"
	"fmt"
	"io"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/securityjournal"
	"mapsservice.local/maps/internal/securityrecovery"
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
	t.Run("OutboxBackoffDeadLetterAndMonotonicWatermark", func(t *testing.T) {
		policy := access.DispatchPolicy{MaxAttempts: 3, BaseDelay: time.Hour, MaxDelay: time.Hour, Jitter: func() float64 { return 0 }}
		scalar := func(sql string, args ...any) string {
			t.Helper()
			var v string
			if e := admin.QueryRow(ctx, sql, args...).Scan(&v); e != nil {
				t.Fatal(e)
			}
			return v
		}
		state := func(id string) string {
			return scalar(`SELECT attempts||'|'||(delivered_at IS NOT NULL)||'|'||(dead_lettered_at IS NOT NULL)||'|'||(next_attempt_at>clock_timestamp()+interval '25 minutes') FROM spatial.mutation_outbox WHERE event_id=$1`, id)
		}
		var failedID, failedResource string
		failing := func(ctx context.Context, tx pgx.Tx, r access.Receipt) error {
			failedID, failedResource = r.EventID, r.ResourceID
			// A write made by a sink that then fails must roll back with the attempt.
			if _, err := tx.Exec(ctx, `INSERT INTO spatial.resource_invalidations(resource_id,epoch,revision,event_id,applied_at) VALUES($1,$2,$3,$4,clock_timestamp()) ON CONFLICT DO NOTHING`, r.ResourceID, r.Epoch, r.Revision, r.EventID); err != nil {
				return err
			}
			return errors.New("fixture sink failed")
		}
		out, e := s.Dispatch(ctx, policy, 1, failing)
		if e != nil || out != (access.Dispatched{Failed: 1}) || failedID == "" {
			t.Fatal("sink failure lost", out, e)
		}
		if got := state(failedID); got != "1|false|false|true" {
			t.Fatal("failed attempt not deferred:", got)
		}
		if scalar(`SELECT count(*)::text FROM spatial.resource_invalidations WHERE event_id=$1`, failedID) != "0" {
			t.Fatal("failed sink write committed")
		}
		// The deferred row is not at the head of the queue: every other event delivers.
		deliveries := map[string]int{}
		sink := s.InvalidationSink()
		recording := func(ctx context.Context, tx pgx.Tx, r access.Receipt) error {
			deliveries[r.EventID]++
			return sink(ctx, tx, r)
		}
		out, e = s.Dispatch(ctx, policy, 100, recording)
		if e != nil || out.Delivered < 1 || out.Failed != 0 || deliveries[failedID] != 0 {
			t.Fatal("deferred row blocked or was retried early", out, e)
		}
		if scalar(`SELECT count(*)::text FROM spatial.mutation_outbox WHERE delivered_at IS NULL AND dead_lettered_at IS NULL`) != "1" {
			t.Fatal("ready events left undelivered")
		}
		// Each resource's watermark is its newest delivered epoch.
		if scalar(`SELECT count(*)::text FROM spatial.resource_invalidations w WHERE w.epoch<>(SELECT max(o.epoch) FROM spatial.mutation_outbox o WHERE o.resource_id=w.resource_id AND o.delivered_at IS NOT NULL)`) != "0" {
			t.Fatal("watermark is not the newest delivered epoch")
		}
		for attempt := 2; attempt <= 3; attempt++ {
			exec(t, `UPDATE spatial.mutation_outbox SET next_attempt_at='-infinity' WHERE event_id=$1`, failedID)
			out, e = s.Dispatch(ctx, policy, 1, failing)
			want := access.Dispatched{Failed: 1}
			if attempt == 3 {
				want = access.Dispatched{DeadLettered: 1}
			}
			if e != nil || out != want {
				t.Fatal("attempt", attempt, out, e)
			}
		}
		if got := scalar(`SELECT attempts||'|'||(delivered_at IS NOT NULL)||'|'||(dead_lettered_at IS NOT NULL) FROM spatial.mutation_outbox WHERE event_id=$1`, failedID); got != "3|false|true" {
			t.Fatal("dead letter not visible:", got)
		}
		exec(t, `UPDATE spatial.mutation_outbox SET next_attempt_at='-infinity' WHERE event_id=$1`, failedID)
		if out, e = s.Dispatch(ctx, policy, 100, recording); e != nil || out != (access.Dispatched{}) {
			t.Fatal("dead letter retried automatically", out, e)
		}
		// Duplicate and stale replays (an operator reset, a lost acknowledgement or a
		// delayed older event) never move a watermark.
		var resource, newest, oldest string
		if e = admin.QueryRow(ctx, `SELECT resource_id::text,(array_agg(event_id::text ORDER BY epoch DESC))[1],(array_agg(event_id::text ORDER BY epoch))[1] FROM spatial.mutation_outbox WHERE delivered_at IS NOT NULL AND resource_id<>$1 GROUP BY resource_id HAVING count(*)>=3 ORDER BY resource_id LIMIT 1`, failedResource).Scan(&resource, &newest, &oldest); e != nil {
			t.Fatal("no multi-event resource", e)
		}
		before := scalar(`SELECT epoch||'|'||revision||'|'||event_id||'|'||applied_at FROM spatial.resource_invalidations WHERE resource_id=$1`, resource)
		for _, replay := range []string{newest, oldest} {
			exec(t, `UPDATE spatial.mutation_outbox SET delivered_at=NULL WHERE event_id=$1`, replay)
			if out, e = s.Dispatch(ctx, policy, 100, recording); e != nil || out != (access.Dispatched{Delivered: 1}) || deliveries[replay] != 2 {
				t.Fatal("redelivery", replay, out, e)
			}
			if after := scalar(`SELECT epoch||'|'||revision||'|'||event_id||'|'||applied_at FROM spatial.resource_invalidations WHERE resource_id=$1`, resource); after != before {
				t.Fatal("replay moved the watermark", before, after)
			}
		}
		if scalar(`SELECT count(*)::text FROM spatial.resource_invalidations`) != scalar(`SELECT count(DISTINCT resource_id)::text FROM spatial.mutation_outbox WHERE delivered_at IS NOT NULL`) {
			t.Fatal("one watermark per delivered resource")
		}
	})
	t.Run("AuditAndReceiptImmutabilityAndServiceIsolation", func(t *testing.T) {
		for _, sql := range []string{`DELETE FROM spatial.permission_events`, `UPDATE spatial.permission_events SET operation='edit'`, `DELETE FROM spatial.mutation_receipts`, `UPDATE spatial.mutation_outbox SET operation='withdraw'`, `INSERT INTO spatial.mutation_outbox(event_id) VALUES(gen_random_uuid())`, `DELETE FROM spatial.resource_invalidations`, `UPDATE spatial.resource_invalidations SET resource_id=gen_random_uuid()`, `DELETE FROM spatial.mutation_outbox`} {
			if _, e := pool.Exec(ctx, sql); e == nil {
				t.Fatal("service changed immutable event/receipt")
			}
		}
		for _, dsn := range material.DeniedDSNs {
			db, e := pgx.Connect(ctx, dsn)
			if e != nil {
				t.Fatal("role connection")
			}
			for _, table := range []string{"permission_events", "mutation_receipts", "mutation_outbox", "resource_invalidations"} {
				if _, e = db.Exec(ctx, `SELECT * FROM spatial.`+table); e == nil {
					t.Fatal("unrelated service accessed audit")
				}
			}
			db.Close(ctx)
		}
	})
	t.Run("SecurityJournalReplaysALostRevokeBeforeTheFenceOpens", func(t *testing.T) {
		// P15-T012: a revoke acknowledged before a restore point that lost it is
		// replayed from the independent journal before protected serving resumes.
		key := []byte("p15-t012-security-journal-key-32")
		dir := t.TempDir()
		w, e := securityjournal.Open(ctx, dir, "edge-fixture", key)
		if e != nil {
			t.Fatal(e)
		}
		access.UseSecurityJournal(w)
		defer func() { access.UseSecurityJournal(nil); w.Close() }()
		owner := principals["editor-a"]
		ownerIssuer, ownerSubject, _, _ := owner.Authority()
		viewer := material.Subjects["viewer"]
		grants := func(id string) int {
			var n int
			if e := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, id, c.Issuer, viewer).Scan(&n); e != nil {
				t.Fatal(e)
			}
			return n
		}
		kept, lost := newID(40), newID(41)
		for _, id := range []string{kept, lost} {
			if e := s.Create(ctx, owner, id, "area", nil); e != nil {
				t.Fatal(e)
			}
			if e := s.Grant(ctx, owner, id, 1, c.Issuer, viewer, []string{"read"}); e != nil {
				t.Fatal(e)
			}
		}
		// A revoke without a replayable key cannot be journaled, so it is refused.
		if e := s.Revoke(ctx, owner, kept, 1, c.Issuer, viewer); !errors.Is(e, access.ErrDenied) || grants(kept) != 1 {
			t.Fatal("keyless revoke acknowledged without a journal entry", e)
		}
		revoke := func(id, key string) access.Mutation {
			return access.Mutation{Key: key, Action: "revoke", ID: id, Expected: 1, GranteeIssuer: c.Issuer, GranteeSubject: viewer}
		}
		acked, e := s.Mutate(ctx, owner, revoke(kept, "journal-revoke-key-0040"), nil)
		if e != nil || grants(kept) != 0 {
			t.Fatal(e)
		}
		h, e := securityjournal.Load(ctx, dir, key)
		if e != nil || len(h.Entries) != 1 || h.Entries[0].Entry.Receipt != acked || h.Entries[0].Entry.Command.Key != "journal-revoke-key-0040" || h.Entries[0].Entry.ActorSubject != ownerSubject {
			t.Fatal("acknowledged revoke not journaled", e, h.Entries)
		}
		// The restore lost this acknowledged revoke: the journal holds it, the
		// database never saw it.
		if e := w.Record(ctx, access.Journaled{ActorIssuer: ownerIssuer, ActorSubject: ownerSubject, Command: revoke(lost, "journal-lost-revoke-0041"), Receipt: access.Receipt{EventID: "05400000-0000-4000-8000-0000000004f1", ResourceID: lost, Revision: 1, Epoch: 3}}); e != nil {
			t.Fatal(e)
		}
		events := count("permission_events", lost)
		if grants(lost) != 1 {
			t.Fatal("lost revoke precondition")
		}
		reconciler := func(dir string) *securityrecovery.Reconciler {
			return &securityrecovery.Reconciler{Dir: dir, Key: key, Domains: []*securityrecovery.Domain{{Schema: "spatial", Authority: s, Withdraw: map[string]securityrecovery.Replayer{}, Scope: func(string) recoveryfence.Scope { return recoveryfence.Areas }}}}
		}
		reconcile := func(r *securityrecovery.Reconciler) (*recoveryfence.Fence, error) {
			f, e := recoveryfence.New([]recoveryfence.Scope{recoveryfence.Areas}, 1024, 1, nil)
			if e != nil {
				t.Fatal(e)
			}
			return f, f.Reconcile(ctx, f.Ticket(), recoveryfence.Areas, r.Review(recoveryfence.Areas))
		}
		r := reconciler(dir)
		f, e := reconcile(r)
		if e != nil || !f.Ready(recoveryfence.Areas) {
			t.Fatal("reconciled scope stayed fenced", e)
		}
		if grants(lost) != 0 || count("permission_events", lost) != events+1 {
			t.Fatal("lost revoke was not replayed")
		}
		if rep := r.Reports(); len(rep) != 1 || rep[0].Replayed != 1 || rep[0].AlreadyApplied != 1 || len(rep[0].JournalFiles) != 1 {
			t.Fatal("reconciliation report", rep)
		}
		var watermark, epoch int64
		if e := admin.QueryRow(ctx, `SELECT (SELECT epoch FROM spatial.resource_invalidations WHERE resource_id=$1),(SELECT epoch FROM spatial.resource_authorities WHERE id=$1)`, lost).Scan(&watermark, &epoch); e != nil || watermark != epoch {
			t.Fatal("replayed revoke invalidation not delivered", watermark, epoch, e)
		}
		// A second restart replays nothing new.
		r = reconciler(dir)
		if f, e = reconcile(r); e != nil || !f.Ready(recoveryfence.Areas) || count("permission_events", lost) != events+1 {
			t.Fatal("repeated reconciliation", e)
		}
		if rep := r.Reports(); rep[0].Replayed != 0 || rep[0].AlreadyApplied != 2 {
			t.Fatal("repeat replayed again", rep)
		}
		if h, e = securityjournal.Load(ctx, dir, key); e != nil || len(h.Entries) != 2 {
			t.Fatal("replays were journaled again", e, len(h.Entries))
		}
		// Effective state that contradicts the newest journaled revoke stays fenced.
		exec(t, `INSERT INTO spatial.resource_grants VALUES($1,$2,$3,ARRAY['read'])`, lost, c.Issuer, viewer)
		r = reconciler(dir)
		if f, e = reconcile(r); e == nil || f.Ready(recoveryfence.Areas) {
			t.Fatal("contradicting grant opened the fence")
		}
		if e := r.Review(recoveryfence.Areas).VerifyCurrent(ctx); !errors.Is(e, securityrecovery.ErrState) {
			t.Fatal("contradiction cause", e)
		}
		exec(t, `DELETE FROM spatial.resource_grants WHERE resource_id=$1`, lost)
		// A journal started after the restored database's newest authority event
		// cannot prove nothing was lost in between.
		time.Sleep(1100 * time.Millisecond)
		late := t.TempDir()
		lw, e := securityjournal.Open(ctx, late, "edge-fixture", key)
		if e != nil {
			t.Fatal(e)
		}
		lw.Close()
		r = reconciler(late)
		if f, e = reconcile(r); e == nil || f.Ready(recoveryfence.Areas) {
			t.Fatal("non-covering journal opened the fence")
		}
		if e := r.Review(recoveryfence.Areas).ReconcileHistory(ctx); !errors.Is(e, securityrecovery.ErrCoverage) {
			t.Fatal("coverage cause", e)
		}
	})
	t.Run("ASignedApprovalStandsInForLostHistory", func(t *testing.T) {
		// P15-T031 step 5: the journal is gone. Only an approval signed by the
		// administrator, for this exact database, opens a scope; what it does not
		// keep is closed, and nothing opens by itself afterwards.
		journalKey := []byte("p15-t031-security-journal-key-32")
		dir := t.TempDir()
		time.Sleep(20 * time.Millisecond)
		w, e := securityjournal.Open(ctx, dir, "edge-fixture", journalKey)
		if e != nil {
			t.Fatal(e)
		}
		access.UseSecurityJournal(w)
		defer func() { access.UseSecurityJournal(nil); w.Close() }()
		public, private, _ := ed25519.GenerateKey(nil)
		pack := func(parts ...[]byte) []byte {
			var out []byte
			for _, p := range parts {
				out = append(binary.BigEndian.AppendUint32(out, uint32(len(p))), p...)
			}
			return out
		}
		blob := pack([]byte("ssh-ed25519"), public)
		approver := "ssh-ed25519 " + base64.StdEncoding.EncodeToString(blob)
		type object = map[string]any
		owner := principals["editor-a"]
		_, ownerSubject, _, _ := owner.Authority()
		party := func(subject string) object { return object{"issuer": c.Issuer, "subject": subject} }
		viewer, other := material.Subjects["viewer"], material.Subjects["editor-b"]
		// Earlier cases leave their own grants and publications; this one starts from none.
		exec(t, `DELETE FROM spatial.resource_grants`)
		exec(t, `UPDATE spatial.resource_authorities SET visibility='private',publication='draft'`)
		id := newID(50)
		access.UseSecurityJournal(nil) // the state from before the loss is not in this journal
		if e := s.Create(ctx, owner, id, "area", nil); e != nil {
			t.Fatal(e)
		}
		for _, subject := range []string{viewer, other} {
			if e := s.Grant(ctx, owner, id, 1, c.Issuer, subject, []string{"read"}); e != nil {
				t.Fatal(e)
			}
		}
		// The journal must start after those grants for its history to be lost.
		w.Close()
		dir = t.TempDir()
		if w, e = securityjournal.Open(ctx, dir, "edge-fixture", journalKey); e != nil {
			t.Fatal(e)
		}
		access.UseSecurityJournal(w)
		plan := func(change func(object)) *securityrecovery.Approval {
			t.Helper()
			var events int64
			var digest string
			if e := admin.QueryRow(ctx, `SELECT count(*),encode(sha256(convert_to(string_agg(id::text,',' ORDER BY recorded_at,id),'UTF8')),'hex') FROM spatial.permission_events`).Scan(&events, &digest); e != nil {
				t.Fatal(e)
			}
			h, e := securityjournal.Load(ctx, dir, journalKey)
			if e != nil {
				t.Fatal(e)
			}
			accounts := []object{}
			rows, e := admin.Query(ctx, `SELECT issuer,subject,role FROM spatial.actor_authorities WHERE approved AND active`)
			if e != nil {
				t.Fatal(e)
			}
			for rows.Next() {
				var issuer, subject, role string
				if e := rows.Scan(&issuer, &subject, &role); e != nil {
					t.Fatal(e)
				}
				accounts = append(accounts, object{"schema": "spatial", "issuer": issuer, "subject": subject, "role": role})
			}
			rows.Close()
			item := func(subject, decision string) object {
				return object{"schema": "spatial", "id": id, "kind": "area", "revision": 1, "grantee": party(subject), "permissions": []string{"read"}, "by": party(ownerSubject), "decision": decision}
			}
			value := object{"schema_version": 1, "created_at": time.Now(), "expires_at": time.Now().Add(time.Hour), "scopes": []string{"areas"},
				"journal": h.State, "ledgers": object{"spatial": object{"events": events, "sha256": digest}}, "accounts": accounts, "items": []object{item(other, "keep"), item(viewer, "close")}}
			change(value)
			statement, _ := json.Marshal(value)
			sum := sha512.Sum512(statement)
			body := append([]byte("SSHSIG"), pack([]byte("maps-recovery-approval"), nil, []byte("sha512"), sum[:])...)
			raw := append([]byte("SSHSIG\x00\x00\x00\x01"), pack(blob, []byte("maps-recovery-approval"), nil, []byte("sha512"), pack([]byte("ssh-ed25519"), ed25519.Sign(private, body)))...)
			file, _ := json.Marshal(object{"statement": string(statement), "signature": string(pem.EncodeToMemory(&pem.Block{Type: "SSH SIGNATURE", Bytes: raw}))})
			path := t.TempDir() + "/approval.json"
			if e := os.WriteFile(path, file, 0o600); e != nil {
				t.Fatal(e)
			}
			a, e := securityrecovery.LoadApproval(path, approver)
			if e != nil {
				t.Fatal(e)
			}
			return a
		}
		start := func(a *securityrecovery.Approval) (*recoveryfence.Fence, *securityrecovery.Reconciler) {
			f, e := recoveryfence.New([]recoveryfence.Scope{recoveryfence.Areas, recoveryfence.Roads}, 1024, 1, nil)
			if e != nil {
				t.Fatal(e)
			}
			return f, &securityrecovery.Reconciler{Dir: dir, Key: journalKey, Approval: a, Journal: w, Domains: []*securityrecovery.Domain{{Schema: "spatial", Authority: s, Withdraw: map[string]securityrecovery.Replayer{}, Scope: func(string) recoveryfence.Scope { return recoveryfence.Areas }}}}
		}
		reapprove := func(a *securityrecovery.Approval) (bool, error) {
			f, r := start(a)
			review := r.Review(recoveryfence.Areas)
			var cause error
			e := f.Reapprove(ctx, f.Ticket(), recoveryfence.Areas, func(ctx context.Context) error { cause = review.ReconcileHistory(ctx); return cause }, review.Invalidate, review.VerifyCurrent)
			return e == nil && f.Ready(recoveryfence.Areas), cause
		}
		automatic := func(scope recoveryfence.Scope) error {
			_, r := start(nil)
			return r.Review(scope).ReconcileHistory(ctx)
		}
		granted := func(subject string) (n int) {
			if e := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.resource_grants WHERE resource_id=$1 AND subject=$2`, id, subject).Scan(&n); e != nil {
				t.Fatal(e)
			}
			return n
		}
		if e := automatic(recoveryfence.Areas); !errors.Is(e, securityrecovery.ErrCoverage) {
			t.Fatal("lost history did not fence", e)
		}
		before := count("permission_events", id)
		for name, bad := range map[string]struct {
			change func(object)
			cause  error
		}{
			"an open grant left out":       {func(v object) { v["items"] = v["items"].([]object)[:1] }, securityrecovery.ErrUnreviewed},
			"other permissions than now":   {func(v object) { v["items"].([]object)[0]["permissions"] = []string{"edit"} }, securityrecovery.ErrUnreviewed},
			"an approved account left out": {func(v object) { v["accounts"] = v["accounts"].([]object)[1:] }, securityrecovery.ErrUnreviewed},
			"another role than now":        {func(v object) { v["accounts"].([]object)[0]["role"] = "viewer" }, securityrecovery.ErrUnreviewed},
			"another database":             {func(v object) { v["ledgers"].(object)["spatial"].(object)["events"] = 1 }, securityrecovery.ErrLedger},
			"another journal":              {func(v object) { v["journal"] = "other" }, securityjournal.ErrSpent},
			"no ledger":                    {func(v object) { v["ledgers"] = object{} }, securityrecovery.ErrLedger},
			"expired": {func(v object) {
				v["created_at"], v["expires_at"] = time.Now().Add(-2*time.Hour), time.Now().Add(-time.Hour)
			}, securityrecovery.ErrExpired},
		} {
			if open, cause := reapprove(plan(bad.change)); open || !errors.Is(cause, bad.cause) {
				t.Fatal(name, open, cause)
			}
		}
		if granted(viewer) != 1 || count("permission_events", id) != before {
			t.Fatal("a refused approval changed something")
		}
		approval := plan(func(object) {})
		if open, cause := reapprove(approval); !open {
			t.Fatal("the signed approval did not open the scope", cause)
		}
		if granted(viewer) != 0 || granted(other) != 1 || count("permission_events", id) != before+1 {
			t.Fatal("the grants do not match the approval")
		}
		// The close made the journal look recent. A scope nobody approved stays shut;
		// the approved one is proven.
		if e := automatic(recoveryfence.Roads); !errors.Is(e, securityrecovery.ErrCoverage) {
			t.Fatal("work done under one approval opened another scope", e)
		}
		if e := automatic(recoveryfence.Areas); e != nil {
			t.Fatal("the approved scope is not proven", e)
		}
		// Another edge applies the same approval, also after people work again.
		if e := s.Grant(ctx, owner, id, 1, c.Issuer, viewer, []string{"read"}); e != nil {
			t.Fatal(e)
		}
		if open, cause := reapprove(approval); !open || granted(viewer) != 1 || count("permission_events", id) != before+2 {
			t.Fatal("a second edge", open, cause)
		}

		// The same copy is restored once more. What was revoked since stays revoked.
		mutations := 0
		revoke := func(resource, subject string) {
			t.Helper()
			mutations++
			if _, e := s.Mutate(ctx, owner, access.Mutation{Key: fmt.Sprintf("after-reapproval-%04d", mutations), Action: "revoke", ID: resource, Expected: 1, GranteeIssuer: c.Issuer, GranteeSubject: subject}, nil); e != nil {
				t.Fatal(e)
			}
		}
		journal := func(instance string) {
			t.Helper()
			w.Close()
			dir = t.TempDir()
			if w, e = securityjournal.Open(ctx, dir, instance, journalKey); e != nil {
				t.Fatal(e)
			}
			access.UseSecurityJournal(w)
		}
		ledger := []string{"permission_events", "resource_grants", "resource_authorities", "mutation_outbox", "resource_invalidations", "mutation_receipts"}
		keepAll := func(v object) { v["items"].([]object)[1]["decision"] = "keep" }
		exec(t, `CREATE SCHEMA t0`)
		defer exec(t, `DROP SCHEMA t0 CASCADE`)
		restore := func() {
			t.Helper()
			sql := `BEGIN; SET LOCAL session_replication_role=replica;`
			for _, n := range ledger {
				sql += `DELETE FROM spatial.` + n + `; INSERT INTO spatial.` + n + ` SELECT * FROM t0.` + n + `;`
			}
			exec(t, sql+`COMMIT`)
		}
		journal("edge-fixture")
		for _, n := range ledger {
			exec(t, `CREATE TABLE t0.`+n+` AS SELECT * FROM spatial.`+n)
		}
		approval = plan(keepAll)
		if open, cause := reapprove(approval); !open || granted(other) != 1 {
			t.Fatal("an approval that keeps everything", open, cause)
		}
		revoke(id, other)
		restore()
		if granted(other) != 1 {
			t.Fatal("the restored copy should not know the revoke")
		}
		if open, cause := reapprove(approval); !open || granted(other) != 0 || granted(viewer) != 1 {
			t.Error("a revoke made after the approval was not applied again", open, cause, granted(other))
		}
		restore()
		if e := automatic(recoveryfence.Areas); e != nil || granted(other) != 0 {
			t.Error("the same copy, started without the approval", e, granted(other))
		}

		// An approval opens only the copy it was made for, not a later one.
		restore()
		journal("edge-fixture")
		access.UseSecurityJournal(nil)
		approval = plan(keepAll)
		later := newID(51)
		if e := s.Create(ctx, owner, later, "area", nil); e != nil {
			t.Fatal(e)
		}
		if e := s.Grant(ctx, owner, later, 1, c.Issuer, viewer, []string{"read"}); e != nil {
			t.Fatal(e)
		}
		if open, cause := reapprove(approval); open || !errors.Is(cause, securityrecovery.ErrLedger) {
			t.Error("a later copy opened with an earlier approval", open, cause)
		}
		// Not even after the approval opened its own copy, with or without it.
		exec(t, `CREATE TABLE t0.later AS SELECT * FROM spatial.permission_events WHERE resource_id='`+later+`'`)
		restore()
		if open, cause := reapprove(approval); !open {
			t.Fatal("its own copy", cause)
		}
		exec(t, `BEGIN; SET LOCAL session_replication_role=replica; INSERT INTO spatial.resource_authorities SELECT (jsonb_populate_record(a,jsonb_build_object('id','`+later+`'))).* FROM spatial.resource_authorities a WHERE id='`+id+`'; INSERT INTO spatial.permission_events SELECT * FROM t0.later; COMMIT`)
		if open, cause := reapprove(approval); open || !errors.Is(cause, securityrecovery.ErrLedger) {
			t.Error("a later copy opened once the approval had been used", open, cause)
		}
		if e := automatic(recoveryfence.Areas); !errors.Is(e, securityrecovery.ErrCoverage) {
			t.Error("a later copy opened without an approval", e)
		}

		// Two edges share the journal. Without one of their files it proves nothing.
		journal("edge-1")
		first := w
		defer first.Close()
		second, e := securityjournal.Open(ctx, dir, "edge-2", journalKey)
		if e != nil {
			t.Fatal(e)
		}
		defer second.Close()
		if e := s.Grant(ctx, owner, later, 1, c.Issuer, other, []string{"read"}); e != nil {
			t.Fatal(e)
		}
		exec(t, `CREATE SCHEMA t2`)
		defer exec(t, `DROP SCHEMA t2 CASCADE`)
		for _, n := range ledger {
			exec(t, `CREATE TABLE t2.`+n+` AS SELECT * FROM spatial.`+n)
		}
		// The host is lost and only its hourly backup is left: the database and the
		// journal of one moment, before a change that was acknowledged.
		live, backup := dir, t.TempDir()
		if e := hourly(dir, backup); e != nil {
			t.Fatal(e)
		}
		access.UseSecurityJournal(second)
		revoke(later, other)
		back := func(schema string) {
			t.Helper()
			sql := `BEGIN; SET LOCAL session_replication_role=replica;`
			for _, n := range ledger {
				sql += `DELETE FROM spatial.` + n + `; INSERT INTO spatial.` + n + ` SELECT * FROM ` + schema + `.` + n + `;`
			}
			exec(t, sql+`COMMIT`)
		}
		back("t2")
		dir = backup
		for range 2 {
			if e := automatic(recoveryfence.Areas); !errors.Is(e, securityrecovery.ErrCoverage) {
				t.Error("a backup's journal passes as whole", e)
			}
		}
		dir = live
		revoke(later, viewer)
		if e := automatic(recoveryfence.Areas); e != nil {
			t.Fatal("a whole journal of two edges", e)
		}
		lost, _ := filepath.Glob(dir + "/edge-2*.jsonl")
		if len(lost) != 1 {
			t.Fatal(lost)
		}
		if e := os.Remove(lost[0]); e != nil {
			t.Fatal(e)
		}
		// The edge starts again under its own name before anybody checks, and the copy
		// from before its change is restored. The scope stays closed.
		second.Close()
		again, e := securityjournal.Open(ctx, dir, "edge-2", journalKey)
		if e != nil {
			t.Fatal(e)
		}
		defer again.Close()
		back("t2")
		for range 2 {
			if e := automatic(recoveryfence.Areas); !errors.Is(e, securityrecovery.ErrCoverage) {
				t.Error("a journal without one edge's file passes as whole", e)
			}
		}
	})
	t.Log("real_https_response_lost_after_commit=true atomic_domain_audit_outbox_receipt=true current_grant_checked_before_retry=true redacted_canaries_absent=true outbox_delivery=at_least_once_bounded_backoff_dead_letter_monotonic_watermark")
}

// hourly is the copy the hourly backup keeps of a journal: its files, without the
// register (JOURNAL_COPY_PY in scripts/deploy/operate.py).
func hourly(from, to string) error {
	if err := os.CopyFS(to, os.DirFS(from)); err != nil {
		return err
	}
	return os.Remove(filepath.Join(to, "register.json"))
}
