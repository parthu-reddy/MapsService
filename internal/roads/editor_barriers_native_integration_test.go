//go:build integration

package roads

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
)

// Only the native fixture pauses commits. The real transaction has already run
// authority, domain, event, outbox and receipt work, but none is visible yet.
type editorCommitBarrier struct {
	db      access.Beginner
	pid     chan uint32
	ready   chan struct{}
	release chan struct{}
}

type editorCommitTx struct {
	pgx.Tx
	barrier *editorCommitBarrier
}

func (b *editorCommitBarrier) Begin(ctx context.Context) (pgx.Tx, error) {
	tx, err := b.db.Begin(ctx)
	if err != nil {
		return nil, err
	}
	b.pid <- tx.Conn().PgConn().PID()
	return editorCommitTx{tx, b}, nil
}

func (b *editorCommitBarrier) backendPID(ctx context.Context) (uint32, error) {
	select {
	case pid := <-b.pid:
		return pid, nil
	case <-ctx.Done():
		return 0, ctx.Err()
	}
}

func (tx editorCommitTx) Commit(ctx context.Context) error {
	if tx.barrier.ready != nil {
		close(tx.barrier.ready)
		select {
		case <-tx.barrier.release:
		case <-ctx.Done():
			return ctx.Err()
		}
	}
	return tx.Tx.Commit(ctx)
}

// Observe the exact sessions, not a sleep or an unrelated lock waiter. The
// deadline is below the unchanged application lock_timeout of three seconds.
func editorWaitBlocked(ctx context.Context, admin *pgx.Conn, waiter, blocker uint32) error {
	deadline := time.NewTimer(2 * time.Second)
	defer deadline.Stop()
	tick := time.NewTicker(time.Millisecond)
	defer tick.Stop()
	for {
		var blocked bool
		if err := admin.QueryRow(ctx, `SELECT $1::int=ANY(pg_blocking_pids($2::int))`, blocker, waiter).Scan(&blocked); err != nil {
			return err
		}
		if blocked {
			return nil
		}
		select {
		case <-tick.C:
		case <-deadline.C:
			return errors.New("expected PostgreSQL blocker not observed")
		case <-ctx.Done():
			return ctx.Err()
		}
	}
}

type editorEffects [7]int

func editorEffectCounts(t *testing.T, ctx context.Context, admin *pgx.Conn) (v editorEffects) {
	t.Helper()
	if err := admin.QueryRow(ctx, `SELECT
	 (SELECT count(*) FROM routing.metadata_records),
	 (SELECT count(*) FROM routing.metadata_revisions),
	 (SELECT count(*) FROM routing.resource_authorities),
	 (SELECT count(*) FROM routing.permission_events),
	 (SELECT count(*) FROM routing.mutation_receipts),
	 (SELECT count(*) FROM routing.mutation_outbox),
	 (SELECT count(*) FROM routing.road_section_revisions)`).Scan(&v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6]); err != nil {
		t.Fatal(err)
	}
	return v
}

func runEditorMutationBarriers(t *testing.T, ctx context.Context, admin *pgx.Conn) {
	t.Helper()
	pool, err := pgxpool.New(ctx, fixtureDSN(t, "routing"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	owner := fixtureIdentity{"editor-barrier-owner", time.Now().Add(time.Hour)}
	writer := fixtureIdentity{"editor-barrier-writer", time.Now().Add(time.Hour)}
	issuer, subject, _, _ := writer.Authority()
	for _, p := range []fixtureIdentity{owner, writer} {
		if _, err := admin.Exec(ctx, `INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'publisher',true)`, issuer, p.subject); err != nil {
			t.Fatal(err)
		}
	}
	index := 0
	for _, action := range []string{"create", "replace", "publish", "withdraw"} {
		for _, target := range []string{"section_revision", "section_grant", "road_grant", "record_grant"} {
			if action == "create" && target == "record_grant" {
				continue // A new record's owner comes from the authenticated writer.
			}
			for _, first := range []string{"authority", "write"} {
				index++
				t.Run(action+"/"+target+"/"+first+"_first", func(t *testing.T) {
					bounded, cancel := context.WithTimeout(ctx, 8*time.Second)
					defer cancel()
					var workers sync.WaitGroup
					defer func() { cancel(); workers.Wait() }()
					prefix := fmt.Sprintf("editor-barrier-%02d", index)
					s := NewStore(pool, nil)
					road, err := s.CreateRoad(bounded, owner, prefix+"-road", "Owned barrier road")
					if err != nil {
						t.Fatal(err)
					}
					other, err := s.CreateRoad(bounded, owner, prefix+"-other", "Other owned road")
					if err != nil {
						t.Fatal(err)
					}
					doc := catalogFixture(road.ResourceID, other.ResourceID)
					doc.Graph = prefix
					catalog := mustCatalog(t, doc)
					if _, err = admin.Exec(bounded, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, doc.Graph, doc.Profile, catalog.hash, catalog.raw); err != nil {
						t.Fatal(err)
					}
					s = NewStore(pool, catalog)
					selection := resolve(t, catalog, request(catalog, Span{bigEdge, 250000, 750000}))
					section, err := s.CreateSection(bounded, owner, prefix+"-section", selection)
					if err != nil {
						t.Fatal(err)
					}
					data, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"exact":0.123456789012345678901,"original":true}}`, section.ResourceID)))
					if err != nil {
						t.Fatal(err)
					}
					id, expected := "", int64(1)
					if action != "create" {
						r, err := (roadEditor{s}).CreateRecord(bounded, owner, prefix+"-seed", data)
						if err != nil {
							t.Fatal(err)
						}
						id = r.ResourceID
						if action == "withdraw" {
							if _, err = (roadEditor{s}).Publish(bounded, owner, id, prefix+"-seed-pub", 1, "Seed approval"); err != nil {
								t.Fatal(err)
							}
							expected = 2
						}
					}
					for _, resource := range []string{road.ResourceID, section.ResourceID, id} {
						if resource != "" {
							revision := int64(1)
							if resource == id {
								revision = expected
							}
							if err = s.authority.Grant(bounded, owner, resource, revision, issuer, subject, []string{"read", "edit", "publish"}); err != nil {
								t.Fatal(err)
							}
						}
					}
					mutation := func(db access.Beginner, key string) (access.Receipt, error) {
						editor := roadEditor{NewStore(db, catalog)}
						switch action {
						case "create":
							return editor.CreateRecord(bounded, writer, key, data)
						case "replace":
							return editor.ReplaceRecord(bounded, writer, id, key, expected, data, "Exact replacement")
						case "publish":
							return editor.Publish(bounded, writer, id, key, expected, "Reviewed approval")
						default:
							return editor.Withdraw(bounded, writer, id, key, expected, "Reviewed withdrawal")
						}
					}
					resource, revision := section.ResourceID, int64(1)
					if target == "road_grant" {
						resource = road.ResourceID
					} else if target == "record_grant" {
						resource, revision = id, expected
					}
					change := func(db access.Beginner) error {
						if target == "section_revision" {
							_, err := NewStore(db, catalog).ReviseSection(bounded, owner, resource, prefix+"-revise", 1, selection)
							return err
						}
						// The completed metadata write advances only its own record.
						if first == "write" && target == "record_grant" {
							revision++
						}
						return access.NewRouting(db).Revoke(bounded, owner, resource, revision, issuer, subject)
					}
					wantError := access.ErrNotFound
					if target == "section_revision" {
						wantError = access.ErrStale
					}
					type result struct {
						receipt access.Receipt
						err     error
					}
					done := make(chan result, 1)
					barrier := &editorCommitBarrier{db: pool, pid: make(chan uint32, 1)}
					key := prefix + "-mutation"
					if first == "authority" {
						tx, err := admin.Begin(bounded)
						if err != nil {
							t.Fatal(err)
						}
						defer tx.Rollback(context.Background())
						if _, err = tx.Exec(bounded, `SELECT FROM routing.resource_authorities WHERE id=$1 FOR UPDATE`, resource); err != nil {
							t.Fatal(err)
						}
						workers.Add(1)
						go func() { defer workers.Done(); r, err := mutation(barrier, key); done <- result{r, err} }()
						writerPID, err := barrier.backendPID(bounded)
						if err != nil {
							t.Fatal(err)
						}
						if err = editorWaitBlocked(bounded, admin, writerPID, admin.PgConn().PID()); err != nil {
							t.Fatal(err)
						}
						if err = change(tx); err != nil {
							t.Fatal(err)
						}
						before := editorEffectCounts(t, bounded, admin)
						if err = tx.Commit(bounded); err != nil {
							t.Fatal(err)
						}
						got := <-done
						if !errors.Is(got.err, wantError) || got.receipt != (access.Receipt{}) || editorEffectCounts(t, bounded, admin) != before {
							t.Fatal("authority-first mutation escaped or had partial effects", got.err)
						}
					} else {
						barrier.ready, barrier.release = make(chan struct{}), make(chan struct{})
						defer func() {
							select {
							case <-barrier.release:
							default:
								close(barrier.release)
							}
						}()
						before := editorEffectCounts(t, bounded, admin)
						workers.Add(1)
						go func() { defer workers.Done(); r, err := mutation(barrier, key); done <- result{r, err} }()
						writerPID, err := barrier.backendPID(bounded)
						if err != nil {
							t.Fatal(err)
						}
						select {
						case <-barrier.ready:
						case got := <-done:
							t.Fatal("write did not reach commit barrier", got.err)
						case <-bounded.Done():
							t.Fatal("commit barrier deadline")
						}
						changer := &editorCommitBarrier{db: pool, pid: make(chan uint32, 1)}
						changed := make(chan error, 1)
						workers.Add(1)
						go func() { defer workers.Done(); changed <- change(changer) }()
						changerPID, err := changer.backendPID(bounded)
						if err != nil {
							t.Fatal(err)
						}
						if err = editorWaitBlocked(bounded, admin, changerPID, writerPID); err != nil {
							t.Fatal(err)
						}
						close(barrier.release)
						got := <-done
						if got.err != nil {
							t.Fatal("first write", got.err)
						}
						if err = <-changed; err != nil {
							t.Fatal("serialized authority change", err)
						}
						want := before
						want[1]++
						want[3] += 2
						want[4]++
						want[5] += 2
						if action == "create" {
							want[0]++
							want[2]++
						}
						if target == "section_revision" {
							want[4]++
							want[6]++
						}
						if editorEffectCounts(t, bounded, admin) != want {
							t.Fatal("write-first effect counts differ")
						}
						var raw []byte
						var head int64
						var lifecycle string
						if err = admin.QueryRow(bounded, `SELECT v.canonical_document,v.revision,v.lifecycle FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, got.receipt.ResourceID).Scan(&raw, &head, &lifecycle); err != nil {
							t.Fatal(err)
						}
						wantRevision, wantLifecycle := expected+1, "draft"
						if action == "create" {
							wantRevision = 1
						}
						if action == "publish" {
							wantLifecycle = "published"
						}
						if action == "withdraw" {
							wantLifecycle = "withdrawn"
						}
						if string(raw) != string(data.JSON()) || head != wantRevision || got.receipt.Revision != wantRevision || lifecycle != wantLifecycle {
							t.Fatal("write-first snapshot differs")
						}
						var events int
						if err = admin.QueryRow(bounded, `SELECT count(*) FROM routing.permission_events e JOIN routing.mutation_receipts r ON r.event_id=e.id JOIN routing.mutation_outbox o ON o.event_id=e.id WHERE e.id=$1 AND e.resource_id=$2 AND e.revision=$3`, got.receipt.EventID, got.receipt.ResourceID, wantRevision).Scan(&events); err != nil || events != 1 {
							t.Fatal("missing atomic receipt/event/outbox", err)
						}
					}
					before := editorEffectCounts(t, bounded, admin)
					for _, deniedKey := range []string{key, prefix + "-fresh-key"} {
						r, err := mutation(pool, deniedKey)
						if !errors.Is(err, wantError) || r != (access.Receipt{}) || editorEffectCounts(t, bounded, admin) != before {
							t.Fatal("changed authority allowed retry/fresh command", err)
						}
					}
				})
			}
		}
	}
	if pool.Stat().AcquiredConns() != 0 {
		t.Fatal("barrier fixture leaked connection")
	}
}
