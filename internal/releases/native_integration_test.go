//go:build integration

package releases

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
	"os"
	"strings"
	"sync"
	"testing"
	"time"
)

type principal struct {
	subject string
	expires time.Time
	mfa     bool
}

func (p principal) Authority() (string, string, bool, time.Time) {
	return "urn:release-fixture", p.subject, p.mfa, p.expires
}
func dsn(t *testing.T, name string) string {
	t.Helper()
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("DSN file missing")
	}
	return strings.TrimSpace(string(b))
}
func requireOwned(t *testing.T) {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("run scripts/releases/probe.py")
	}
}
func TestNativeReleases(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 130*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal("connect")
	}
	defer admin.Close(context.Background())
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var v string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&v); e != nil {
			t.Fatal(e)
		}
		return v
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"spatial", "routing", "martin", "ingest"} {
		c, e := pgx.ParseConfig(dsn(t, name))
		if e != nil {
			t.Fatal(e)
		}
		sql := scalar(`SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password)
		exec(sql)
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{c.User}.Sanitize())
	}
	pc, _ := pgxpool.ParseConfig(dsn(t, "spatial"))
	pc.MaxConns = 6
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s := Store{DB: pool, Engineering: true}
	a := principal{"author", time.Now().Add(time.Hour), true}
	p := principal{"publisher", a.expires, true}
	q := principal{"publisher-two", a.expires, true}
	for _, who := range []principal{a, p, q} {
		role := "publisher"
		if who.subject == "author" {
			role = "editor"
		}
		exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:release-fixture',$1,$2,true)`, who.subject, role)
	}
	key := 0
	next := func() string { key++; return fmt.Sprintf("release-command-%06d", key) }
	register := func(name string) (Manifest, map[string]Artifact) {
		t.Helper()
		m, as, ps := fixture(name, 86400)
		for k, artifact := range as {
			raw, _ := json.Marshal(artifact)
			exec(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES($1,$2,$3,$4,true,true,$5)`, m.Components[k].SHA256, raw, ps[k], artifact.PayloadSHA256, digest([]byte("independent registry review")))
		}
		return m, as
	}
	prepare := func(m Manifest) Receipt {
		t.Helper()
		r, e := s.Prepare(ctx, a, next(), m)
		if e != nil {
			t.Fatal("prepare", e)
		}
		return r
	}
	admit := func(r Receipt) Receipt {
		t.Helper()
		r, e := s.Review(ctx, p, next(), r.SHA256, r.CandidateRevision, true, digest([]byte("independent publisher QA")))
		if e != nil {
			t.Fatal("admit", e)
		}
		return r
	}
	current := func() Snapshot {
		t.Helper()
		v, e := s.Current(ctx)
		if e != nil {
			t.Fatal("current", e)
		}
		return v
	}
	publish := func(r Receipt) Receipt {
		t.Helper()
		r, e := s.Switch(ctx, p, next(), r.SHA256, current().Revision, false)
		if e != nil {
			t.Fatal("publish", e)
		}
		return r
	}
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM platform.release_sets)::text||'/'||(SELECT count(*) FROM platform.release_events)::text||'/'||(SELECT count(*) FROM platform.release_outbox)::text`)
	}
	if out := os.Getenv("MAPS_RELEASE_MANIFEST_EVIDENCE"); out != "" {
		m, _, _ := fixture("schema-observation", 86400)
		raw, _ := json.Marshal(m)
		if e := os.WriteFile(out, raw, 0600); e != nil {
			t.Fatal(e)
		}
	}
	m1, _ := register("release-a")
	m2, _ := register("release-b")
	var r1, r2 Receipt
	assertCompatibility := func(t *testing.T) {
		t.Helper()
		before := counts()
		serving := current()
		observations := []map[string]any{}
		for _, edge := range []struct{ kind, from string }{{"postal", "release-b"}, {"adjacency", "release-b"}, {"tile_schema", "release-b"}, {"glyphs", "release-b"}, {"sprite_png", "release-b"}, {"profiles", "release-b"}, {"graph", "release-b"}, {"bindings", "release-b"}, {"controls", "release-b"}, {"templates", "release-b"}} {
			mixed, _, _ := fixture("release-a", 86400)
			mixed.Name = "mixed"
			mixed.Components[edge.kind] = m2.Components[edge.kind]
			if _, e := s.Prepare(ctx, a, next(), mixed); !errors.Is(e, ErrCompatibility) {
				t.Fatal(edge.kind, e)
			}
			observations = append(observations, map[string]any{"component": edge.kind, "candidate_release": mixed.Components[edge.kind].Release, "candidate_sha256": mixed.Components[edge.kind].SHA256, "paired_release": m1.Components[edge.kind].Release, "paired_sha256": m1.Components[edge.kind].SHA256, "active_sha256": serving.SHA256, "rejected": true})
		}
		if counts() != before {
			t.Fatal("failed gate wrote state")
		}
		if current().SHA256 != serving.SHA256 || current().Revision != serving.Revision {
			t.Fatal("compatibility refusal changed active pointer")
		}
		if serving.Manifest != nil {
			raw, _ := json.MarshalIndent(observations, "", "  ")
			if e := os.WriteFile("/proof/candidate-mismatches.json", raw, 0600); e != nil {
				t.Fatal(e)
			}
		}

	}
	t.Run("CompletePreparedSetAndInspectableContext", func(t *testing.T) {
		r1 = prepare(m1)
		r2 = prepare(m2)
		if current().Manifest != nil {
			t.Fatal("preparation published")
		}
		if r1.SHA256 == r2.SHA256 {
			t.Fatal("release identity")
		}
		if scalar(`SELECT count(*)::text FROM platform.release_artifacts`) != "42" {
			t.Fatal("required components")
		}
	})
	t.Run("ExactPostalStyleGraphBindingsAndControls", assertCompatibility)
	t.Run("MissingUnadmittedAndCorruptArtifactsRefused", func(t *testing.T) {
		bad, _, _ := fixture("release-a", 86400)
		bad.Name = "missing"
		bad.Components["graph"] = Ref{"missing", digest([]byte("missing"))}
		if _, e := s.Prepare(ctx, a, next(), bad); !errors.Is(e, ErrGate) {
			t.Fatal(e)
		}
		h := m1.Components["tiles"].SHA256
		exec(`UPDATE platform.release_artifacts SET eligible=false WHERE sha256=$1`, h)
		if _, e := s.Prepare(ctx, a, next(), m1); !errors.Is(e, ErrGate) {
			t.Fatal(e)
		}
		exec(`UPDATE platform.release_artifacts SET eligible=true WHERE sha256=$1`, h)
		// Actual corruption cannot enter storage even with operator writes.
		if _, e := admin.Exec(ctx, `UPDATE platform.release_artifacts SET payload='corrupt' WHERE sha256=$1`, h); e == nil {
			t.Fatal("payload checksum constraint")
		}
		if _, e := admin.Exec(ctx, `UPDATE platform.release_artifacts SET document='{}' WHERE sha256=$1`, h); e == nil {
			t.Fatal("descriptor checksum constraint")
		}
	})
	t.Run("ExplicitSourceSkewThresholds", func(t *testing.T) {
		for _, limit := range []int64{86399, 86400, 86401} {
			m, _, _ := fixture("release-a", limit)
			m.Name = fmt.Sprintf("skew-%d", limit)
			_, e := s.Prepare(ctx, a, next(), m)
			if (e == nil) != (limit >= 86400) {
				t.Fatal(limit, e)
			}
		}
	})
	t.Run("CurrentDistinctPublisherMFAAndAdmission", func(t *testing.T) {
		if _, e := s.Switch(ctx, p, next(), r1.SHA256, current().Revision, false); !errors.Is(e, ErrGate) {
			t.Fatal(e)
		}
		if _, e := s.Review(ctx, a, next(), r1.SHA256, 1, true, digest([]byte("qa"))); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		if _, e := s.Review(ctx, principal{p.subject, p.expires, false}, next(), r1.SHA256, 1, true, digest([]byte("qa"))); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		own, _ := register("publisher-own")
		owned, e := s.Prepare(ctx, p, next(), own)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.Review(ctx, p, next(), owned.SHA256, 1, true, digest([]byte("qa"))); !errors.Is(e, access.ErrDenied) {
			t.Fatal("self approval", e)
		}
		r1 = admit(r1)
		r2 = admit(r2)
		if current().Manifest != nil {
			t.Fatal("admission published")
		}
	})
	var raceKey string
	var raceWinner Receipt
	var racePublisher principal
	t.Run("ConcurrentPublishCASAndDurableRetry", func(t *testing.T) {
		rev := current().Revision
		var wg sync.WaitGroup
		receipts := make([]Receipt, 2)
		errs := make([]error, 2)
		keys := []string{next(), next()}
		rs := []Receipt{r1, r2}
		actors := []principal{p, q}
		for i := 0; i < 2; i++ {
			wg.Add(1)
			go func(i int) {
				defer wg.Done()
				receipts[i], errs[i] = s.Switch(ctx, actors[i], keys[i], rs[i].SHA256, rev, false)
			}(i)
		}
		wg.Wait()
		wins := 0
		for i, e := range errs {
			if e == nil {
				wins++
				raceKey = keys[i]
				raceWinner = receipts[i]
				racePublisher = actors[i]
			} else if !errors.Is(e, access.ErrStale) {
				t.Fatal(e)
			}
		}
		if wins != 1 {
			t.Fatal("CAS wins", wins)
		}
		before := counts()
		again, e := s.Switch(ctx, racePublisher, raceKey, raceWinner.SHA256, rev, false)
		if e != nil || again != raceWinner || counts() != before {
			t.Fatal("durable retry", e)
		}
		if v := current(); v.SHA256 != raceWinner.SHA256 || len(v.Manifest.Components) != 21 || !v.Synthetic {
			t.Fatal("context")
		}
		if _, e = s.Switch(ctx, racePublisher, raceKey, raceWinner.SHA256, rev+1, false); !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal(e)
		}
	})
	t.Run("ImmutableRequestSnapshotAcrossWholeSetSwitch", func(t *testing.T) {
		old := current()
		assertCompatibility(t)
		target := r1
		if old.SHA256 == r1.SHA256 {
			target = r2
		}
		publish(target)
		now := current()
		if now.SHA256 != target.SHA256 || old.SHA256 == now.SHA256 || len(old.Manifest.Components) != 21 {
			t.Fatal("mixed context")
		}
		for _, r := range old.Manifest.Components {
			if r.Release != old.Manifest.Components["graph"].Release {
				t.Fatal("old context changed")
			}
		}
	})
	t.Run("InterruptedPointerCommitLeavesKnownGood", func(t *testing.T) {
		before := current()
		count := counts()
		exec(`CREATE FUNCTION platform.release_pause() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.operation='publish' THEN PERFORM pg_sleep(5); END IF; RETURN NEW; END $$`)
		exec(`CREATE TRIGGER release_pause BEFORE INSERT ON platform.release_events FOR EACH ROW EXECUTE FUNCTION platform.release_pause()`)
		done := make(chan error, 1)
		key := next()
		go func() { _, e := s.Switch(ctx, p, key, r1.SHA256, before.Revision, false); done <- e }()
		var pid string
		deadline := time.Now().Add(2 * time.Second)
		for time.Now().Before(deadline) {
			pid = scalar(`SELECT COALESCE((SELECT pid::text FROM pg_stat_activity WHERE usename='fixture_spatial' AND wait_event='PgSleep' AND query LIKE 'INSERT INTO platform.release_events%' LIMIT 1),'')`)
			if pid != "" {
				break
			}
			time.Sleep(10 * time.Millisecond)
		}
		if pid == "" {
			t.Fatal("publication barrier not reached")
		}
		// MVCC independent observer sees the complete committed old set while the new
		// pointer and journal transaction are still uncommitted.
		if scalar(`SELECT release_sha256 FROM platform.release_active WHERE singleton`) != before.SHA256 {
			t.Fatal("partial publication exposed")
		}
		exec(`SELECT pg_terminate_backend($1::int)`, pid)
		if e := <-done; e == nil {
			t.Fatal("terminated publication succeeded")
		}
		exec(`DROP TRIGGER release_pause ON platform.release_events`)
		exec(`DROP FUNCTION platform.release_pause()`)
		if current().SHA256 != before.SHA256 || current().Revision != before.Revision || counts() != count {
			t.Fatal("interrupted mutation leaked")
		}
	})
	t.Run("CancellationAtomicAuditFailureAndPoolRecovery", func(t *testing.T) {
		before := current()
		count := counts()
		exec(`CREATE FUNCTION platform.release_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'owned injected journal failure'; END $$`)
		exec(`CREATE TRIGGER release_fail BEFORE INSERT ON platform.release_events FOR EACH ROW EXECUTE FUNCTION platform.release_fail()`)
		if _, e := s.Switch(ctx, p, next(), r1.SHA256, before.Revision, false); e == nil {
			t.Fatal("audit failure")
		}
		exec(`DROP TRIGGER release_fail ON platform.release_events`)
		exec(`DROP FUNCTION platform.release_fail()`)
		cc, stop := context.WithCancel(ctx)
		stop()
		if _, e := s.Switch(cc, p, next(), r1.SHA256, before.Revision, false); e == nil {
			t.Fatal("cancelled write")
		}
		if current().Revision != before.Revision || counts() != count {
			t.Fatal("failed mutation effects")
		}
		publish(r1)
	})
	t.Run("RevertRejectAndReadmissionNeverRepublishes", func(t *testing.T) {
		publish(r2)
		before := current()
		if _, e := s.Switch(ctx, p, next(), r1.SHA256, before.Revision, true); e != nil {
			t.Fatal(e)
		}
		r, e := s.Review(ctx, p, next(), r1.SHA256, 2, false, digest([]byte("withdrawal QA")))
		if e != nil {
			t.Fatal(e)
		}
		if current().Manifest != nil {
			t.Fatal("rejected active not withdrawn")
		}
		r = admit(r)
		if current().Manifest != nil {
			t.Fatal("readmission resurrected")
		}
		publish(r)
		if current().SHA256 != r1.SHA256 {
			t.Fatal("explicit republish")
		}
	})
	t.Run("RevokedExpiredAndAnonymousRetriesRefused", func(t *testing.T) {
		exec(`UPDATE spatial.actor_authorities SET active=false WHERE issuer='urn:release-fixture' AND subject=$1`, racePublisher.subject)
		if _, e := s.Switch(ctx, racePublisher, raceKey, raceWinner.SHA256, 1, false); !errors.Is(e, access.ErrDenied) {
			t.Fatal("revoked retry", e)
		}
		exec(`UPDATE spatial.actor_authorities SET active=true WHERE issuer='urn:release-fixture' AND subject=$1`, racePublisher.subject)
		if _, e := s.Switch(ctx, nil, next(), r1.SHA256, current().Revision, false); !errors.Is(e, access.ErrUnauthenticated) {
			t.Fatal(e)
		}
		if _, e := s.Switch(ctx, principal{p.subject, time.Now().Add(-time.Second), true}, next(), r1.SHA256, current().Revision, false); !errors.Is(e, access.ErrUnauthenticated) {
			t.Fatal(e)
		}
	})
	t.Run("ArtifactRecheckAndSyntheticAdmissionFence", func(t *testing.T) {
		before := current()
		h := m2.Components["graph"].SHA256
		exec(`UPDATE platform.release_artifacts SET eligible=false WHERE sha256=$1`, h)
		if _, e := s.Switch(ctx, p, next(), r2.SHA256, before.Revision, false); !errors.Is(e, ErrGate) {
			t.Fatal(e)
		}
		exec(`UPDATE platform.release_artifacts SET eligible=true WHERE sha256=$1`, h)
		real := Store{DB: pool}
		if _, e := real.Current(ctx); !errors.Is(e, ErrGate) {
			t.Fatal("production synthetic fence", e)
		}
		if current().SHA256 != before.SHA256 {
			t.Fatal("failed promotion replaced active")
		}
	})
	t.Run("ImmutableSQLServiceRoleAndUserDataIsolation", func(t *testing.T) {
		for _, name := range []string{"spatial", "routing", "martin", "ingest"} {
			c, e := pgx.Connect(ctx, dsn(t, name))
			if e != nil {
				t.Fatal(e)
			}
			queries := []string{`UPDATE platform.release_artifacts SET eligible=true`, `UPDATE platform.release_artifacts SET lock_guard=false`, `DELETE FROM platform.release_sets`, `UPDATE platform.release_sets SET document='{}'`, `UPDATE platform.release_events SET operation='publish'`}
			if name != "spatial" {
				queries = append(queries, `SELECT * FROM platform.release_sets`, `UPDATE platform.release_active SET revision=revision+1`)
			}
			for _, sql := range queries {
				if _, e = c.Exec(ctx, sql); e == nil {
					t.Fatal("unexpected service privilege", name, sql)
				}
			}
			c.Close(ctx)
		}
		if scalar(`SELECT count(*)::text FROM platform.release_events`) != scalar(`SELECT count(*)::text FROM platform.release_outbox`) {
			t.Fatal("audit/outbox not atomic")
		}
	})
	t.Run("QuotaAndPreconditionFailuresPreserveState", func(t *testing.T) {
		before := current()
		if _, e := s.Switch(ctx, p, next(), r2.SHA256, 0, false); !errors.Is(e, access.ErrPreconditionRequired) {
			t.Fatal(e)
		}
		if _, e := s.Switch(ctx, p, next(), r2.SHA256, before.Revision-1, false); !errors.Is(e, access.ErrStale) {
			t.Fatal(e)
		}
		exec(`INSERT INTO platform.release_sets(sha256,document,owner_issuer,owner_subject) SELECT encode(sha256(convert_to('quota-'||n,'UTF8')),'hex'),convert_to('quota-'||n,'UTF8'),'urn:release-fixture','author' FROM generate_series(1,128-(SELECT count(*)::int FROM platform.release_sets WHERE owner_subject='author')) n`)
		fresh, _ := register("quota-excess")
		if _, e := s.Prepare(ctx, a, next(), fresh); !errors.Is(e, ErrQuota) {
			t.Fatal(e)
		}
		if current().SHA256 != before.SHA256 {
			t.Fatal("quota touched active")
		}
	})
	t.Run("GlobalCandidateAndEventQuotas", func(t *testing.T) {
		before := current()
		exec(`INSERT INTO platform.release_sets(sha256,document,owner_issuer,owner_subject) SELECT encode(sha256(convert_to('global-quota-'||n,'UTF8')),'hex'),convert_to('global-quota-'||n,'UTF8'),'urn:release-fixture','author' FROM generate_series(1,1024-(SELECT count(*)::int FROM platform.release_sets)) n`)
		fresh, _ := register("global-excess")
		if _, e := s.Prepare(ctx, q, next(), fresh); !errors.Is(e, ErrQuota) {
			t.Fatal("global candidate limit", e)
		}
		exec(`INSERT INTO platform.release_events(id,actor_issuer,actor_subject,key_sha256,request_sha256,operation,release_sha256,receipt) SELECT encode(sha256(convert_to('event-'||n,'UTF8')),'hex'),'urn:release-fixture','author',encode(sha256(convert_to('key-'||n,'UTF8')),'hex'),repeat('a',64),'prepare',$1,'{}' FROM generate_series(1,8192-(SELECT count(*)::int FROM platform.release_events)) n`, r1.SHA256)
		exec(`INSERT INTO platform.release_outbox(event_id) SELECT id FROM platform.release_events WHERE id NOT IN(SELECT event_id FROM platform.release_outbox)`)
		if _, e := s.Switch(ctx, p, next(), r2.SHA256, before.Revision, false); !errors.Is(e, ErrQuota) {
			t.Fatal("event history limit", e)
		}
		// Durable retries remain possible even when history is full.
		if _, e := s.Switch(ctx, racePublisher, raceKey, raceWinner.SHA256, 1, false); e != nil {
			t.Fatal("full-history retry", e)
		}
		if current().Revision != before.Revision {
			t.Fatal("quota changed active")
		}
	})
	t.Run("DurableSeedAndReceiptRecovery", func(t *testing.T) {
		v := current()
		seed, _ := json.Marshal(map[string]any{"sha256": v.SHA256, "revision": v.Revision, "counts": counts()})
		exec(`CREATE TABLE platform.release_test_seed(document bytea)`)
		exec(`INSERT INTO platform.release_test_seed VALUES($1)`, seed)
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("pool leak")
		}
	})
	t.Run("AdmittedLookupFenceAndPayloadIntegrity", TestNativeReleaseLookup)
}
func TestNativeReleasesRecovery(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal("connect")
	}
	defer admin.Close(context.Background())
	var raw []byte
	if e = admin.QueryRow(ctx, `SELECT document FROM platform.release_test_seed`).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	var seed struct {
		SHA256   string `json:"sha256"`
		Revision int64  `json:"revision"`
		Counts   string `json:"counts"`
	}
	if json.Unmarshal(raw, &seed) != nil {
		t.Fatal("seed")
	}
	pool, e := pgxpool.New(ctx, dsn(t, "spatial"))
	if e != nil {
		t.Fatal("pool")
	}
	defer pool.Close()
	v, e := (Store{DB: pool, Engineering: true}).Current(ctx)
	if e != nil || v.SHA256 != seed.SHA256 || v.Revision != seed.Revision || len(v.Manifest.Components) != 21 {
		t.Fatal("restart context", e)
	}
	var counts string
	e = admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM platform.release_sets)::text||'/'||(SELECT count(*) FROM platform.release_events)::text||'/'||(SELECT count(*) FROM platform.release_outbox)::text`).Scan(&counts)
	if e != nil || counts != seed.Counts {
		t.Fatal("restart journal")
	}
}
