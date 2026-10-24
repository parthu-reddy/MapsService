//go:build integration

package discovery

import (
	"context"
	"encoding/json"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Only the explicitly owned disposable integration binary exposes this listener.
// Product executables do not mount the candidate or these fixture controls.
func testNativeSearchBrowser(t *testing.T, ctx context.Context, input *ingestion.OSM, index *os.Root, svc Service) {
	x, err := NewEnglishIndex(ctx, input, index)
	if err != nil {
		t.Fatal(err)
	}
	svc.English = x
	h := Handler(svc)
	var holding atomic.Int64
	var cancelled atomic.Int64
	observed := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/search-fixture-status" {
			httpapi.JSON(w, 200, map[string]any{"holding": holding.Load(), "cancelled": cancelled.Load()})
			return
		}
		if r.Header.Get("X-Owned-Delay") == "cancel" {
			holding.Add(1)
			defer holding.Add(-1)
			select {
			case <-r.Context().Done():
				cancelled.Add(1)
				return
			case <-time.After(8 * time.Second):
			}
		}
		h.ServeHTTP(w, r)
	})
	srv := httptest.NewUnstartedServer(observed)
	l, err := net.Listen("tcp", "0.0.0.0:8794")
	if err != nil {
		t.Fatal(err)
	}
	srv.Listener.Close()
	srv.Listener = l
	srv.Start()
	defer srv.Close()
	if err = os.WriteFile("/results/browser-ready.json", []byte(`{"ready":true}`), 0600); err != nil {
		t.Fatal(err)
	}
	for {
		if _, err = os.Stat("/results/browser-done"); err == nil {
			data, _ := json.Marshal(map[string]any{"holding": holding.Load(), "cancelled": cancelled.Load()})
			if err = os.WriteFile("/results/browser-cancellation.json", data, 0600); err != nil {
				t.Fatal(err)
			}
			return
		}
		select {
		case <-ctx.Done():
			t.Fatal("bounded browser fixture timeout")
			return
		case <-time.After(100 * time.Millisecond):
		}
	}
}
