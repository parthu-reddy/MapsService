//go:build integration

package savedroutes

import (
	"bytes"
	"context"
	"errors"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
)

func runTransfers(t *testing.T, ctx context.Context, s Store, pool *pgxpool.Pool, a, b principal) {
	t.Run("SavedAnnotationTransferScopePathRevocationAndIdempotency", func(t *testing.T) {
		r, e := s.Create(ctx, a, "saved-transfer-route-01", "Transfer path", fixturePath(t, 0, 2))
		if e != nil {
			t.Fatal(e)
		}
		r, e = s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-transfer-note-01", 1, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{"exact":0.123456789012345678901,"null":null,"note":"ಕನ್ನಡ","url":"http://127.0.0.1/no-fetch"}`))
		if e != nil {
			t.Fatal(e)
		}
		read, e := s.Read(ctx, a, r.ResourceID, 0)
		if e != nil {
			t.Fatal(e)
		}
		x, e := s.ExportAnnotation(ctx, a, r.ResourceID, read.Annotations[0].ID, "saved-transfer-source")
		if e != nil {
			t.Fatal(e)
		}
		imp, e := s.ImportAnnotation(ctx, a, bytes.NewReader(x.JSON()), r.Revision)
		if e != nil {
			t.Fatal(e)
		}
		again, e := s.ImportAnnotation(ctx, a, bytes.NewReader(x.JSON()), r.Revision)
		if e != nil || again != imp {
			t.Fatal("duplicate", e)
		}
		read, e = s.Read(ctx, a, r.ResourceID, 0)
		if e != nil || len(read.Annotations) != 2 {
			t.Fatal("transfer count", e)
		}
		for _, note := range read.Annotations {
			y, e := s.ExportAnnotation(ctx, a, r.ResourceID, note.ID, "saved-transfer-source")
			if e != nil || !bytes.Equal(x.JSON(), y.JSON()) {
				t.Fatal("scope/context/content drift", e)
			}
		}
		changed := bytes.Replace(x.JSON(), []byte(`"null":null`), []byte(`"null":false`), 1)
		if _, e = s.ImportAnnotation(ctx, a, bytes.NewReader(changed), r.Revision); !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal(e)
		}
		auth := access.NewRouting(pool)
		if e = auth.Grant(ctx, a, r.ResourceID, imp.Revision, "urn:owned-saved-route", "B", []string{"read", "export"}); e != nil {
			t.Fatal(e)
		}
		if _, e = s.ExportAnnotation(ctx, b, r.ResourceID, read.Annotations[0].ID, "allowed-saved-export"); e != nil {
			t.Fatal(e)
		}
		if e = auth.Revoke(ctx, a, r.ResourceID, imp.Revision, "urn:owned-saved-route", "B"); e != nil {
			t.Fatal(e)
		}
		if _, e = s.ExportAnnotation(ctx, b, r.ResourceID, read.Annotations[0].ID, "allowed-saved-export"); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("revoked export", e)
		}
		bad := bytes.Replace(x.JSON(), []byte(`"saved-transfer-source"`), []byte(`"saved-transfer-bad-path"`), 1)
		var hash string
		if e = pool.QueryRow(ctx, `SELECT document_sha256 FROM routing.path_revisions WHERE route_id=$1 AND revision=1`, r.ResourceID).Scan(&hash); e != nil {
			t.Fatal(e)
		}
		bad = bytes.Replace(bad, []byte(hash), []byte(strings.Repeat("0", 64)), 1)
		if _, e = s.ImportAnnotation(ctx, a, bytes.NewReader(bad), imp.Revision); !errors.Is(e, ErrPath) {
			t.Fatal("wrong path hash", e)
		}
		r, e = s.ReplacePath(ctx, a, r.ResourceID, "saved-transfer-recalculate", imp.Revision, fixturePath(t, 1, 2))
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.ExportAnnotation(ctx, a, r.ResourceID, read.Annotations[0].ID, "old-path-export"); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("old note exported as current", e)
		}
		fresh := bytes.Replace(x.JSON(), []byte(`"saved-transfer-source"`), []byte(`"saved-transfer-new-path"`), 1)
		if _, e = s.ImportAnnotation(ctx, a, bytes.NewReader(fresh), r.Revision); !errors.Is(e, ErrPath) {
			t.Fatal("note followed new path", e)
		}
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("leaked leases")
		}
	})
}
