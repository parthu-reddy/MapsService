// maps-work-dashboard is read-only, loopback developer tooling.
package main

import (
	"context"
	"encoding/json"
	"flag"
	"io"
	"log/slog"
	"mapsservice.local/maps/internal/freshness"
	"mapsservice.local/maps/internal/jobs"
	"mapsservice.local/maps/internal/workdashboard"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"strconv"
	"syscall"
	"time"
)

func main() {
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stderr, nil)))
	started := time.Now()
	runID := strconv.FormatInt(started.UnixNano(), 36)
	fail := func(stage, cause string) {
		slog.Error("dashboard_failed", "operation", "work_dashboard", "stage", stage, "run_id", runID, "elapsed_seconds", time.Since(started).Seconds(), "error_kind", cause)
	}
	root := flag.String("root", ".", "Checkout root")
	web := flag.String("web", ".tools/work-dashboard/public", "Built dashboard assets")
	freshnessConfig := flag.String("freshness", "", "Optional read-only source clocks and existing jobs configuration")
	port := flag.Int("port", 8820, "Loopback port")
	flag.Parse()
	abs, err := filepath.Abs(*root)
	if err != nil {
		fail("arguments", "invalid_root")
		os.Exit(1)
	}
	assets := *web
	if !filepath.IsAbs(assets) {
		assets = filepath.Join(abs, assets)
	}
	if *port < 1024 || *port > 65535 {
		fail("arguments", "invalid_port")
		os.Exit(1)
	}
	if _, err := workdashboard.Load(abs); err != nil {
		fail("startup", "source_unavailable")
		os.Exit(1)
	}
	var freshnessHandler http.Handler
	if *freshnessConfig != "" {
		var config struct {
			Clocks    freshness.Clocks `json:"clocks"`
			Workspace string           `json:"workspace"`
			Owner     string           `json:"owner"`
		}
		file, e := os.Open(*freshnessConfig)
		if e != nil {
			fail("freshness_config", "configuration_unavailable")
			os.Exit(1)
		}
		raw, e := io.ReadAll(io.LimitReader(file, 16385))
		_ = file.Close()
		if e != nil || len(raw) > 16384 || json.Unmarshal(raw, &config) != nil {
			fail("freshness_config", "configuration_invalid")
			os.Exit(1)
		}
		projection := freshness.Store{Clocks: config.Clocks, Jobs: func(context.Context) ([]jobs.State, error) { return jobs.Summaries(config.Workspace, config.Owner) }}
		if _, e := projection.Read(context.Background()); e != nil {
			fail("freshness_source", "source_unavailable")
			os.Exit(1)
		}
		freshnessHandler = projection
	}
	server := &http.Server{Addr: "127.0.0.1:" + strconv.Itoa(*port), Handler: &workdashboard.Server{Root: abs, Web: assets, Freshness: freshnessHandler}, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 10 * time.Second, WriteTimeout: 15 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 8192}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	go func() {
		<-ctx.Done()
		drain, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		_ = server.Shutdown(drain)
	}()
	slog.Info("dashboard_ready", "operation", "work_dashboard", "stage", "listener", "run_id", runID, "elapsed_seconds", time.Since(started).Seconds(), "url", "http://"+server.Addr)
	if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		fail("listener", "listener_failed")
		os.Exit(1)
	}
}
