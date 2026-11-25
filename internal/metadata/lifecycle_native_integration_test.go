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
		body := strings.TrimSuffix(string(free.JSON()), "}") + `,"sources":["self-authored-lifecycle-fixture"],"valid_from":"2026-10-21T00:00:00Z","valid_to":"2026-10-22T00:00:00Z"}`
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
		}{{"2026-10-20T23:59:59.999999999Z", false}, {"2026-10-21T00:00:00Z", true}, {"2026-10-21T00:00:00.000000001Z", true}, {"2026-10-21T23:59:59.999999999Z", true}, {"2026-10-22T00:00:00Z", false}, {"2026-10-22T00:00:00.000000001Z", false}} {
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
		// Source-effective dates are historical; the actual recorded audit time
		// remains independently later and is not overwritten by a correction.
		recorded, timeErr := time.Parse(time.RFC3339Nano, v.RecordedAt)
		effective, _ := time.Parse(time.RFC3339Nano, "2026-10-22T00:00:00Z")
		if timeErr != nil || !recorded.After(effective) || v.AuthorSubject != "publisher" || v.Reason != "Reviewed this complete record" {
			t.Fatal("recorded/effective audit conflated", v.RecordedAt)
		}
		if prior, err := s.GetRevision(ctx, a, id, 1); err != nil || prior.RecordedAt != old.RecordedAt || prior.AuthorSubject != old.AuthorSubject || !bytes.Equal(prior.Document.JSON(), old.Document.JSON()) {
			t.Fatal("immutable prior audit changed", err)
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
			// Compressed request bodies are unsupported and refused 415 at every size.
			for _, gzip := range []bool{false, true} {
				expect := want
				if gzip {
					expect = 415
				}
				code, body := send("POST", "records", raw, gzip, "", fmt.Sprintf("metadata-wire-bound-%d-%t", n, gzip))
				if code != expect || gzip && !strings.Contains(body, "UNSUPPORTED_MEDIA_TYPE") {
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
		// Reuse this real wire/store fixture for exact parser failures. Count
		// every durable side effect independently, including rejected updates.
		durable := func() string {
			t.Helper()
			var value string
			if e := admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM spatial.metadata_objects)||'|'||(SELECT count(*) FROM spatial.metadata_record_revisions)||'|'||(SELECT count(*) FROM spatial.resource_authorities)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)||'|'||(SELECT count(*) FROM spatial.mutation_receipts)`).Scan(&value); e != nil {
				t.Fatal(e)
			}
			return value
		}
		withAttrs := func(attrs string) []byte {
			t.Helper()
			var envelope map[string]json.RawMessage
			if e := json.Unmarshal(free.JSON(), &envelope); e != nil {
				t.Fatal(e)
			}
			delete(envelope, "attributes")
			raw, e := json.Marshal(envelope)
			if e != nil {
				t.Fatal(e)
			}
			return []byte(strings.TrimSuffix(string(raw), "}") + `,"attributes":` + attrs + `}`)
		}
		attempt := 0
		reject := func(raw []byte, want int, wantCode string) {
			t.Helper()
			for _, method := range []string{"POST", "PUT"} {
				for _, compressed := range []bool{false, true} {
					attempt++
					before := durable()
					path, tag := "records", ""
					if method == "PUT" {
						path, tag = "records/"+id, ETag(id, 7)
					}
					status, body := send(method, path, raw, compressed, tag, fmt.Sprintf("metadata-exact-invalid-%03d", attempt))
					var problem struct {
						Code  string `json:"code"`
						Error struct {
							Code string `json:"code"`
						} `json:"error"`
					}
					decodeErr := json.Unmarshal([]byte(body), &problem)
					// Compressed request bodies are unsupported: every compressed
					// attempt is refused 415 by the shared bounded reader.
					expect, expectCode := want, wantCode
					if compressed {
						expect, expectCode = 415, "UNSUPPORTED_MEDIA_TYPE"
					}
					if expect == 413 || compressed {
						problem.Code = problem.Error.Code
					}
					if decodeErr != nil || status != expect || problem.Code != expectCode {
						t.Fatalf("invalid boundary %d: got %d %s, want %d %s", attempt, status, problem.Code, expect, expectCode)
					}
					current, e := s.ReadRecord(ctx, a, id)
					if e != nil || current.Revision != 7 || !bytes.Equal(current.Document.JSON(), free.JSON()) || durable() != before {
						t.Fatal("invalid wire input committed effects or changed prior revision", e)
					}
				}
			}
		}
		reject(append(free.JSON(), bytes.Repeat([]byte(" "), RecordBytes+1-len(free.JSON()))...), 413, "PAYLOAD_TOO_LARGE")
		for _, raw := range []string{`{"x":1,"x":2}`, `{"x":1,"\u0078":2}`, `{"nested":{"x":1,"x":2}}`} {
			reject(withAttrs(raw), 400, "DUPLICATE_KEY")
		}
		for _, token := range []string{"NaN", "Infinity", "-Infinity"} {
			reject(withAttrs(`{"number":`+token+`}`), 400, "MALFORMED_REQUEST")
		}
		for _, token := range []string{"1e309", "-1e309", "9007199254740992", "9.007199254740992e15", "9007199254740992.0"} {
			reject(withAttrs(`{"number":`+token+`}`), 422, "UNSAFE_NUMBER")
		}
		base := strings.TrimSuffix(string(free.JSON()), "}")
		for _, suffix := range []string{`,"valid_from":"2026-10-21T00:00:00Z","valid_to":"2026-10-21T00:00:00Z"}`, `,"valid_from":"2026-10-22T00:00:00Z","valid_to":"2026-10-21T00:00:00Z"}`, `,"valid_from":"2026-02-30T00:00:00Z"}`, `,"valid_from":"2026-10-21T00:00:00"}`} {
			reject([]byte(base+suffix), 422, "INVALID_EFFECTIVE_INTERVAL")
		}
		for _, key := range []string{"subject_id", "subject_kind", "subject_revision", "schema_version"} {
			var envelope map[string]json.RawMessage
			if e := json.Unmarshal(free.JSON(), &envelope); e != nil {
				t.Fatal(e)
			}
			envelope[key] = json.RawMessage("null")
			raw, e := json.Marshal(envelope)
			if e != nil {
				t.Fatal(e)
			}
			reject(raw, 400, "MALFORMED_REQUEST")
		}
		reject([]byte(strings.Replace(string(free.JSON()), `"schema_version":1`, `"schema_version":2`, 1)), 400, "MALFORMED_REQUEST")
		for _, kind := range []string{"fields", "depth"} {
			for _, over := range []bool{false, true} {
				attrs := ""
				if kind == "fields" {
					values := map[string]int{}
					n := 64
					if over {
						n++
					}
					for i := 0; i < n; i++ {
						values[fmt.Sprintf("field-%02d", i)] = i
					}
					raw, e := json.Marshal(values)
					if e != nil {
						t.Fatal(e)
					}
					attrs = string(raw)
				} else {
					n := 8
					if over {
						n++
					}
					attrs = `{"nested":` + strings.Repeat("[", n) + "0" + strings.Repeat("]", n) + "}"
				}
				if over {
					reject(withAttrs(attrs), 422, "TOO_COMPLEX")
				} else {
					for _, compressed := range []bool{false, true} {
						attempt++
						status, _ := send("POST", "records", withAttrs(attrs), compressed, "", fmt.Sprintf("metadata-exact-limit-%03d", attempt))
						// Compressed request bodies are unsupported and refused 415.
						if want := map[bool]int{false: 200, true: 415}[compressed]; status != want {
							t.Fatal("at-limit input", kind, compressed, status)
						}
					}
				}
			}
		}
		// Custom authority-looking keys and lossless strings remain inert data;
		// the committed owner and subject are derived from trusted authority.
		exact := withAttrs(`{"owner":"forged","acl":"public","subject_id":"forged","revision":999,"number":"9007199254740992","decimal":"0.123456789012345678901","n":null,"zero":0,"false":false}`)
		status, body := send("POST", "records", exact, false, "", "metadata-exact-inert-001")
		var created access.Receipt
		if status != 200 || json.Unmarshal([]byte(body), &created) != nil {
			t.Fatal("lossless input failed", status)
		}
		canonical, e := s.ReadRecord(ctx, a, created.ResourceID)
		if e != nil || canonical.AuthorSubject != "A" || canonical.Document.Subject() != free.Subject() {
			t.Fatal("custom attribute changed envelope", e)
		}
		for _, token := range []string{`"9007199254740992"`, `"0.123456789012345678901"`, `"n":null`, `"zero":0`, `"false":false`} {
			if !bytes.Contains(canonical.Document.JSON(), []byte(token)) {
				t.Fatal("lossless value changed", token)
			}
		}
		// Exercise the same independently authored typed values through editing,
		// publication and canonical transfer. The local URL is an actual canary,
		// not an assertion that a URL-looking string is a safe outbound request.
		fetches := make(chan struct{}, 1)
		canary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			select {
			case fetches <- struct{}{}:
			default:
			}
			w.WriteHeader(http.StatusNoContent)
		}))
		defer canary.Close()
		urls, _ := json.Marshal([]string{canary.URL + "/no-fetch", "file:///tmp/maps-metadata-no-fetch", "javascript:window.metadataExecuted=1", "https://example.invalid/no-fetch"})
		attrs := `{"decimal":0.12345678901234567890123456789,"large_id":"9007199254740993","safe_integer":9007199254740991,"é":1,"é":2,"ಕನ್ನಡ":"ಸ್ಥಳ","中文":"名称","n":null,"empty":"","array":[],"object":{},"zero":0,"false":false,"html":"<script>window.metadataExecuted=1</script>","__proto__":{"polluted":"no"},"formula":"=1+2","urls":` + string(urls) + `}`
		typed := mustRecord(t, string(withAttrs(attrs)))
		typedReceipt, e := s.CreateAreaRecord(ctx, a, "metadata-value-transfer-create", typed)
		if e != nil {
			t.Fatal(e)
		}
		// Replacing an entire custom document is explicit removal, never merge
		// patch null-deletion. Preserve the historical null and every other key.
		edited := mustRecord(t, string(withAttrs(strings.Replace(attrs, `,"zero":0`, "", 1))))
		changed, e := s.ReplaceAreaRecord(ctx, a, typedReceipt.ResourceID, "metadata-value-explicit-remove", 1, edited, "Explicitly remove zero; retain custom null")
		if e != nil {
			t.Fatal(e)
		}
		old, e := s.GetRevision(ctx, a, typedReceipt.ResourceID, 1)
		if e != nil || !bytes.Equal(old.Document.JSON(), typed.JSON()) {
			t.Fatal("typed history changed", e)
		}
		if e := s.Authority.Grant(ctx, a, typedReceipt.ResourceID, changed.Revision, issuer, "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		published, e := s.Publish(ctx, pub, typedReceipt.ResourceID, "metadata-value-publish", changed.Revision, "Review complete inert value fixture")
		if e != nil {
			t.Fatal(e)
		}
		public, e := s.PublicRecord(ctx, published.ResourceID, time.Now())
		if e != nil || !bytes.Equal(public.Document.JSON(), edited.JSON()) {
			t.Fatal("public typed values changed", e)
		}
		secret, e := s.CreateAreaRecord(ctx, a, "metadata-separate-private-create", mustRecord(t, string(withAttrs(`{"private_canary":"separate-private-record"}`))))
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.PublicRecord(ctx, secret.ResourceID, time.Now()); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("separate private record disclosed", e)
		}
		for index, document := range []Document{typed, edited} {
			copy, e := s.CreateAreaRecord(ctx, a, fmt.Sprintf("metadata-transfer-%d", index), document)
			if e != nil {
				t.Fatal(e)
			}
			x, e := s.ExportAreaRecord(ctx, a, copy.ResourceID, fmt.Sprintf("typed-values-%d", index))
			if e != nil {
				t.Fatal(e)
			}
			imported, e := s.ImportAreaRecord(ctx, a, bytes.NewReader(x.JSON()))
			if e != nil {
				t.Fatal(e)
			}
			y, e := s.ExportAreaRecord(ctx, a, imported.ResourceID, fmt.Sprintf("typed-values-%d", index))
			if e != nil || !bytes.Equal(x.JSON(), y.JSON()) {
				t.Fatal("typed transfer changed", e)
			}
			got, e := s.ReadRecord(ctx, a, imported.ResourceID)
			if e != nil || !bytes.Equal(got.Document.JSON(), document.JSON()) || got.Lifecycle != "draft" {
				t.Fatal("typed imported document changed", e)
			}
		}
		if len(fetches) != 0 {
			t.Fatal("metadata URL was fetched")
		}
		// The handler boundary must retain the domain's concurrency guarantees.
		// Shared request setup is unchanged; each request owns its recorder/body.
		type wireResult struct {
			status int
			body   string
		}
		createBody := withAttrs(`{"concurrent":"original","zero":0}`)
		start := make(chan struct{})
		results := make(chan wireResult, 2)
		for range 2 {
			go func() {
				<-start
				code, body := send("POST", "records", createBody, false, "", "metadata-http-concurrent-create")
				results <- wireResult{code, body}
			}()
		}
		close(start)
		var same access.Receipt
		for range 2 {
			r := <-results
			var receipt access.Receipt
			if r.status != 200 || json.Unmarshal([]byte(r.body), &receipt) != nil || receipt.Revision != 1 {
				t.Fatal("concurrent HTTP create", r)
			}
			if same.ResourceID != "" && receipt != same {
				t.Fatal("different replay receipt")
			}
			same = receipt
		}
		joined := func() int {
			var n int
			if e := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.permission_events e JOIN spatial.mutation_outbox o ON o.event_id=e.id JOIN spatial.mutation_receipts m ON m.event_id=e.id WHERE e.resource_id=$1`, same.ResourceID).Scan(&n); e != nil {
				t.Fatal(e)
			}
			return n
		}
		if joined() != 1 {
			t.Fatal("duplicate/missing HTTP create effects")
		}
		original, e := s.ReadRecord(ctx, a, same.ResourceID)
		if e != nil || !bytes.Contains(original.Document.JSON(), []byte(`"concurrent":"original"`)) {
			t.Fatal("HTTP original document missing", e)
		}
		prior := durable()
		code, _ := send("POST", "records", withAttrs(`{"concurrent":"different"}`), false, "", "metadata-http-concurrent-create")
		if code != 409 || durable() != prior {
			t.Fatal("HTTP key/body conflict mutated")
		}
		unchanged, e := s.ReadRecord(ctx, a, same.ResourceID)
		if e != nil || !bytes.Equal(unchanged.Document.JSON(), original.Document.JSON()) {
			t.Fatal("HTTP conflict changed canonical input", e)
		}
		for _, tag := range []struct {
			value  string
			status int
		}{{"", 428}, {"null", 412}, {ETag(same.ResourceID, 42), 412}} {
			code, _ := send("PUT", "records/"+same.ResourceID, createBody, false, tag.value, "metadata-http-precondition-"+fmt.Sprint(tag.status))
			if code != tag.status || durable() != prior {
				t.Fatal("HTTP precondition changed state", tag.status, code)
			}
		}
		start = make(chan struct{})
		for _, label := range []string{"red", "blue"} {
			go func(label string) {
				<-start
				code, body := send("PUT", "records/"+same.ResourceID, withAttrs(`{"concurrent":"`+label+`"}`), false, ETag(same.ResourceID, 1), "metadata-http-edit-"+label)
				results <- wireResult{code, body}
			}(label)
		}
		close(start)
		wins, stale := 0, 0
		for range 2 {
			r := <-results
			switch r.status {
			case 200:
				wins++
			case 412:
				stale++
			default:
				t.Fatal("HTTP edit race", r)
			}
		}
		latest, e := s.ReadRecord(ctx, a, same.ResourceID)
		if e != nil || latest.Revision != 2 || wins != 1 || stale != 1 || joined() != 2 {
			t.Fatal("HTTP edit race lost/duplicated effects", e, wins, stale)
		}
		t.Logf("exact_metadata_wire_boundary_attempts=%d atomic_rejection_and_prior_revision_checks=passed", attempt)
		code, body = send("PUT", "records/"+id, free.JSON(), false, "", "metadata-wire-no-tag-01")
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
