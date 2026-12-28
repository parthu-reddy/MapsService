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
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"strings"
	"sync"
	"sync/atomic"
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
	exec(`CREATE TABLE platform.release_topology_fixture(set_name text,code text,geom public.geometry(MultiPolygon,4326),PRIMARY KEY(set_name,code))`)
	register := func(name string) (Manifest, map[string]Artifact) {
		t.Helper()
		m, as, ps := fixture(name, 86400)
		if name == "release-a" || name == "release-b" {
			shift := 0.0
			if name == "release-b" {
				shift = .1
			}
			exec(`INSERT INTO platform.release_topology_fixture VALUES($1,'123456',public.ST_Multi(public.ST_MakeEnvelope(77,12,77.01,12.01,4326))),($1,'234567',public.ST_Multi(public.ST_MakeEnvelope(77.01+$2,12,77.02+$2,12.01,4326)))`, name, shift)
			ps["postal"] = []byte(scalar(`SELECT jsonb_agg(jsonb_build_array(code,encode(public.ST_AsEWKB(geom),'hex')) ORDER BY code)::text FROM platform.release_topology_fixture WHERE set_name=$1`, name))
			ps["adjacency"] = []byte(scalar(`SELECT jsonb_build_object('left','123456','right','234567','shared_metres',public.ST_Length(public.ST_Intersection(public.ST_Boundary(a.geom),public.ST_Boundary(b.geom))::public.geography),'boundary_payload_sha256',encode(sha256($2::bytea),'hex'))::text FROM platform.release_topology_fixture a JOIN platform.release_topology_fixture b ON a.set_name=b.set_name AND a.code='123456' AND b.code='234567' WHERE a.set_name=$1`, name, ps["postal"]))
		}
		// Freeze actual postal/adjacency payloads and rebuild exact authored
		// descriptor dependencies, so A1 cannot be paired with different B2.
		for _, entry := range fixtureOrder {
			k := entry.kind
			artifact := as[k]
			artifact.PayloadSHA256 = digest.Hex(ps[k])
			artifact.Requires = map[string]Ref{}
			for _, dep := range entry.deps {
				artifact.Requires[dep] = m.Components[dep]
			}
			raw, _ := json.Marshal(artifact)
			m.Components[k] = Ref{Release: name, SHA256: digest.Hex(raw)}
			as[k] = artifact
			exec(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES($1,$2,$3,$4,true,true,$5)`, m.Components[k].SHA256, raw, ps[k], artifact.PayloadSHA256, digest.Hex([]byte("independent registry review")))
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
		r, e := s.Review(ctx, p, next(), r.SHA256, r.CandidateRevision, true, digest.Hex([]byte("independent publisher QA")))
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
			var mixed Manifest
			rawManifest, _ := json.Marshal(m1)
			_ = json.Unmarshal(rawManifest, &mixed)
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
		var connected, separated float64
		for name, dst := range map[string]*float64{"release-a": &connected, "release-b": &separated} {
			if err := admin.QueryRow(ctx, `SELECT public.ST_Length(public.ST_Intersection(public.ST_Boundary(a.geom),public.ST_Boundary(b.geom))::public.geography) FROM platform.release_topology_fixture a JOIN platform.release_topology_fixture b ON a.set_name=b.set_name AND a.code='123456' AND b.code='234567' WHERE a.set_name=$1`, name).Scan(dst); err != nil {
				t.Fatal(err)
			}
		}
		if connected < 1000 || connected > 1200 || separated != 0 {
			t.Fatal("independent postal topology oracle", connected, separated)
		}
		raw, _ := json.Marshal(map[string]any{"b1_shared_metres": connected, "b2_shared_metres": separated, "b1": m1.Components["postal"], "a1": m1.Components["adjacency"], "b2": m2.Components["postal"], "a2": m2.Components["adjacency"], "scope": "Actual PostGIS authored boundary/adjacency payloads; synthetic registry admission only"})
		if err := os.WriteFile("/proof/postal-topology.json", raw, 0600); err != nil {
			t.Fatal(err)
		}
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
		var bad Manifest
		rawManifest, _ := json.Marshal(m1)
		_ = json.Unmarshal(rawManifest, &bad)
		bad.Name = "missing"
		bad.Components["graph"] = Ref{"missing", digest.Hex([]byte("missing"))}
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
			var m Manifest
			rawManifest, _ := json.Marshal(m1)
			_ = json.Unmarshal(rawManifest, &m)
			m.MaxSourceSkewSeconds = limit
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
		if _, e := s.Review(ctx, a, next(), r1.SHA256, 1, true, digest.Hex([]byte("qa"))); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		if _, e := s.Review(ctx, principal{p.subject, p.expires, false}, next(), r1.SHA256, 1, true, digest.Hex([]byte("qa"))); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		own, _ := register("publisher-own")
		owned, e := s.Prepare(ctx, p, next(), own)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.Review(ctx, p, next(), owned.SHA256, 1, true, digest.Hex([]byte("qa"))); !errors.Is(e, access.ErrDenied) {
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
	var raceExpected int64
	t.Run("ConcurrentPublishCASAndDurableRetry", func(t *testing.T) {
		publish(r1)
		active, beforeSkew := current(), counts()
		overLimit := m2
		overLimit.Name = "over-limit-skew"
		overLimit.MaxSourceSkewSeconds = 86399
		if _, err := s.Prepare(ctx, a, next(), overLimit); !errors.Is(err, ErrCompatibility) {
			t.Fatal("over-limit candidate reached durable publication workflow", err)
		}
		if after := current(); after.SHA256 != active.SHA256 || after.Revision != active.Revision || counts() != beforeSkew {
			t.Fatal("over-limit skew changed active state or audit counts")
		}
		rev := active.Revision
		raceExpected = rev
		var reading atomic.Bool
		reading.Store(true)
		firstRead := make(chan struct{})
		var signalRead sync.Once
		readerDone := make(chan error, 1)
		observed := make(chan Snapshot, 32)
		go func() {
			for reading.Load() {
				v, err := s.Current(ctx)
				if err != nil {
					signalRead.Do(func() { close(firstRead) })
					readerDone <- err
					return
				}
				if v.Manifest == nil || len(v.Manifest.Components) != 21 || (v.SHA256 != r1.SHA256 && v.SHA256 != r2.SHA256) {
					signalRead.Do(func() { close(firstRead) })
					readerDone <- ErrCompatibility
					return
				}
				select {
				case observed <- v:
				default:
				}
				signalRead.Do(func() { close(firstRead) })
			}
			readerDone <- nil
		}()
		select {
		case <-firstRead:
		case <-ctx.Done():
			t.Fatal("reader start", ctx.Err())
		}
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
		reading.Store(false)
		if err := <-readerDone; err != nil {
			t.Fatal("concurrent manifest reader", err)
		}
		close(observed)
		observations := []Snapshot{}
		for v := range observed {
			observations = append(observations, v)
		}
		if len(observations) == 0 {
			t.Fatal("no concurrent reader observed")
		}
		raw, _ := json.Marshal(observations)
		if err := os.WriteFile("/proof/publisher-reader-contexts.json", raw, 0600); err != nil {
			t.Fatal(err)
		}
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
		for i := 0; i < 8; i++ {
			var hash string
			var manifestRaw []byte
			if err := admin.QueryRow(ctx, `SELECT a.release_sha256,s.document FROM platform.release_active a JOIN platform.release_sets s ON s.sha256=a.release_sha256 WHERE singleton`).Scan(&hash, &manifestRaw); err != nil {
				t.Fatal(err)
			}
			manifest, err := Decode(manifestRaw)
			if err != nil {
				t.Fatal(err)
			}
			v := Snapshot{SHA256: hash, Manifest: &manifest}
			if v.SHA256 != before.SHA256 || v.Manifest == nil || len(v.Manifest.Components) != 21 {
				t.Fatal("partial concurrent context")
			}
			for _, kind := range []string{"postal", "tiles", "style", "graph", "profiles", "search"} {
				ref := v.Manifest.Components[kind]
				if ref.SHA256 == "" || ref != before.Manifest.Components[kind] {
					t.Fatal("partial service reference", kind)
				}
			}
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
		r, e := s.Review(ctx, p, next(), r1.SHA256, 2, false, digest.Hex([]byte("withdrawal QA")))
		if e != nil {
			t.Fatal(e)
		}
		if current().Manifest != nil {
			t.Fatal("rejected active not withdrawn")
		}
		empty, e := s.AcquireSnapshot(ctx, "", time.Hour)
		if e != nil || empty.Current.Manifest != nil || empty.Selected.Manifest != nil || empty.Remaining != 0 {
			t.Fatal("atomic empty publication exposed an admitted context", e)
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
	t.Run("RollbackRetentionMinimumPriorAndSharedReferenceInventory", func(t *testing.T) { retentionInventoryFixture(t, ctx, admin, s, a, p, next, current, counts) })
	t.Run("GeneratedPayloadGCDryRunCutoffAndReferenceFence", func(t *testing.T) {
		generatedGCFixture(t, ctx, admin, s, current, counts)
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
		if _, e := s.Switch(ctx, racePublisher, raceKey, raceWinner.SHA256, raceExpected, false); e != nil {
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
