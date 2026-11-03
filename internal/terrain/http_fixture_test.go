//go:build integration

package terrain

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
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

type browserHeights struct {
	meta Metadata
	void *atomic.Bool
}

func (s browserHeights) Metadata() Metadata { return s.meta }
func (s browserHeights) Sample(ctx context.Context, lon, lat float64) (float64, bool, error) {
	if ctx.Err() != nil {
		return 0, false, ctx.Err()
	}
	if s.void != nil && s.void.Load() {
		return 0, false, nil
	}
	// Owned analytic hills, never a recoloured street image or an actual DEM.
	return 900 + 180*math.Sin((lon-77.596)*350)*math.Cos((lat-12.974)*350), true, nil
}

func TestTerrainBrowserFixture(t *testing.T) {
	if os.Getenv("MAPS_TERRAIN_BROWSER_FIXTURE") != "owned-disposable" {
		t.Skip("explicit owned fixture only")
	}
	var c struct{ PublicURL, Listen, Ready, RasterDirectory, ManifestSHA, DecisionPath, DecisionSHA string }
	raw, err := os.ReadFile(os.Getenv("MAPS_TERRAIN_BROWSER_CONFIG"))
	if err != nil || json.Unmarshal(raw, &c) != nil {
		t.Fatal("fixture configuration")
	}
	address, err := net.ResolveTCPAddr("tcp", c.Listen)
	if err != nil || !address.IP.IsLoopback() {
		t.Fatal("owned loopback required")
	}
	var admitted atomic.Bool
	var void atomic.Bool
	var source Source = browserHeights{meta: Metadata{Release: "sha256:" + strings.Repeat("e", 64), Source: "Owned analytic elevation fixture", Date: "2026-10-30", VerticalDatum: "Owned synthetic reference", Attribution: "Owned analytic heights; no actual geographic accuracy claim", Model: "synthetic", ResolutionMetres: 30, MaxZoom: 14, Synthetic: true}, void: &void}
	bounds := [4]float64{77.4, 12.8, 77.8, 13.2}
	var sampleBounds *[4]float64
	decisionCheck := func() error { return nil }
	if c.RasterDirectory != "" {
		root, e := os.OpenRoot(c.RasterDirectory)
		if e != nil {
			t.Fatal("raster root")
		}
		defer root.Close()
		raw, e := root.ReadFile("manifest.json")
		if e != nil {
			t.Fatal("raster manifest")
		}
		raster, e := OpenRaster(context.Background(), root, raw, c.ManifestSHA)
		if e != nil {
			t.Fatal("verified raster")
		}
		defer raster.Close()
		var m RasterManifest
		if json.Unmarshal(raw, &m) != nil || m.SourceSHA != "a58736cc901e3baca38721d0dd4b1048bf2a67328592e93420c7413d5012ae02" || m.Metadata.Synthetic {
			t.Fatal("approved source identity")
		}
		decisionCheck = func() error {
			body, e := os.ReadFile(c.DecisionPath)
			if e != nil {
				return ErrUnavailable
			}
			h := sha256.Sum256(body)
			if hex.EncodeToString(h[:]) != c.DecisionSHA {
				return ErrUnavailable
			}
			var d struct {
				Decision   string `json:"decision"`
				Source     string `json:"source_sha256"`
				Production bool   `json:"production_admitted"`
			}
			if json.Unmarshal(body, &d) != nil || d.Decision != "approved_bounded_local_use" || d.Source != m.SourceSHA || d.Production {
				return ErrUnavailable
			}
			return nil
		}
		if decisionCheck() != nil {
			t.Fatal("bounded source-use decision")
		}
		source = browserRaster{raster, &void}
		var samples [4]float64
		bounds, samples, e = raster.CoveredTileBounds(12)
		if e != nil {
			t.Fatal("complete source tile coverage")
		}
		sampleBounds = &samples
	}
	h, err := NewHTTP(source, HTTPConfig{PublicURL: c.PublicURL, Bounds: bounds, SampleBounds: sampleBounds, MinZoom: 12, Check: func(context.Context) error {
		if !admitted.Load() {
			return ErrUnavailable
		}
		return decisionCheck()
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
	mux.HandleFunc(h.prefix+"fixture/void", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.URL.Query().Get("enabled") != "0" && r.URL.Query().Get("enabled") != "1" {
			http.NotFound(w, r)
			return
		}
		void.Store(r.URL.Query().Get("enabled") == "1")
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

// Void injection is an explicit fixture fault; the real raster and metadata
// remain unchanged. It never supplies actual source-use admission by itself.
type browserRaster struct {
	raster *Raster
	void   *atomic.Bool
}

func (s browserRaster) Metadata() Metadata { return s.raster.Metadata() }
func (s browserRaster) Sample(ctx context.Context, lon, lat float64) (float64, bool, error) {
	if s.void.Load() {
		return 0, false, nil
	}
	return s.raster.Sample(ctx, lon, lat)
}
