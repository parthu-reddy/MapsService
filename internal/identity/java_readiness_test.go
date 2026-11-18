package identity

import (
	"context"
	"net/http"
	"testing"
	"time"
)

// Distinct from the mTLS lifecycle test: an unrelated HTTP listener, proxy
// error, redirect, or partial response must not satisfy application readiness.
func TestJavaReadinessRequiresExactPeerRefusal(t *testing.T) {
	for _, tc := range []struct {
		name, body, media, encoding string
		status                      int
	}{
		{"generic success", `{}`, "application/json", "", 200},
		{"peer denied", `{"version":1,"active":false,"code":"PEER_DENIED"}`, "application/json", "", 403},
		{"redirect", `{}`, "application/json", "", 302},
		{"missing active", `{"version":1,"code":"METHOD_NOT_ALLOWED"}`, "application/json", "", 405},
		{"wrong version", `{"version":2,"active":false,"code":"METHOD_NOT_ALLOWED"}`, "application/json", "", 405},
		{"active", `{"version":1,"active":true,"code":"METHOD_NOT_ALLOWED"}`, "application/json", "", 405},
		{"wrong content type", `{"version":1,"active":false,"code":"METHOD_NOT_ALLOWED"}`, "text/html", "", 405},
		{"encoded", `{"version":1,"active":false,"code":"METHOD_NOT_ALLOWED"}`, "application/json", "gzip", 405},
		{"truncated", `{"version":1,"active":false,"code":`, "application/json", "", 405},
	} {
		t.Run(tc.name, func(t *testing.T) {
			f, _ := javaTLS(t)
			// Preserve the existing mTLS server/certificates; change only its
			// application response before this fixture receives any request.
			f.server.Config.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				w.Header().Set("Content-Type", tc.media)
				if tc.encoding != "" {
					w.Header().Set("Content-Encoding", tc.encoding)
				}
				w.WriteHeader(tc.status)
				_, _ = w.Write([]byte(tc.body))
			})
			ctx, cancel := context.WithTimeout(context.Background(), time.Second)
			defer cancel()
			if f.client.reachable(ctx) == nil {
				t.Fatal("unexpected response satisfied readiness")
			}
		})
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
