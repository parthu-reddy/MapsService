package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"log/slog"
	"net/http"
	"net/url"
	"os"
	"os/signal"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/countrymap"
)

func validRequest(r *http.Request, host string) bool {
	if r.Host != host || r.URL.ForceQuery || r.Method != "GET" && r.Method != "HEAD" {
		return false
	}
	if r.URL.RawPath != "" {
		// The existing asset loader owns exact decoded font-stack aliases.
		if ok, _ := regexp.MatchString(`^/assets/[a-f0-9]{64}/glyphs/`, r.URL.Path); !ok {
			return false
		}
	}
	if r.URL.RawQuery == "" {
		return true
	}
	return (r.URL.Path == "/assets/maplibre-gl-worker.mjs" || r.URL.Path == "/assets/maplibre-gl-shared.mjs") && r.URL.RawQuery == "v=6.15.0-joined"
}

func main() {
	started := time.Now()
	var configFile string
	flag.StringVar(&configFile, "config", "", "exact local preview configuration")
	flag.Parse()
	log := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	fail := func(stage string) {
		log.Error("country_preview_startup_failed", "operation", "country_preview_startup", "stage", stage, "run_id", "startup", "elapsed_seconds", time.Since(started).Seconds(), "error_kind", "INVALID_PREVIEW_CONFIGURATION")
		os.Exit(1)
	}
	if flag.NArg() != 0 || configFile == "" {
		fail("arguments")
	}
	f, e := os.Open(configFile)
	if e != nil {
		fail("configuration")
	}
	info, e := f.Stat()
	if e != nil || !info.Mode().IsRegular() || info.Size() > 65536 {
		fail("configuration")
	}
	raw, e := io.ReadAll(io.LimitReader(f, 65537))
	f.Close()
	var c struct {
		Preview countrymap.Config `json:"preview"`
		Web     string            `json:"web_directory"`
	}
	if e != nil || len(raw) > 65536 || json.Unmarshal(raw, &c) != nil {
		fail("configuration")
	}
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	load, done := context.WithTimeout(ctx, 5*time.Minute)
	p, e := countrymap.Open(load, c.Preview, log)
	done()
	if e != nil {
		fail("archive_and_index")
	}
	defer p.Close()
	canonical, e := filepath.EvalSymlinks(c.Web)
	if e != nil || !filepath.IsAbs(c.Web) || canonical != c.Web {
		fail("web_assets")
	}
	web, e := os.OpenRoot(c.Web)
	if e != nil {
		fail("web_assets")
	}
	defer web.Close()
	if info, e := web.Stat("country.html"); e != nil || !info.Mode().IsRegular() {
		fail("web_assets")
	}
	public, _ := url.Parse(c.Preview.PublicURL)
	files := http.FileServer(http.FS(web.FS()))
	asset := regexp.MustCompile(`^/assets/[a-f0-9]{64}/`)
	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		at := time.Now()
		var entropy [16]byte
		rand.Read(entropy[:])
		requestID := hex.EncodeToString(entropy[:])
		w.Header().Set("X-Request-ID", requestID)
		requestFailure := func(stage, cause string) {
			log.Warn("country_preview_web_failed", "operation", "country_preview_web", "stage", stage, "request_id", requestID, "elapsed_seconds", time.Since(at).Seconds(), "error_kind", cause)
		}
		w.Header().Set("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; worker-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Cache-Control", "no-store")
		if !validRequest(r, public.Host) {
			requestFailure("validation", "INVALID_PREVIEW_REQUEST")
			http.Error(w, "Invalid local preview request", 400)
			return
		}
		if r.URL.Path == "/preview.json" || strings.HasPrefix(r.URL.Path, "/public/") || asset.MatchString(r.URL.Path) {
			p.ServeHTTP(w, r)
			return
		}
		if r.URL.Path == "/" {
			copy := r.Clone(r.Context())
			u := *r.URL
			u.Path = "/country.html"
			copy.URL = &u
			files.ServeHTTP(w, copy)
			return
		}
		if strings.HasPrefix(r.URL.Path, "/assets/") && !strings.Contains(r.URL.Path, "..") {
			files.ServeHTTP(w, r)
			return
		}
		requestFailure("static_lookup", "STATIC_ASSET_UNAVAILABLE")
		http.NotFound(w, r)
	})
	srv := &http.Server{Addr: public.Host, Handler: handler, ReadHeaderTimeout: 3 * time.Second, ReadTimeout: 8 * time.Second, WriteTimeout: 8 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 16 << 10}
	go func() {
		<-ctx.Done()
		end, stop := context.WithTimeout(context.Background(), 5*time.Second)
		defer stop()
		srv.Shutdown(end)
	}()
	log.Info("country_preview_ready", "operation", "country_preview_startup", "stage", "listen", "run_id", c.Preview.QASHA256, "error_kind", "none", "production_ready", false)
	if e = srv.ListenAndServe(); e != nil && e != http.ErrServerClosed {
		fail("listen")
	}
}
