package main

import (
	"context"
	"encoding/json"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/publicmaps"
)

func main() {
	raw, err := os.ReadFile(os.Getenv("MAPS_PUBLIC_CONFIG"))
	var config publicmaps.Config
	if err != nil || json.Unmarshal(raw, &config) != nil {
		slog.Error("invalid public maps configuration")
		os.Exit(1)
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	load, cancel := context.WithTimeout(ctx, 30*time.Second)
	h, err := publicmaps.New(load, config)
	cancel()
	if err != nil {
		slog.Error("public snapshot unavailable; refusing startup")
		os.Exit(1)
	}
	addr := os.Getenv("MAPS_LISTEN_ADDR")
	if addr == "" {
		addr = "127.0.0.1:8792"
	}
	srv := &http.Server{Addr: addr, Handler: h, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 10 * time.Second, WriteTimeout: 10 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 16 << 10}
	go func() {
		<-ctx.Done()
		c, done := context.WithTimeout(context.Background(), 5*time.Second)
		defer done()
		_ = srv.Shutdown(c)
	}()
	slog.Info("verified public snapshot ready", "revision", h.Revision())
	if err = srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		slog.Error("public maps listener failed")
		os.Exit(1)
	}
}
