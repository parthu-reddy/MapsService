// Package server configures the process, lifecycle and domain-neutral probes.
package server

import (
	"context"
	"crypto/tls"
	"log/slog"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/readiness"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"sync/atomic"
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
	return handler(kind, domain, ready, telemetry, 600)
}

// HandlerWithDrain accepts a process drain flag for graceful readiness shutdown.
func HandlerWithDrain(kind string, domain http.Handler, ready Readiness, telemetry *httpapi.Telemetry, network int, draining *atomic.Bool) http.Handler {
	return handlerWithDrain(kind, domain, ready, telemetry, network, draining)
}

func handler(kind string, domain http.Handler, ready Readiness, telemetry *httpapi.Telemetry, network int) http.Handler {
	return handlerWithDrain(kind, domain, ready, telemetry, network, nil)
}

func handlerWithDrain(kind string, domain http.Handler, ready Readiness, telemetry *httpapi.Telemetry, network int, draining *atomic.Bool) http.Handler {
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
		if (draining != nil && draining.Load()) || ready == nil || !ready.Ready() {
			httpapi.Fail(w, r, 503, "NOT_READY", "Required service dependencies or releases are unavailable.")
			return
		}
		httpapi.JSON(w, 200, map[string]string{"service": kind, "status": "ready"})
	})
	policy := httpapi.DefaultControlPolicy("")
	policy.Network = network
	// Separate budgets: behind the gateway every request shares one peer address, so
	// one budget would let public capabilities, heavy routing or search floods starve
	// tile rendering or private session work.
	controls := httpapi.NewControls(policy)
	public := httpapi.NewControls(policy)
	session := httpapi.NewControls(policy)
	routingBucket := httpapi.NewControls(policy)
	tilesBucket := httpapi.NewControls(policy)
	searchBucket := httpapi.NewControls(policy)
	mux.Handle("/api/", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		admission := controls
		switch {
		case r.URL.Path == "/api/v1/capabilities":
			admission = public
		case strings.HasPrefix(r.URL.Path, "/api/v1/maps-session/"):
			admission = session
		case strings.HasPrefix(r.URL.Path, "/api/v1/routes/"):
			admission = routingBucket
		case strings.HasPrefix(r.URL.Path, "/api/v1/areas/overlay/") || (strings.HasPrefix(r.URL.Path, "/api/v1/resources/") && strings.Contains(r.URL.Path, "/tiles/")):
			admission = tilesBucket
		case strings.HasPrefix(r.URL.Path, "/api/v1/search/") || strings.HasPrefix(r.URL.Path, "/api/v1/postal-codes/") || strings.HasPrefix(r.URL.Path, "/api/v1/countries/"):
			admission = searchBucket
		}
		if admission.AdmitNetwork(w, r) {
			domain.ServeHTTP(w, r)
		}
	}))
	// Only the edge owns the optional public terrain handler. It shares the
	// public network budget, while lifecycle/private populations stay independent.
	if kind == "edge" {
		mux.Handle("/terrain/", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if public.AdmitNetwork(w, r) {
				domain.ServeHTTP(w, r)
			}
		}))
	}
	// Internal service listener only; the public proxy does not forward /metrics.
	mux.HandleFunc("/metrics", telemetry.MetricsHandler)
	mux.HandleFunc("/", httpapi.NotFound)
	return telemetry.Wrap(mux)
}
func Run(kind string, domain http.Handler, defaultAddr string) {
	run(kind, domain, defaultAddr, nil, nil)
}

// RunMutualTLS serves the dedicated gateway-only listener. No plaintext listener
// or forwarded certificate substitute is created. Other services retain Run.
func RunMutualTLS(kind string, domain http.Handler, defaultAddr string, transport *tls.Config, background func(context.Context)) {
	if transport == nil || transport.ClientAuth != tls.RequireAndVerifyClientCert || transport.ClientCAs == nil || len(transport.Certificates) == 0 {
		slog.Error("mutual TLS configuration required")
		os.Exit(1)
	}
	run(kind, domain, defaultAddr, transport, background)
}

func run(kind string, domain http.Handler, defaultAddr string, transport *tls.Config, background func(context.Context)) {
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
	if background != nil {
		stopped := make(chan struct{})
		go func() { defer close(stopped); background(ctx) }()
		defer func() { stop(); <-stopped }()
	}
	monitor, cleanup := readiness.Configured(kind)
	defer cleanup()
	stopped := make(chan struct{})
	go func() { defer close(stopped); monitor.Run(ctx) }()
	defer func() { stop(); <-stopped }()
	network := 600
	if transport != nil {
		network = 6000
	}
	var draining atomic.Bool
	srv := &http.Server{Addr: addr, TLSConfig: transport, Handler: handlerWithDrain(kind, domain, monitor, httpapi.NewTelemetry(kind, os.Stderr), network, &draining), ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 15 * time.Second, WriteTimeout: 20 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 16 * 1024}
	if transport != nil {
		srv.ReadHeaderTimeout = 2 * time.Second
		srv.ReadTimeout = 3 * time.Second
		srv.WriteTimeout = 4 * time.Second
	}
	go func() {
		<-ctx.Done()
		draining.Store(true)
		slog.Info("service draining", "service", kind)
		drainWait := 2 * time.Second
		if val := os.Getenv("MAPS_DRAIN_WAIT"); val != "" {
			if d, err := time.ParseDuration(val); err == nil && d >= 0 {
				drainWait = d
			}
		}
		if drainWait > 0 {
			time.Sleep(drainWait)
		}
		shutdown, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		if err := srv.Shutdown(shutdown); err != nil {
			slog.Error("shutdown failed")
			_ = srv.Close()
		}
	}()
	slog.Info("service starting", "service", kind, "address", addr)
	if transport != nil {
		err = srv.ListenAndServeTLS("", "")
	} else {
		err = srv.ListenAndServe()
	}
	if err != nil && err != http.ErrServerClosed {
		slog.Error("service stopped unexpectedly", "service", kind)
		os.Exit(1)
	}
}
