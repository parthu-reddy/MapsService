//go:build integration

package metadata

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
)

func runLifecycle(t *testing.T, ctx context.Context, s SpatialStore, admin *pgx.Conn, pool *pgxpool.Pool, a, b fixtureIdentity, free Document) {
	t.Helper()
	pub := fixtureIdentity{"publisher", a.expires}
	issuer, _, _, _ := a.Authority()
	if _, e := admin.Exec(ctx, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,'publisher','publisher',true)`, issuer); e != nil {
		t.Fatal(e)
	}
	record, e := s.CreateAreaRecord(ctx, a, "lifecycle-record-create-01", free)
	if e != nil {
		t.Fatal(e)
	}
	id := record.ResourceID
	count := func() string {
		var n string
		if e := admin.QueryRow(ctx, `SELECT count(*)::text FROM spatial.permission_events WHERE resource_id=$1`, id).Scan(&n); e != nil {
			t.Fatal(e)
		}
		return n
	}
	grant := func(resource, subject string, perms []string) {
		t.Helper()
		if e := s.Authority.Grant(ctx, a, resource, 1, issuer, subject, perms); e != nil {
			t.Fatal(e)
		}
	}
	grant(free.subject.ID, "publisher", []string{"read"})
	grant(id, "publisher", []string{"read", "publish"})
	t.Run("LifecyclePublicationPrivateProjectionAndEffectiveBoundaries", func(t *testing.T) {
		before := count()
		if _, e = s.Publish(ctx, a, id, "lifecycle-editor-publish-1", 1, "forged publisher"); e == nil {
			t.Fatal("editor published")
		}
		if count() != before {
			t.Fatal("denial committed")
		}
		body := strings.TrimSuffix(string(free.JSON()), "}") + `,"valid_from":"2026-10-21T00:00:00Z","valid_to":"2026-10-22T00:00:00Z"}`
		d := mustRecord(t, body)
		record, e = s.ReplaceAreaRecord(ctx, a, id, "lifecycle-edited-record-1", 1, d, "Set observed effective interval")
		if e != nil {
			t.Fatal(e)
		}
		record, e = s.Publish(ctx, pub, id, "lifecycle-publisher-key-1", 2, "Reviewed this complete record")
		if e != nil || record.Revision != 3 {
			t.Fatal(e, record)
		}
		for _, c := range []struct {
			at string
			ok bool
		}{{"2026-10-20T23:59:59.999999999Z", false}, {"2026-10-21T00:00:00Z", true}, {"2026-10-21T23:59:59.999999999Z", true}, {"2026-10-22T00:00:00Z", false}} {
			at, _ := time.Parse(time.RFC3339Nano, c.at)
			v, e := s.PublicRecord(ctx, id, at)
			if (e == nil) != c.ok {
				t.Fatal(c, e)
			}
			if c.ok && (v.AuthorSubject != "" || v.Reason != "" || v.RecordedAt != "" || !bytes.Equal(v.Document.JSON(), d.JSON())) {
				t.Fatal("public projection leaked")
			}
		}
		if _, e = s.GetRevision(ctx, nil, id, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("public history", e)
		}
		old, e := s.GetRevision(ctx, a, id, 1)
		if e != nil || !bytes.Equal(old.Document.JSON(), free.JSON()) || old.Lifecycle != "draft" {
			t.Fatal("history changed", e)
		}
		edited := mustRecord(t, strings.Replace(string(d.JSON()), `"zero":0`, `"zero":1`, 1))
		record, e = s.ReplaceAreaRecord(ctx, a, id, "lifecycle-private-edit-01", 3, edited, "Late correction, no implicit approval")
		if e != nil {
			t.Fatal(e)
		}
		at, _ := time.Parse(time.RFC3339Nano, "2026-10-21T12:00:00Z")
		if _, e = s.PublicRecord(ctx, id, at); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("unapproved edit visible", e)
		}
		v, e := s.GetRevision(ctx, a, id, 3)
		if e != nil || v.Lifecycle != "published" || !bytes.Equal(v.Document.JSON(), d.JSON()) {
			t.Fatal("published history rewritten", e)
		}
		record, e = s.Publish(ctx, pub, id, "lifecycle-republish-key-1", 4, "Review correction")
		if e != nil {
			t.Fatal(e)
		}
		record, e = s.Withdraw(ctx, pub, id, "lifecycle-withdraw-key-1", 5, "Source correction needed")
		if e != nil || record.Revision != 6 {
			t.Fatal(e)
		}
		if _, e = s.PublicRecord(ctx, id, at); e == nil {
			t.Fatal("withdrawn projection")
		}
		page, e := s.History(ctx, a, id, 0, 2)
		if e != nil || len(page.Items) != 2 || page.Items[0].Lifecycle != "withdrawn" || page.NextBefore != 5 {
			t.Fatal(page, e)
		}
		next, e := s.History(ctx, a, id, page.NextBefore, 2)
		if e != nil || next.Items[0].Revision != 4 {
			t.Fatal(next, e)
		}
	})
	t.Run("LifecycleConcurrentEditsRetriesAndPreconditions", func(t *testing.T) {
		if t.Failed() {
			return
		}
		before := count()
		if _, e = s.ReplaceAreaRecord(ctx, a, id, "lifecycle-missing-tag-01", 0, free, "missing precondition"); !errors.Is(e, access.ErrPreconditionRequired) {
			t.Fatal(e)
		}
		var wg sync.WaitGroup
		start := make(chan struct{})
		errs := make(chan error, 2)
		for i := 0; i < 2; i++ {
			wg.Add(1)
			go func(n int) {
				defer wg.Done()
				<-start
				_, e := s.ReplaceAreaRecord(ctx, a, id, fmt.Sprintf("lifecycle-race-key-%02d", n), 6, free, "Concurrent correction")
				errs <- e
			}(i)
		}
		close(start)
		wg.Wait()
		close(errs)
		success, stale := 0, 0
		for e := range errs {
			if e == nil {
				success++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		if success != 1 || stale != 1 {
			t.Fatal(success, stale)
		}
		var winning int
		for i := 0; i < 2; i++ {
			r, e := s.ReplaceAreaRecord(ctx, a, id, fmt.Sprintf("lifecycle-race-key-%02d", i), 6, free, "Concurrent correction")
			if e == nil {
				winning++
				if r.Revision != 7 {
					t.Fatal(r)
				}
			}
		}
		if winning != 1 {
			t.Fatal(winning)
		}
		if count() == before {
			t.Fatal("no event")
		}
		head, e := s.ReadRecord(ctx, a, id)
		if e != nil || head.Revision != 7 {
			t.Fatal(e)
		}
		if _, e = s.ReplaceAreaRecord(ctx, a, id, "lifecycle-race-key-00", 6, free, "changed payload"); e == nil {
			t.Fatal("body conflict or stale bypass")
		}
	})
	t.Run("LifecycleCurrentGrantDenialsAndAtomicRollback", func(t *testing.T) {
		before := count()
		for _, p := range []access.Identity{nil, b, fixtureIdentity{"A", time.Now().Add(-time.Second)}} {
			if _, e = s.ReplaceAreaRecord(ctx, p, id, "lifecycle-denied-key-01", 7, free, "denied"); e == nil {
				t.Fatal("unauthorized edit")
			}
		}
		bad := mustRecord(t, strings.Replace(string(free.JSON()), `"subject_revision":"1"`, `"subject_revision":"2"`, 1))
		if _, e = s.ReplaceAreaRecord(ctx, a, id, "lifecycle-retarget-key-1", 7, bad, "retarget"); e == nil {
			t.Fatal("retargeted")
		}
		block, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = block.Exec(ctx, `SELECT id FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, free.subject.ID); e != nil {
			t.Fatal(e)
		}
		short, stop := context.WithTimeout(ctx, 100*time.Millisecond)
		_, e = s.ReplaceAreaRecord(short, a, id, "lifecycle-cancelled-key-1", 7, free, "cancelled")
		stop()
		_ = block.Rollback(ctx)
		if e == nil {
			t.Fatal("cancelled commit")
		}
		if count() != before {
			t.Fatal("rejected effect committed")
		}
		if e = s.Authority.Revoke(ctx, a, id, 7, issuer, "publisher"); e != nil {
			t.Fatal(e)
		}
		if _, e = s.Publish(ctx, pub, id, "lifecycle-publisher-key-1", 2, "Reviewed this complete record"); e == nil {
			t.Fatal("revoked replay")
		}
		deadline := time.Now().Add(time.Second)
		for pool.Stat().AcquiredConns() != 0 && time.Now().Before(deadline) {
			time.Sleep(10 * time.Millisecond)
		}
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("leaked SQL connection")
		}
	})
	t.Run("MetadataHTTPBoundariesForgeryAndExactRoundTrip", func(t *testing.T) {
		h := Handler(s, func(r *http.Request) access.Identity { return a })
		send := func(method, path string, raw []byte, compressed bool, tag, key string) (int, string) {
			t.Helper()
			var body bytes.Buffer
			if compressed {
				gz := gzip.NewWriter(&body)
				_, _ = gz.Write(raw)
				_ = gz.Close()
			} else {
				_, _ = body.Write(raw)
			}
			r := httptest.NewRequest(method, "/api/v1/metadata/"+path, &body)
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("Idempotency-Key", key)
			r.Header.Set("X-Change-Reason", "Wire correction")
			if tag != "" {
				r.Header.Set("If-Match", tag)
			}
			if compressed {
				r.Header.Set("Content-Encoding", "gzip")
			}
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if !strings.Contains(w.Header().Get("Cache-Control"), "no-store") {
				t.Fatal("cache policy")
			}
			return w.Code, w.Body.String()
		}
		for n, want := range map[int]int{65535: 200, 65536: 200, 65537: 413} {
			raw := append(free.JSON(), bytes.Repeat([]byte(" "), n-len(free.JSON()))...)
			for _, gzip := range []bool{false, true} {
				code, body := send("POST", "records", raw, gzip, "", fmt.Sprintf("metadata-wire-bound-%d-%t", n, gzip))
				if code != want {
					t.Fatal(n, gzip, code, body)
				}
			}
		}
		for i, raw := range []string{`{"attributes":{},"role":"publisher"}`, strings.TrimSuffix(string(free.JSON()), "}") + `,"owner":"forged"}`, strings.Replace(string(free.JSON()), `"zero":0`, `"zero":9007199254740993`, 1)} {
			code, _ := send("POST", "records", []byte(raw), false, "", fmt.Sprintf("metadata-wire-bad-key-%02d", i))
			if code < 400 {
				t.Fatal("forgery or unsafe accepted")
			}
		}
		code, body := send("PUT", "records/"+id, free.JSON(), false, "", "metadata-wire-no-tag-01")
		if code != 428 {
			t.Fatal(code, body)
		}
		code, body = send("PUT", "records/"+id, free.JSON(), false, ETag(id, 1), "metadata-wire-stale-01")
		if code != 412 {
			t.Fatal(code, body)
		}
		code, body = send("POST", "records/"+id+"/publish", []byte("{}"), false, ETag(id, 7), "metadata-wire-forge-01")
		if code != 404 {
			t.Fatal("editor publication", code, body)
		}
		code, body = send("GET", "records/"+id+"/1", nil, false, "", "")
		if code != 200 || !strings.Contains(body, "0.123456789012345678901") {
			t.Fatal("raw number lost", code, body)
		}
		var wire map[string]any
		if json.Unmarshal([]byte(body), &wire) != nil || wire["lifecycle"] != "draft" {
			t.Fatal(body)
		}
	})
	t.Run("MetadataPrivatePagesAndTemplateVisibility", func(t *testing.T) {
		for i := 0; i < 21; i++ {
			if _, e = s.CreateAreaRecord(ctx, a, fmt.Sprintf("metadata-page-record-%03d", i), free); e != nil {
				t.Fatal(e)
			}
		}
		seen := map[string]bool{}
		after := ""
		for n := 0; n < 5; n++ {
			v, e := s.ListArea(ctx, a, free.subject.ID, after)
			if e != nil || len(v.Items) > 20 {
				t.Fatal(e)
			}
			for _, x := range v.Items {
				if seen[x.ID] {
					t.Fatal("duplicate page")
				}
				seen[x.ID] = true
			}
			if v.NextAfter == "" {
				break
			}
			after = v.NextAfter
		}
		if len(seen) < 22 {
			t.Fatal("truncated page", len(seen))
		}
		if e = s.Authority.Grant(ctx, a, free.subject.ID, 1, issuer, "B", []string{"read"}); e != nil {
			t.Fatal(e)
		}
		hidden, e := s.ListArea(ctx, b, free.subject.ID, "")
		if e != nil {
			t.Fatal(e)
		}
		for _, x := range hidden.Items {
			if x.ID == id {
				t.Fatal("hidden record leaked")
			}
		}
		if e = s.Authority.Grant(ctx, a, id, 7, issuer, "B", []string{"read"}); e != nil {
			t.Fatal(e)
		}
		visible, e := s.ListArea(ctx, b, free.subject.ID, "")
		if e != nil {
			t.Fatal(e)
		}
		found := false
		for _, x := range visible.Items {
			found = found || x.ID == id
		}
		if !found {
			t.Fatal("permitted record missing")
		}
		if _, e = s.ListArea(ctx, nil, free.subject.ID, ""); e == nil {
			t.Fatal("anonymous private list")
		}
		templates, e := s.ListTemplates(ctx, a, "")
		if e != nil || len(templates.Items) == 0 {
			t.Fatal("templates unavailable", e)
		}
		if _, e = s.ListTemplates(ctx, nil, ""); e == nil {
			t.Fatal("anonymous private templates")
		}
		for _, x := range templates.Items {
			if x.ID == id {
				t.Fatal("record in templates")
			}
		}
	})

	t.Run("AreaTransferExactRoundTripCurrentAuthorityAndSubjectContext", func(t *testing.T) {
		x, e := s.ExportAreaRecord(ctx, a, id, "area-transfer-fixture")
		if e != nil {
			t.Fatal(e)
		}
		imported, e := s.ImportAreaRecord(ctx, a, bytes.NewReader(x.JSON()))
		if e != nil {
			t.Fatal(e)
		}
		y, e := s.ExportAreaRecord(ctx, a, imported.ResourceID, "area-transfer-fixture")
		if e != nil || !bytes.Equal(x.JSON(), y.JSON()) {
			t.Fatal("lossy transfer", e)
		}
		again, e := s.ImportAreaRecord(ctx, a, bytes.NewReader(x.JSON()))
		if e != nil || again != imported {
			t.Fatal("duplicate", e)
		}
		v, e := s.ReadRecord(ctx, a, imported.ResourceID)
		if e != nil || v.Lifecycle != "draft" {
			t.Fatal("imported approval", e)
		}
		if _, e = s.ExportAreaRecord(ctx, b, id, "denied-area-export"); e == nil {
			t.Fatal("read grant became export")
		}
		if e = s.Authority.Grant(ctx, a, free.subject.ID, 1, issuer, "B", []string{"read", "export"}); e != nil {
			t.Fatal(e)
		}
		if e = s.Authority.Grant(ctx, a, id, 7, issuer, "B", []string{"read", "export"}); e != nil {
			t.Fatal(e)
		}
		if _, e = s.ExportAreaRecord(ctx, b, id, "allowed-area-export"); e != nil {
			t.Fatal(e)
		}
		if e = s.Authority.Revoke(ctx, a, id, 7, issuer, "B"); e != nil {
			t.Fatal(e)
		}
		if _, e = s.ExportAreaRecord(ctx, b, id, "allowed-area-export"); e == nil {
			t.Fatal("revoked export")
		}
		if _, e = s.ImportAreaRecord(ctx, b, bytes.NewReader(x.JSON())); e == nil {
			t.Fatal("subject read became edit")
		}
		bad := bytes.Replace(x.JSON(), []byte(`"coverage_release":`), []byte(`"forged":true,"coverage_release":`), 1)
		bad = bytes.Replace(bad, []byte(`"area-transfer-fixture"`), []byte(`"forged-context-source"`), 1)
		if bytes.Equal(bad, x.JSON()) {
			t.Fatal("bad fixture")
		}
		if _, e = s.ImportAreaRecord(ctx, a, bytes.NewReader(bad)); e == nil {
			t.Fatal("forged area context")
		}
	})
	if _, e = admin.Exec(ctx, `UPDATE spatial.engineering_fixtures SET private_value=private_value || jsonb_build_object('lifecycle_record',$1::text) WHERE id='00000000-0000-4000-8000-000000000101'`, id); e != nil {
		t.Fatal(e)
	}
}
