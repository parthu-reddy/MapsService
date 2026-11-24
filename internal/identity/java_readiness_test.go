package identity

import (
	"context"
	"net/http"
	"strings"
	"testing"
	"time"
)

// Distinct from the mTLS lifecycle test: an unrelated HTTP listener, proxy
// error, redirect, partial response or the old method refusal must not satisfy
// application readiness; only Java's exact ready answer does.
func TestJavaReadinessRequiresExactReadyAnswer(t *testing.T) {
	const exact = `{"version":1,"ready":true}`
	for _, tc := range []struct {
		name, body, media, encoding string
		status                      int
		ready                       bool
	}{
		{"exact", exact, "application/json", "", 200, true},
		{"exact with charset", exact, "application/json; charset=utf-8", "", 200, true},
		{"generic success", `{}`, "application/json", "", 200, false},
		{"not ready", `{"version":1,"ready":false}`, "application/json", "", 200, false},
		{"extra field", `{"version":1,"ready":true,"active":true}`, "application/json", "", 200, false},
		{"missing ready", `{"version":1}`, "application/json", "", 200, false},
		{"wrong version", `{"version":2,"ready":true}`, "application/json", "", 200, false},
		{"method refusal", `{"version":1,"active":false,"code":"METHOD_NOT_ALLOWED"}`, "application/json", "", 405, false},
		{"peer denied", `{"version":1,"active":false,"code":"PEER_DENIED"}`, "application/json", "", 403, false},
		{"exact body wrong status", exact, "application/json", "", 202, false},
		{"redirect", exact, "application/json", "", 302, false},
		{"wrong content type", exact, "text/html", "", 200, false},
		{"encoded", exact, "application/json", "gzip", 200, false},
		{"truncated", `{"version":1,"ready":`, "application/json", "", 200, false},
		{"oversize", exact + strings.Repeat(" ", 1025), "application/json", "", 200, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			f, _ := javaTLS(t)
			// Preserve the existing mTLS server/certificates; change only its
			// application response before this fixture receives any request.
			f.server.Config.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if r.Method != http.MethodGet || r.URL.Path != "/internal/maps/v1/ready" || r.URL.RawQuery != "" ||
					r.ContentLength != 0 || r.Header.Get("Authorization") != "" || r.Header.Get("Cookie") != "" {
					t.Errorf("readiness probe sent %s %s with a query, body or credential", r.Method, r.URL.Path)
				}
				w.Header().Set("Content-Type", tc.media)
				if tc.encoding != "" {
					w.Header().Set("Content-Encoding", tc.encoding)
				}
				w.WriteHeader(tc.status)
				_, _ = w.Write([]byte(tc.body))
			})
			ctx, cancel := context.WithTimeout(context.Background(), time.Second)
			defer cancel()
			if got := f.client.reachable(ctx) == nil; got != tc.ready {
				t.Fatalf("ready=%v, want %v", got, tc.ready)
			}
		})
	}
}

func TestJavaReadinessRejectsLateSuccess(t *testing.T) {
	f, _ := javaTLS(t)
	f.server.Config.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		<-r.Context().Done()
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"version":1,"ready":true}`))
	})
	ctx, cancel := context.WithTimeout(context.Background(), 25*time.Millisecond)
	defer cancel()
	if f.client.reachable(ctx) == nil {
		t.Fatal("readiness accepted a success written after its deadline")
	}
}

func TestJavaReadinessHonorsCancellation(t *testing.T) {
	f, _ := javaTLS(t)
	f.server.Config.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		<-r.Context().Done()
	})
	ctx, cancel := context.WithTimeout(context.Background(), 25*time.Millisecond)
	defer cancel()
	if f.client.reachable(ctx) == nil {
		t.Fatal("cancelled readiness probe succeeded")
	}
}
