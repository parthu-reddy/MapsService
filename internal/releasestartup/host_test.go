package releasestartup

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
)

func TestHostFailedDrainRetainsCleanupAndFencesRequests(t *testing.T) {
	var logs bytes.Buffer
	previous := log
	log = slog.New(slog.NewJSONHandler(&logs, nil))
	defer func() { log = previous }()
	calls, closed := 0, 0
	var once sync.Once
	unavailable := errors.New("bounded native drain")
	h := &Host{Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), drain: func(ctx context.Context) error {
		calls++
		if calls == 1 {
			return unavailable
		}
		return nil
	}, close: func() { once.Do(func() { closed++ }) }}
	r := httptest.NewRequest("GET", "http://localhost/healthz", nil)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 204 {
		t.Fatal(w.Code)
	}
	if !errors.Is(h.Shutdown(context.Background()), unavailable) || closed != 0 {
		t.Fatal("failed drain released resources")
	}
	w = httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 503 || w.Header().Get("Cache-Control") != "no-store" {
		t.Fatal("failed drain kept serving")
	}
	id := w.Header().Get("X-Request-ID")
	if len(id) != 32 {
		t.Fatal("shutdown refusal lacks request correlation")
	}
	found := false
	for _, line := range strings.Split(strings.TrimSpace(logs.String()), "\n") {
		var event map[string]any
		if json.Unmarshal([]byte(line), &event) != nil {
			t.Fatal("invalid structured shutdown log")
		}
		if event["stage"] == "request_fenced" {
			found = event["operation"] == "public_shutdown" && event["request_id"] == id && event["duration_seconds"] != nil && event["error_kind"] == "host_stopping"
		}
	}
	if !found {
		t.Fatal("shutdown refusal lacks correlated stage/cause")
	}

	if h.Close() != nil || closed != 1 || h.Close() != nil || closed != 1 {
		t.Fatal("explicit reap retry or idempotent cleanup failed")
	}
}
