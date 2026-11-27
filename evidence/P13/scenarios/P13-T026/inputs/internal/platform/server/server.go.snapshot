// Package server configures the process, lifecycle and domain-neutral probes.
package server

import (
	"context"
	"log/slog"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/readiness"
	"net"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func Handler(kind string, domain http.Handler) http.Handler {
	return HandlerWithReadiness(kind, domain, nil)
}

type Readiness interface{ Ready() bool }

// HandlerWithReadiness accepts only process-owned checks, never request fields.
func HandlerWithReadiness(kind string, domain http.Handler, ready Readiness) http.Handler {
	return HandlerWithTelemetry(kind, domain, ready, httpapi.NewTelemetry(kind, os.Stderr))
}

// HandlerWithTelemetry accepts process-owned sinks; requests cannot select them.
func HandlerWithTelemetry(kind string, domain http.Handler, ready Readiness, telemetry *httpapi.Telemetry) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.Health)
		if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
			return
		}
		httpapi.JSON(w, 200, map[string]string{"service": kind, "status": "live"})
	})
	mux.HandleFunc("/readyz", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.Ready)
		if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
			return
		}
		if ready == nil || !ready.Ready() {
			httpapi.Fail(w, r, 503, "NOT_READY", "Required service dependencies or releases are unavailable.")
			return
		}
		httpapi.JSON(w, 200, map[string]string{"service": kind, "status": "ready"})
	})
	controls := httpapi.NewControls(httpapi.DefaultControlPolicy(""))
	mux.Handle("/api/", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if controls.AdmitNetwork(w, r) {
			domain.ServeHTTP(w, r)
		}
	}))
	// Internal service listener only; the public proxy does not forward /metrics.
	mux.HandleFunc("/metrics", telemetry.MetricsHandler)
	mux.HandleFunc("/", httpapi.NotFound)
	return telemetry.Wrap(mux)
}
func Run(kind string, domain http.Handler, defaultAddr string) {
	addr := os.Getenv("MAPS_LISTEN_ADDR")
	if addr == "" {
		addr = defaultAddr
	}
	host, _, err := net.SplitHostPort(addr)
	if err != nil || host == "" {
		slog.Error("invalid listen address")
		os.Exit(1)
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	monitor, cleanup := readiness.Configured(kind)
	defer cleanup()
	stopped := make(chan struct{})
	go func() { defer close(stopped); monitor.Run(ctx) }()
	defer func() { stop(); <-stopped }()
	srv := &http.Server{Addr: addr, Handler: HandlerWithReadiness(kind, domain, monitor), ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 15 * time.Second, WriteTimeout: 20 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 16 * 1024}
	go func() {
		<-ctx.Done()
		shutdown, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		if err := srv.Shutdown(shutdown); err != nil {
			slog.Error("shutdown failed")
			_ = srv.Close()
		}
	}()
	slog.Info("service starting", "service", kind, "address", addr)
	if err = srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		slog.Error("service stopped unexpectedly", "service", kind)
		os.Exit(1)
	}
}
