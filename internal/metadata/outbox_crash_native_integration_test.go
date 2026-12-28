//go:build integration

package metadata

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

// The independently durable subscriber is an isolated test database projection,
// not a claim that a private Java/product search projection has been mounted.
// Every delivery reads current domain state; payloads from an old event never
// become authority. The subscriber's monotonic head survives a worker kill.
func applyFixtureProjection(ctx context.Context, s SpatialStore, target *pgx.Conn, actor access.Identity, event access.Receipt, id string) error {
	if event.ResourceID != id {
		return nil
	}
	current, err := s.ReadRecord(ctx, actor, id)
	if err != nil {
		return err
	}
	_, publicErr := s.PublicRecord(ctx, id, time.Now().UTC())
	if publicErr != nil && !errors.Is(publicErr, access.ErrNotFound) {
		return publicErr
	}
	public := publicErr == nil
	var epoch int64
	if err = target.QueryRow(ctx, `SELECT epoch FROM spatial.resource_authorities WHERE id=$1`, id).Scan(&epoch); err != nil {
		return err
	}
	_, err = target.Exec(ctx, `INSERT INTO fixture_outbox.projections(resource_id,revision,epoch,visible,document_sha256,effects)
VALUES($1,$2,$3,$4,$5,1) ON CONFLICT(resource_id) DO UPDATE SET revision=EXCLUDED.revision,epoch=EXCLUDED.epoch,visible=EXCLUDED.visible,document_sha256=EXCLUDED.document_sha256,effects=fixture_outbox.projections.effects+1 WHERE fixture_outbox.projections.epoch<EXCLUDED.epoch`, id, current.Revision, epoch, public, digest.Hex(current.Document.JSON()))
	return err
}

func TestNativeOutboxCrashWorker(t *testing.T) {
	if os.Getenv("MAPS_OUTBOX_CHILD") != "owned-disposable" {
		t.Skip("owned worker subprocess only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	dsn := func(name string) string {
		b, err := os.ReadFile("/secrets/" + name + "_dsn")
		if err != nil {
			t.Fatal(err)
		}
		return strings.TrimSpace(string(b))
	}
	pool, err := pgxpool.New(ctx, dsn("spatial"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	target, err := pgx.Connect(ctx, dsn("operator"))
	if err != nil {
		t.Fatal(err)
	}
	defer target.Close(ctx)
	s := SpatialStore{Authority: access.Store{DB: pool}}
	id := os.Getenv("MAPS_OUTBOX_RESOURCE")
	_, err = s.Authority.Dispatch(ctx, retryNow, 1, func(c context.Context, _ pgx.Tx, event access.Receipt) error {
		if err := applyFixtureProjection(c, s, target, fixtureIdentity{"A", time.Now().Add(time.Hour)}, event, id); err != nil {
			return err
		}
		fmt.Println("OWNED_OUTBOX_EFFECT_COMMITTED")
		// Parent observes the independently committed effect, then kills this
		// process while the source acknowledgement transaction is still open.
		<-c.Done()
		return c.Err()
	})
	if err != nil {
		t.Fatal(err)
	}
}

func runOutboxCrash(t *testing.T, ctx context.Context, s SpatialStore, admin *pgx.Conn, a fixtureIdentity, free Document) {
	t.Helper()
	if _, err := s.Authority.Dispatch(ctx, retryNow, 100, func(context.Context, pgx.Tx, access.Receipt) error { return nil }); err != nil {
		t.Fatal(err)
	}
	if _, err := admin.Exec(ctx, `CREATE SCHEMA fixture_outbox; CREATE TABLE fixture_outbox.projections(resource_id uuid PRIMARY KEY,revision bigint NOT NULL,epoch bigint NOT NULL,visible boolean NOT NULL,document_sha256 text NOT NULL,effects int NOT NULL)`); err != nil {
		t.Fatal(err)
	}
	created, err := s.CreateAreaRecord(ctx, a, "outbox-crash-record-key", free)
	if err != nil {
		t.Fatal(err)
	}
	id := created.ResourceID
	issuer, _, _, _ := a.Authority()
	pub := fixtureIdentity{"publisher", a.expires}
	for _, resource := range []string{free.subject.ID, id} {
		permissions := []string{"read"}
		if resource == id {
			permissions = append(permissions, "publish")
		}
		if err := s.Authority.Grant(ctx, a, resource, 1, issuer, "publisher", permissions); err != nil {
			t.Fatal(err)
		}
	}
	updated, err := s.ReplaceAreaRecord(ctx, a, id, "outbox-crash-updated-key", 1, free, "Independent outbox update")
	if err != nil {
		t.Fatal(err)
	}
	published, err := s.Publish(ctx, pub, id, "outbox-crash-published-key", updated.Revision, "Independent publication")
	if err != nil {
		t.Fatal(err)
	}
	// Earlier subject-grant events are consumed before the deliberate crash so
	// the selected row is an actual event for this exact record.
	for {
		var next string
		if err := admin.QueryRow(ctx, `SELECT resource_id::text FROM spatial.mutation_outbox WHERE delivered_at IS NULL ORDER BY recorded_at,event_id LIMIT 1`).Scan(&next); err != nil {
			t.Fatal(err)
		}
		if next == id {
			break
		}
		if _, err := s.Authority.Dispatch(ctx, retryNow, 1, func(context.Context, pgx.Tx, access.Receipt) error { return nil }); err != nil {
			t.Fatal(err)
		}
	}
	self, err := os.Executable()
	if err != nil {
		t.Fatal(err)
	}
	child := exec.CommandContext(ctx, self, "-test.v", "-test.run", "^TestNativeOutboxCrashWorker$", "-test.timeout", "22s")
	child.Env = append(os.Environ(), "MAPS_OUTBOX_CHILD=owned-disposable", "MAPS_OUTBOX_RESOURCE="+id)
	stdout, err := child.StdoutPipe()
	if err != nil {
		t.Fatal(err)
	}
	if err = child.Start(); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = child.Process.Kill() })
	ready := make(chan bool, 1)
	go func() {
		scanner := bufio.NewScanner(stdout)
		for scanner.Scan() {
			if scanner.Text() == "OWNED_OUTBOX_EFFECT_COMMITTED" {
				ready <- true
				return
			}
		}
		ready <- false
	}()
	select {
	case ok := <-ready:
		if !ok {
			t.Fatal("worker did not commit effect")
		}
	case <-time.After(5 * time.Second):
		t.Fatal("worker effect barrier timeout")
	}
	if err = child.Process.Kill(); err != nil {
		t.Fatal(err)
	}
	if err = child.Wait(); err == nil {
		t.Fatal("worker did not crash")
	}
	var visible bool
	var effects int
	var revision int64
	if err = admin.QueryRow(ctx, `SELECT visible,effects,revision FROM fixture_outbox.projections WHERE resource_id=$1`, id).Scan(&visible, &effects, &revision); err != nil || !visible || effects != 1 || revision != published.Revision {
		t.Fatal("effect not durable before ack", err)
	}
	var pending int
	if err = admin.QueryRow(ctx, `SELECT count(*) FROM spatial.mutation_outbox WHERE resource_id=$1 AND delivered_at IS NULL`, id).Scan(&pending); err != nil || pending < 3 {
		t.Fatal("unacknowledged events lost", pending, err)
	}
	withdrawn, err := s.Withdraw(ctx, pub, id, "outbox-crash-withdraw-key", published.Revision, "Withdraw before old replay")
	if err != nil {
		t.Fatal(err)
	}
	userState := func() string {
		t.Helper()
		var value string
		if err := admin.QueryRow(ctx, `SELECT jsonb_build_array(
(SELECT jsonb_build_array(revision,epoch,visibility,publication) FROM spatial.resource_authorities WHERE id=$1),
(SELECT count(*) FROM spatial.metadata_record_revisions WHERE object_id=$1),
(SELECT count(*) FROM spatial.permission_events WHERE resource_id=$1),
(SELECT count(*) FROM spatial.mutation_receipts m JOIN spatial.permission_events e ON e.id=m.event_id WHERE e.resource_id=$1))::text`, id).Scan(&value); err != nil {
			t.Fatal(err)
		}
		return value
	}
	beforeReplay := userState()
	rows, err := admin.Query(ctx, `SELECT event_id::text,resource_id::text,revision,epoch FROM spatial.mutation_outbox WHERE resource_id=$1 ORDER BY recorded_at DESC,event_id DESC`, id)
	if err != nil {
		t.Fatal(err)
	}
	events := []access.Receipt{}
	for rows.Next() {
		var e access.Receipt
		if err = rows.Scan(&e.EventID, &e.ResourceID, &e.Revision, &e.Epoch); err != nil {
			t.Fatal(err)
		}
		events = append(events, e)
	}
	rows.Close()
	if rows.Err() != nil {
		t.Fatal(rows.Err())
	}
	for repeat := 0; repeat < 2; repeat++ {
		for _, event := range events {
			if err = applyFixtureProjection(ctx, s, admin, a, event, id); err != nil {
				t.Fatal(err)
			}
		}
	}
	if out, err := s.Authority.Dispatch(ctx, retryNow, 1, func(context.Context, pgx.Tx, access.Receipt) error { return access.ErrUnavailable }); err != nil || out != (access.Dispatched{Failed: 1}) {
		t.Fatal("failed delivery not retained", out, err)
	}
	var failedAttempts int
	if err = admin.QueryRow(ctx, `SELECT max(attempts) FROM spatial.mutation_outbox WHERE resource_id=$1 AND delivered_at IS NULL`, id).Scan(&failedAttempts); err != nil || failedAttempts != 1 {
		t.Fatal("retry state not visible", failedAttempts, err)
	}
	if _, err = s.Authority.Dispatch(ctx, retryNow, 100, func(c context.Context, _ pgx.Tx, event access.Receipt) error {
		return applyFixtureProjection(c, s, admin, a, event, id)
	}); err != nil {
		t.Fatal(err)
	}
	if err = admin.QueryRow(ctx, `SELECT visible,effects,revision FROM fixture_outbox.projections WHERE resource_id=$1`, id).Scan(&visible, &effects, &revision); err != nil || visible || effects != 2 || revision != withdrawn.Revision {
		t.Fatal("reordered delivery resurrected stale projection", visible, effects, revision, err)
	}
	if err = admin.QueryRow(ctx, `SELECT count(*) FROM spatial.mutation_outbox WHERE delivered_at IS NULL`).Scan(&pending); err != nil || pending != 0 {
		t.Fatal("backlog not drained", pending, err)
	}
	if out, err := s.Authority.Dispatch(ctx, retryNow, 100, func(context.Context, pgx.Tx, access.Receipt) error {
		t.Error("unexpected duplicate callback")
		return nil
	}); err != nil || out != (access.Dispatched{}) {
		t.Fatal("retry not inert", err)
	}
	for _, event := range events {
		if err = applyFixtureProjection(ctx, s, admin, a, event, id); err != nil {
			t.Fatal(err)
		}
	}
	if _, err = s.PublicRecord(ctx, id, time.Now()); !errors.Is(err, access.ErrNotFound) {
		t.Fatal("withdrawn source visible", err)
	}
	afterReplay := userState()
	if beforeReplay != afterReplay {
		t.Fatal("delivery duplicated domain revision, authority, audit or receipt")
	}
	payload, _ := json.Marshal(map[string]any{"worker_killed_after_effect_before_ack": true, "source_events": events, "user_state_before_replay": beforeReplay, "user_state_after_replay": afterReplay, "reverse_deliveries": len(events) * 3, "durable_effects": effects, "final_revision": revision, "expected_withdrawn_revision": withdrawn.Revision, "public_visible": visible, "backlog": pending, "failed_attempts_visible": failedAttempts, "dead_letter_policy": "No automatic dead letter or retry loop; failed rows remain durable pending work with attempts. Explicit bounded Dispatch retries are operator-controlled.", "scope": "Native metadata actual create/update/publish/withdraw, real Dispatch worker process, independently durable fixture subscriber; no Java or mounted private search claim."})
	t.Log("OUTBOX_CRASH_JSON=" + string(payload))
}
