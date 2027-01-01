// Package server configures the process, lifecycle and domain-neutral probes.
package server

import (
	"context"
	"crypto/rand"
	"crypto/tls"
	"errors"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"sync/atomic"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/readiness"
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
	routing := httpapi.NewControls(policy)
	tiles := httpapi.NewControls(policy)
	search := httpapi.NewControls(policy)
	services := httpapi.NewControls(policy)
	browsing := httpapi.NewControls(policy)
	pins := httpapi.NewControls(policy)
	mux.Handle("/api/", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		admission := controls
		switch {
		case r.URL.Path == "/api/v1/capabilities":
			admission = public
		case strings.HasPrefix(r.URL.Path, "/api/v1/maps-session/"):
			admission = session
		case strings.HasPrefix(r.URL.Path, "/api/v1/routes/"):
			admission = routing
		case strings.HasPrefix(r.URL.Path, "/api/v1/areas/overlay/") || (strings.HasPrefix(r.URL.Path, "/api/v1/resources/") && strings.Contains(r.URL.Path, "/tiles/")):
			admission = tiles
		case r.URL.Path == "/api/v1/search" || r.URL.Path == "/api/v1/reverse" || strings.HasPrefix(r.URL.Path, "/api/v1/search/") || strings.HasPrefix(r.URL.Path, "/api/v1/postal-codes/") || strings.HasPrefix(r.URL.Path, "/api/v1/countries/"):
			admission = search
		case r.URL.Path == "/api/v1/marketplace/map-places":
			// Each move of a map asks for these. They come from memory and never reach the door.
			admission = pins
		case openToAnybody(r.URL.Path):
			admission = browsing
		case strings.HasPrefix(r.URL.Path, "/api/v1/marketplace/") || strings.HasPrefix(r.URL.Path, "/api/v1/chat/"):
			admission = services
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

// openToAnybody names the services paths that need no sign-in and go to the door. A visitor who looks around a lot must not use up what
// signed-in people need for their bookings and chats.
func openToAnybody(path string) bool {
	rest, services := strings.CutPrefix(path, "/api/v1/marketplace/")
	provider, one := strings.CutPrefix(rest, "providers/")
	return services && (rest == "categories" || one && !strings.Contains(provider, "/"))
}
func Run(kind string, domain http.Handler, defaultAddr string) {
	run(kind, domain, defaultAddr, nil, nil, nil)
}

// RunMutualTLS serves the dedicated gateway-only listener. No plaintext listener
// or forwarded certificate substitute is created. Other services retain Run.
// Its readiness is exactly the caller's dependency checks.
func RunMutualTLS(kind string, domain http.Handler, defaultAddr string, transport *tls.Config, background func(context.Context), checks []readiness.Check) {
	if transport == nil || transport.ClientAuth != tls.RequireAndVerifyClientCert || transport.ClientCAs == nil || len(transport.Certificates) == 0 || len(checks) == 0 {
		slog.Error("mutual TLS configuration required")
		os.Exit(1)
	}
	run(kind, domain, defaultAddr, transport, background, checks)
}

func run(kind string, domain http.Handler, defaultAddr string, transport *tls.Config, background func(context.Context), checks []readiness.Check) {
	addr := os.Getenv("MAPS_LISTEN_ADDR")
	if addr == "" {
		addr = defaultAddr
	}
	host, _, err := net.SplitHostPort(addr)
	if err != nil || host == "" {
		slog.Error("invalid listen address")
		os.Exit(1)
	}
	drainWait := 2 * time.Second
	if value := os.Getenv("MAPS_DRAIN_WAIT"); value != "" {
		duration, err := time.ParseDuration(value)
		if err != nil || duration < 0 || duration > 10*time.Second {
			slog.Error("invalid service drain delay", "service", kind, "operation", "service_shutdown", "stage", "configuration", "run_id", rand.Text(), "duration_seconds", 0, "error_kind", "invalid_drain_duration")
			os.Exit(1)
		}
		drainWait = duration
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	// Dependencies remain available during propagation and while serving
	// requests finish. Their cleanup runs after the HTTP server drains.
	workers, stopWorkers := context.WithCancel(context.Background())
	defer stopWorkers()
	if background != nil {
		stopped := make(chan struct{})
		go func() { defer close(stopped); background(workers) }()
		defer func() { stopWorkers(); <-stopped }()
	}
	monitor, cleanup := readiness.Configured(kind)
	if checks != nil {
		cleanup()
		configured, err := readiness.New(checks, time.Second, time.Second, 3*time.Second)
		if err != nil {
			slog.Error("invalid readiness checks", "service", kind)
			os.Exit(1)
		}
		monitor, cleanup = configured, func() {}
	}
	defer cleanup()
	stopped := make(chan struct{})
	go func() { defer close(stopped); monitor.Run(workers) }()
	defer func() { stopWorkers(); <-stopped }()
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
	serve := srv.ListenAndServe
	if transport != nil {
		serve = func() error { return srv.ListenAndServeTLS("", "") }
	}
	if checks != nil {
		// A replica behind DNS discovery is listed as soon as its container runs. Keeping the
		// listener closed until the first passing check makes the gateway's connect fail and move
		// to the next address, so an unready replacement receives no traffic.
		listen := serve
		serve = func() error { return listenWhenReady(ctx, kind, monitor, 100*time.Millisecond, listen) }
	}
	started := time.Now()
	slog.Info("service starting", "service", kind, "address", addr)
	if err := serveWithDrain(ctx, kind, srv, &draining, drainWait, serve); err != nil && !errors.Is(err, http.ErrServerClosed) {
		logStopped(kind, started, err)
		os.Exit(1)
	}
}

// logStopped names why the listener could not open or ended without a signal. The error's own
// text stays out of the log: it holds addresses.
func logStopped(kind string, started time.Time, err error) {
	cause := "serve_error"
	switch {
	case errors.Is(err, syscall.EADDRINUSE):
		cause = "address_in_use"
	case errors.Is(err, syscall.EADDRNOTAVAIL):
		cause = "address_unavailable"
	case errors.Is(err, syscall.EACCES):
		cause = "permission_denied"
	}
	slog.Error("service stopped unexpectedly", "service", kind, "operation", "service_run", "stage", "serve", "run_id", rand.Text(), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}

// listenWhenReady calls listen only once ready reports true. A signal before then returns
// http.ErrServerClosed without ever opening the listener.
func listenWhenReady(ctx context.Context, kind string, ready Readiness, poll time.Duration, listen func() error) error {
	started := time.Now()
	runID := rand.Text()
	if !ready.Ready() {
		slog.Info("service waiting for readiness", "service", kind, "operation", "service_startup", "stage", "readiness_wait", "run_id", runID, "duration_seconds", 0)
		ticker := time.NewTicker(poll)
		defer ticker.Stop()
		for !ready.Ready() {
			select {
			case <-ctx.Done():
				slog.Info("service stopped before readiness", "service", kind, "operation", "service_startup", "stage", "readiness_wait", "run_id", runID, "duration_seconds", time.Since(started).Seconds(), "error_kind", "signalled_before_ready")
				return http.ErrServerClosed
			case <-ticker.C:
			}
		}
	}
	slog.Info("service listening", "service", kind, "operation", "service_startup", "stage", "listen", "run_id", runID, "duration_seconds", time.Since(started).Seconds())
	return listen()
}

// lastRequests is above the longest wait for an answer, 17 s for a file of a chat that has arrived here, and with the pause
// before it below the 25 s that the container gets to stop. A file that still arrives on a slow line can be cut off; the chat
// then offers to send it again.
const lastRequests = 20 * time.Second

func serveWithDrain(ctx context.Context, kind string, srv *http.Server, draining *atomic.Bool, wait time.Duration, serve func() error) error {
	done := make(chan struct{})
	stop := context.AfterFunc(ctx, func() {
		defer close(done)
		started := time.Now()
		runID := rand.Text()
		draining.Store(true)
		slog.Info("service draining", "service", kind, "operation", "service_shutdown", "stage", "propagation", "run_id", runID, "duration_seconds", time.Since(started).Seconds())
		time.Sleep(wait)
		shutdown, cancel := context.WithTimeout(context.Background(), lastRequests)
		defer cancel()
		if err := srv.Shutdown(shutdown); err != nil {
			cause := "shutdown_error"
			if errors.Is(err, context.DeadlineExceeded) {
				cause = "deadline_exceeded"
			}
			slog.Error("shutdown failed", "service", kind, "operation", "service_shutdown", "stage", "shutdown", "run_id", runID, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
			_ = srv.Close()
		}
	})
	err := serve()
	// ListenAndServe returns as soon as Shutdown closes the listener.
	// Wait for the handlers before allowing the caller to close dependencies.
	if !stop() {
		<-done
	}
	return err
}
