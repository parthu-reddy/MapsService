//go:build integration

package areas

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/recoveryfence"
)

// This is a deliberately bounded stale-grant restoration simulation on actual
// domain tables, not a physical PITR or Java credential-invalidation claim.
// Physical backup/WAL restore retains its separate owning recovery runner.
func runRecoveryFenceNative(t *testing.T, ctx context.Context, repo Repository, owner, reader fixtureIdentity, id string) {
	t.Helper()
	gate, err := recoveryfence.New([]recoveryfence.Scope{recoveryfence.Areas, recoveryfence.Roads}, RequestBytes+256, 1, nil)
	if err != nil {
		t.Fatal(err)
	}
	defer gate.Close()
	raw := ReadHandler(repo, func(*http.Request) access.Identity { return reader })
	guarded := gate.Handler(recoveryfence.Areas, raw)
	probe := func(handler http.Handler, status int) {
		t.Helper()
		out := httptest.NewRecorder()
		handler.ServeHTTP(out, httptest.NewRequest("GET", "/api/v1/areas/"+id+"/export", nil))
		if out.Code != status || out.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatal("native recovery fence status", out.Code, status)
		}
		if status != 200 && (strings.Contains(out.Body.String(), "Wire oracle") || out.Header().Get("ETag") != "" || out.Header().Get("Content-Disposition") != "") {
			t.Fatal("native recovery fence leaked restored content")
		}
	}
	// The acknowledged revoke is an independently retained fixture fact. The
	// next Grant explicitly recreates an older stale state to exercise the gate.
	if err := repo.Authority.Grant(ctx, owner, id, 1, "urn:owned-area-fixture", reader.subject, []string{"read", "export"}); err != nil {
		t.Fatal(err)
	}
	probe(raw, 200)
	if err := repo.Authority.Revoke(ctx, owner, id, 1, "urn:owned-area-fixture", reader.subject); err != nil {
		t.Fatal(err)
	}
	probe(raw, 404)
	if err := repo.Authority.Grant(ctx, owner, id, 1, "urn:owned-area-fixture", reader.subject, []string{"read", "export"}); err != nil {
		t.Fatal(err)
	}
	probe(raw, 200) // independently establishes the stale grant's actual effect
	probe(guarded, 503)
	ticket := gate.Ticket()
	var reconciled, invalidated, verified int
	review := recoveryfence.Review{
		ReconcileHistory: func(context.Context) error {
			reconciled++
			return repo.Authority.Revoke(ctx, owner, id, 1, "urn:owned-area-fixture", reader.subject)
		},
		Invalidate: func(context.Context) error { invalidated++; return nil }, // fixture-only epoch; actual Java invalidation remains pending
		VerifyCurrent: func(context.Context) error {
			verified++
			if _, err := repo.Export(ctx, reader, id); !errors.Is(err, access.ErrNotFound) {
				return access.ErrUnavailable
			}
			if _, err := repo.Get(ctx, owner, id); err != nil {
				return err
			}
			return nil
		},
	}
	if err := gate.Reconcile(ctx, ticket, recoveryfence.Areas, review); err != nil {
		t.Fatal(err)
	}
	probe(guarded, 404)
	if gate.Ready(recoveryfence.Roads) {
		t.Fatal("area proof released road scope")
	}
	if err := gate.Reconcile(ctx, ticket, recoveryfence.Areas, review); err != nil || reconciled != 1 || invalidated != 1 || verified != 1 {
		t.Fatal("reconciliation duplicated effects")
	}
	// Unknown history cannot use successful current login/data reads to reopen.
	gate.Close()
	if err := repo.Authority.Grant(ctx, owner, id, 1, "urn:owned-area-fixture", reader.subject, []string{"read", "export"}); err != nil {
		t.Fatal(err)
	}
	review.ReconcileHistory = func(context.Context) error { return errors.New("history unavailable") }
	if err := gate.Reconcile(ctx, gate.Ticket(), recoveryfence.Areas, review); !errors.Is(err, recoveryfence.ErrFenced) {
		t.Fatal("unknown history auto-released")
	}
	probe(guarded, 503)
	// Explicit fixture administrator decision reapproves this exact current
	// resource scope. This is setup of a trusted callback, not a human rehearsal.
	approve := func(context.Context) error {
		return repo.Authority.Revoke(ctx, owner, id, 1, "urn:owned-area-fixture", reader.subject)
	}
	if err := gate.Reapprove(ctx, gate.Ticket(), recoveryfence.Areas, approve, review.Invalidate, review.VerifyCurrent); err != nil {
		t.Fatal(err)
	}
	probe(guarded, 404)
}
