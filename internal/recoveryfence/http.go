package recoveryfence

import (
	"context"
	"errors"
	"net/http"
	"strings"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
)

var errBound = errors.New("protected response exceeds recovery buffer")

type response struct {
	header http.Header
	status int
	body   []byte
	max    int
	failed bool
}

func (w *response) Header() http.Header { return w.header }
func (w *response) WriteHeader(status int) {
	if w.status == 0 && status >= 200 && status <= 599 {
		w.status = status
	}
}
func (w *response) Write(raw []byte) (int, error) {
	if w.failed || len(raw) > w.max-len(w.body) {
		w.failed = true
		return 0, errBound
	}
	if w.status == 0 {
		w.status = http.StatusOK
	}
	needed := len(w.body) + len(raw)
	if needed > cap(w.body) {
		capacity := min(w.max, max(needed, max(64, cap(w.body)*2)))
		next := make([]byte, len(w.body), capacity)
		copy(next, w.body)
		clear(w.body)
		w.body = next
	}
	w.body = append(w.body, raw...)
	return len(raw), nil
}

func validHeaders(h http.Header) bool {
	n := 0
	for key, values := range h {
		if key == "" || strings.ContainsAny(key, "\r\n\x00") {
			return false
		}
		n += len(key)
		for _, value := range values {
			if strings.ContainsAny(value, "\r\n\x00") {
				return false
			}
			n += len(value)
		}
		if n > 16384 {
			return false
		}
	}
	return true
}

// Handler applies a fixed process-owned scope to a bounded, non-streaming
// protected adapter. Mount immutable public assets separately: no URL/header
// selects an exemption. Current domain ACL/epoch checks are still mandatory.
// The adapter must honor context, buffer side effects transactionally and never
// hijack/stream: this writer deliberately implements neither Flusher nor Hijacker.
func (f *Fence) Handler(scope Scope, next http.Handler) http.Handler {
	return f.Covering([]Scope{scope}, next)
}

// allOpen reports whether every scope is open; the caller holds f.mu.
func (f *Fence) allOpen(scopes []Scope) bool {
	for _, s := range scopes {
		if !f.open[s] {
			return false
		}
	}
	return len(scopes) > 0
}

// Covering is Handler for a response that depends on several scopes: it is
// released only while every one of them is open, with a single bounded buffer.
func (f *Fence) Covering(scopes []Scope, next http.Handler) http.Handler {
	scopes = append([]Scope(nil), scopes...)
	scope := Scope(0)
	if len(scopes) > 0 {
		scope = scopes[0]
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		started, run := time.Now(), correlation()
		deny := func(cause string) {
			f.log(scope, "protected_response", run, started, cause)
			for _, key := range []string{"ETag", "Last-Modified", "Content-Disposition", "Content-Length", "Set-Cookie", "Location"} {
				w.Header().Del(key)
			}
			w.Header().Set("Cache-Control", "private, no-store")
			w.Header().Set("X-Content-Type-Options", "nosniff")
			httpapi.Fail(w, r, 503, "RECOVERY_SECURITY_FENCED", "Current security reconciliation is required.")
		}
		f.mu.RLock()
		opened, ticket := f.allOpen(scopes), Ticket{f.boot, f.generation}
		f.mu.RUnlock()
		if !opened || next == nil || r.Context().Err() != nil {
			deny("closed")
			return
		}
		select {
		case f.slots <- struct{}{}:
			defer func() { <-f.slots }()
		default:
			deny("response_capacity")
			return
		}
		ctx, cancel := context.WithCancel(r.Context())
		defer cancel()
		f.mu.Lock()
		if !f.allOpen(scopes) || ticket != (Ticket{f.boot, f.generation}) || ctx.Err() != nil {
			f.mu.Unlock()
			deny("superseded")
			return
		}
		f.requests[&cancel] = struct{}{}
		f.mu.Unlock()
		defer func() {
			f.mu.Lock()
			delete(f.requests, &cancel)
			f.mu.Unlock()
		}()
		buffer := &response{header: make(http.Header), max: f.maxBytes}
		defer func() { clear(buffer.body) }()
		next.ServeHTTP(buffer, r.WithContext(ctx))
		if buffer.failed || !validHeaders(buffer.header) {
			deny("response_bound")
			return
		}
		f.mu.RLock()
		defer f.mu.RUnlock()
		if !f.allOpen(scopes) || ticket != (Ticket{f.boot, f.generation}) || ctx.Err() != nil {
			deny("superseded")
			return
		}
		// Lock through the actual write: Close cannot return before this final
		// old-generation send finishes. Caller/server owns the write deadline.
		for key, values := range buffer.header {
			w.Header()[key] = append([]string(nil), values...)
		}
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		status := buffer.status
		if status == 0 {
			status = http.StatusOK
		}
		w.WriteHeader(status)
		if r.Method != http.MethodHead {
			if _, err := w.Write(buffer.body); err != nil {
				f.log(scope, "response_write", run, started, "write_unavailable")
			}
		}
	})
}
