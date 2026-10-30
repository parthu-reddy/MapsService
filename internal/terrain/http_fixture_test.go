//go:build integration

package terrain

import (
	"context"
	"encoding/json"
	"math"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"sync/atomic"
	"syscall"
	"testing"
	"time"
)

type browserHeights struct{ meta Metadata }

func (s browserHeights) Metadata() Metadata { return s.meta }
func (s browserHeights) Sample(ctx context.Context, lon, lat float64) (float64, bool, error) {
	if ctx.Err() != nil {
		return 0, false, ctx.Err()
	}
	// Owned analytic hills, never a recoloured street image or an actual DEM.
	return 900 + 180*math.Sin((lon-77.596)*350)*math.Cos((lat-12.974)*350), true, nil
}

func TestTerrainBrowserFixture(t *testing.T) {
	if os.Getenv("MAPS_TERRAIN_BROWSER_FIXTURE") != "owned-disposable" {
		t.Skip("explicit owned fixture only")
	}
	var c struct{ PublicURL, Listen, Ready string }
	raw, err := os.ReadFile(os.Getenv("MAPS_TERRAIN_BROWSER_CONFIG"))
	if err != nil || json.Unmarshal(raw, &c) != nil {
		t.Fatal("fixture configuration")
	}
	address, err := net.ResolveTCPAddr("tcp", c.Listen)
	if err != nil || !address.IP.IsLoopback() {
		t.Fatal("owned loopback required")
	}
	var admitted atomic.Bool
	source := browserHeights{Metadata{Release: "sha256:" + strings.Repeat("e", 64), Source: "Owned analytic elevation fixture", Date: "2026-10-30", VerticalDatum: "Owned synthetic reference", Attribution: "Owned analytic heights; no actual geographic accuracy claim", Model: "synthetic", ResolutionMetres: 30, MaxZoom: 14, Synthetic: true}}
	h, err := NewHTTP(source, HTTPConfig{PublicURL: c.PublicURL, Bounds: [4]float64{77.4, 12.8, 77.8, 13.2}, MinZoom: 12, Check: func(context.Context) error {
		if !admitted.Load() {
			return ErrUnavailable
		}
		return nil
	}})
	if err != nil {
		t.Fatal(err)
	}
	mux := http.NewServeMux()
	mux.HandleFunc(h.prefix+"fixture/admission", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.URL.Query().Get("admitted") != "0" && r.URL.Query().Get("admitted") != "1" {
			http.NotFound(w, r)
			return
		}
		admitted.Store(r.URL.Query().Get("admitted") == "1")
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(204)
	})
	mux.Handle("/", h)
	l, err := net.Listen("tcp", c.Listen)
	if err != nil {
		t.Fatal(err)
	}
	server := &http.Server{Handler: mux, ReadHeaderTimeout: 3 * time.Second}
	done := make(chan error, 1)
	go func() { done <- server.Serve(l) }()
	if err = os.WriteFile(c.Ready, []byte("ready\n"), 0600); err != nil {
		t.Fatal(err)
	}
	stop := make(chan os.Signal, 1)
	signal.Notify(stop, syscall.SIGTERM, syscall.SIGINT)
	defer signal.Stop(stop)
	select {
	case <-stop:
	case <-time.After(8 * time.Minute):
		t.Error("owned fixture deadline")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	if err := server.Shutdown(ctx); err != nil {
		t.Error("owned shutdown", err)
	}
	if err := <-done; err != http.ErrServerClosed {
		t.Error(err)
	}
}
