//go:build integration

package savedroutes

import (
	"context"
	"errors"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
)

// Pause the second transaction before it starts. The snapshot read has already
// committed; revocation must win before the projection authority check.
type projectionBarrier struct {
	pool    *pgxpool.Pool
	calls   atomic.Int32
	paused  chan struct{}
	release chan struct{}
}

func (b *projectionBarrier) Begin(ctx context.Context) (pgx.Tx, error) {
	if b.calls.Add(1) == 2 {
		close(b.paused)
		select {
		case <-b.release:
		case <-ctx.Done():
			return nil, ctx.Err()
		}
	}
	return b.pool.Begin(ctx)
}
func runProjectionRevocation(t *testing.T, ctx context.Context, s Store, pool *pgxpool.Pool, a, b principal) {
	t.Run("EnrichmentRevocationBetweenSnapshotAndProjection", func(t *testing.T) {
		for _, projection := range []string{"notes", "roads", "changed-route"} {
			path := fixturePath(t, 0, 2)
			r, e := s.Create(ctx, a, "enrichment-barrier-route-"+projection, "Projection boundary", path)
			if e != nil {
				t.Fatal(e)
			}
			r, e = s.PutAnnotation(ctx, a, r.ResourceID, "", "enrichment-barrier-note-"+projection, r.Revision, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{"private":"boundary-note"}`))
			if e != nil {
				t.Fatal(e)
			}
			auth := access.NewRouting(pool)
			if e = auth.Grant(ctx, a, r.ResourceID, r.Revision, "urn:owned-saved-route", "B", []string{"read"}); e != nil {
				t.Fatal(e)
			}
			barrier := &projectionBarrier{pool: pool, paused: make(chan struct{}), release: make(chan struct{})}
			epoch := func() int64 {
				t.Helper()
				var value int64
				if err := auth.Apply(ctx, a, "read", r.ResourceID, 0, func(_ context.Context, _ pgx.Tx, resource access.Resource) error { value = resource.Epoch; return nil }); err != nil {
					t.Fatal(err)
				}
				return value
			}
			beforeEpoch := epoch()
			guarded := NewStore(barrier)
			done := make(chan error, 1)
			called := atomic.Bool{}
			go func() {
				var err error
				if projection == "notes" {
					_, err = guarded.Enrich(ctx, b, r.ResourceID, 1, time.Now(), "")
				} else {
					_, err = guarded.ProjectPath(ctx, b, r.ResourceID, 1, func(context.Context, Path) (metadata.Enrichment, error) {
						called.Store(true)
						return metadata.NewEnrichment(time.Now()), nil
					})
				}
				done <- err
			}()
			select {
			case <-barrier.paused:
			case <-ctx.Done():
				t.Fatal("projection barrier not reached")
			}
			expected := access.ErrNotFound
			if projection == "changed-route" {
				_, e = s.Rename(ctx, a, r.ResourceID, "projection-name-change-01", r.Revision, "Changed while loading")
				expected = access.ErrUnavailable
			} else {
				e = auth.Revoke(ctx, a, r.ResourceID, r.Revision, "urn:owned-saved-route", "B")
			}
			close(barrier.release)
			if e != nil {
				t.Fatal(e)
			}
			if e = <-done; !errors.Is(e, expected) {
				t.Fatal("snapshot grandfathered revoked/changed path", projection, e)
			}
			if called.Load() {
				t.Fatal("unauthorized/changed snapshot reached road projection")
			}
			afterEpoch := epoch()
			if afterEpoch <= beforeEpoch {
				t.Fatal("current authorization epoch did not advance")
			}
			owner, err := s.Read(ctx, a, r.ResourceID, 0)
			if err != nil || owner.Path.SHA256() != path.SHA256() {
				t.Fatal("revocation changed pinned graph/path", err)
			}
			t.Logf("projection=%s prior_epoch=%d current_epoch=%d denied_before_projection=true callback_called=false path_sha256=%s prior_delivered_bytes_not_retracted=true", projection, beforeEpoch, afterEpoch, path.SHA256())
			if pool.Stat().AcquiredConns() != 0 {
				t.Fatal("projection lease leak")
			}
		}
	})
}
