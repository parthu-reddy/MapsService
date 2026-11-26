package identity

import (
	"bytes"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// A request body is bounded by progress: uploadIdle without bytes, or an average
// below uploadFloor, is 408 UPLOAD_TIMEOUT answered by the edge whatever the
// domain does. An upload holds an upload slot, not an identity slot, and the
// javaOperationLimit processing budget starts when the body ends. Separate from
// the renewal tests: these cover the request's phases, not the decision.
func TestJavaUploadIsBoundedByProgressNotByATotal(t *testing.T) {
	type observed struct {
		status                                       int
		body                                         string
		read                                         error
		identityDuring, identityAfter, uploadsDuring int
		ctxAfterBody                                 error
		domainWrote                                  bool
		records                                      []map[string]any
	}
	run := func(t *testing.T, body io.ReadCloser, prepare func(*JavaAdapter)) (observed, *JavaAdapter) {
		f, a, _, cookie, state := adapterFixture(t)
		if prepare != nil {
			prepare(a)
		}
		var got observed
		var sink bytes.Buffer
		handler := httpapi.NewTelemetry("edge", &sink).Wrap(a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if s, ok := body.(*stepBody); ok && s.during == nil {
				s.during = func() { got.identityDuring, got.uploadsDuring = len(a.admitted), len(a.uploads) }
			}
			_, got.read = io.ReadAll(r.Body)
			got.identityAfter = len(a.admitted)
			got.ctxAfterBody = r.Context().Err()
			w.WriteHeader(http.StatusNoContent)
			got.domainWrote = true
			_, _ = w.Write([]byte("domain"))
		})))
		r := peerRequest(f, a, "POST", "/api/v1/resources", cookie)
		r.Header.Set("Origin", a.config.PublicOrigin)
		r.Header.Set("X-CSRF-Token", state.CSRF)
		r.Body, r.ContentLength = body, -1
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, r)
		got.status, got.body = w.Code, w.Body.String()
		got.records = identityRecords(t, sink.String())
		return got, a
	}
	// steady sends `chunks` chunks of `size` bytes, sleeping `gap` before each.
	steady := func(chunks, size int, gap time.Duration) *stepBody {
		b := &stepBody{}
		for range chunks {
			b.chunks = append(b.chunks, strings.Repeat("x", size))
		}
		sent := 0
		b.during = nil
		b.pace = func() {
			if sent < chunks {
				time.Sleep(gap)
			}
			sent++
		}
		return b
	}

	t.Run("a steady upload longer than the old 2 s total succeeds", func(t *testing.T) {
		t.Parallel()
		// 7 x 160 KiB over ~3.5 s: above uploadFloor after the idle grace, no gap of uploadIdle.
		got, a := run(t, steady(7, 160<<10, 500*time.Millisecond), nil)
		if got.status != http.StatusNoContent || got.read != nil || got.ctxAfterBody != nil {
			t.Fatalf("status=%d read=%v ctx=%v: a steady upload past 3 s must reach the domain with its processing budget",
				got.status, got.read, got.ctxAfterBody)
		}
		if got.identityDuring != 0 || got.uploadsDuring != 1 || got.identityAfter != 1 || len(a.uploads) != 0 {
			t.Fatalf("identity during=%d after=%d uploads during=%d after=%d: the upload must hold an upload slot, not an identity slot",
				got.identityDuring, got.identityAfter, got.uploadsDuring, len(a.uploads))
		}
		uploadEvent(t, got.records, "body", "completed")
	})
	t.Run("an upload below the floor is 408 from the edge", func(t *testing.T) {
		t.Parallel()
		// 1 byte per 900 ms: never idle for uploadIdle, but far below uploadFloor.
		got, a := run(t, steady(4, 1, 900*time.Millisecond), nil)
		if got.status != http.StatusRequestTimeout || !strings.Contains(got.body, `"code":"UPLOAD_TIMEOUT"`) || !errors.Is(got.read, errUploadTooSlow) {
			t.Fatalf("status=%d body=%q read=%v", got.status, got.body, got.read)
		}
		if strings.Contains(got.body, "domain") || len(a.uploads) != 0 {
			t.Fatal("the domain's write after the refusal reached the client, or the upload slot leaked")
		}
		uploadEvent(t, got.records, "body", "too_slow")
	})
	t.Run("a stalled upload is 408 from the edge", func(t *testing.T) {
		t.Parallel()
		got, _ := run(t, timeoutBody{}, nil)
		if got.status != http.StatusRequestTimeout || !strings.Contains(got.body, "UPLOAD_TIMEOUT") {
			t.Fatalf("status=%d body=%q", got.status, got.body)
		}
		uploadEvent(t, got.records, "body", "too_slow")
	})
	t.Run("uploads beyond maxUploads are 429 before reading", func(t *testing.T) {
		t.Parallel()
		got, a := run(t, &stepBody{chunks: []string{"{}"}}, func(a *JavaAdapter) {
			for range maxUploads {
				a.uploads <- struct{}{}
			}
		})
		if got.status != http.StatusTooManyRequests || !strings.Contains(got.body, "ADMISSION_EXCEEDED") || len(a.uploads) != maxUploads {
			t.Fatalf("status=%d body=%q uploads=%d", got.status, got.body, len(a.uploads))
		}
		uploadEvent(t, got.records, "admission", "overloaded")
	})
	t.Run("a finished upload that cannot rejoin identity admission is 429", func(t *testing.T) {
		t.Parallel()
		var a *JavaAdapter
		body := &stepBody{chunks: []string{"{}"}}
		body.during = func() {
			for len(a.admitted) < cap(a.admitted) {
				a.admitted <- struct{}{}
			}
		}
		got, _ := run(t, body, func(x *JavaAdapter) { a = x })
		if got.status != http.StatusTooManyRequests || !errors.Is(got.read, access.ErrOverloaded) || len(a.uploads) != 0 {
			t.Fatalf("status=%d read=%v uploads=%d", got.status, got.read, len(a.uploads))
		}
		uploadEvent(t, got.records, "identity_rejoin", "overloaded")
	})
}

// uploadEvent requires exactly one upload event with this stage and cause, so an
// edge refusal is told apart from the domain/request summary of the same status.
func uploadEvent(t *testing.T, records []map[string]any, stage, cause string) {
	t.Helper()
	var uploads []map[string]any
	for _, r := range records {
		if r["operation"] == "upload" {
			uploads = append(uploads, r)
		}
	}
	if len(uploads) != 1 || uploads[0]["stage"] != stage || uploads[0]["cause"] != cause {
		t.Fatalf("upload events %v, want one %s/%s", uploads, stage, cause)
	}
}

// timeoutBody fails as a connection read deadline does.
type timeoutBody struct{}

func (timeoutBody) Read([]byte) (int, error) { return 0, deadlineError{} }
func (timeoutBody) Close() error             { return nil }

type deadlineError struct{}

func (deadlineError) Error() string   { return "i/o timeout" }
func (deadlineError) Timeout() bool   { return true }
func (deadlineError) Temporary() bool { return true }

// A renewal is spaced from the previous Java check instead of being capped: a
// decision that expired again immediately waits renewalSpacing, then renews.
func TestJavaRenewalIsSpacedNotCapped(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	var got []error
	var waited []time.Duration
	handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		p, _ := a.Resolve(r)
		for range 6 {
			p.renewal.mu.Lock()
			p.renewal.current.expires = time.Now().Add(-time.Millisecond)
			p.renewal.mu.Unlock()
			p.expires = time.Now().Add(-time.Millisecond)
			started := time.Now()
			_, err := access.Current(r.Context(), p)
			got, waited = append(got, err), append(waited, time.Since(started))
		}
		w.WriteHeader(http.StatusNoContent)
	}))
	r := peerRequest(f, a, "GET", "/api/v1/resources", cookie)
	r.Header.Set("Origin", a.config.PublicOrigin)
	r.Header.Set("X-CSRF-Token", state.CSRF)
	before := f.calls.Load()
	handler.ServeHTTP(httptest.NewRecorder(), r)
	if calls := f.calls.Load() - before; calls != 7 {
		t.Fatalf("Java calls=%d, want 1 decision + 6 renewals (more than the old cap of 4)", calls)
	}
	for i, err := range got {
		if err != nil || waited[i] < renewalSpacing-20*time.Millisecond {
			t.Fatalf("renewal %d: err=%v waited %v, want success after about %v", i, err, waited[i], renewalSpacing)
		}
	}
}
