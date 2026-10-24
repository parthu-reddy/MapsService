package main

import (
	"context"
	"encoding/json"
	"log/slog"
	"mapsservice.local/maps/internal/mapassets"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func main() {
	raw, e := os.ReadFile(os.Getenv("MAPS_ASSETS_CONFIG"))
	var c mapassets.Config
	if e != nil || json.Unmarshal(raw, &c) != nil {
		slog.Error("invalid assets configuration")
		os.Exit(1)
	}
	h, e := mapassets.New(c)
	if e != nil {
		slog.Error("assets verification failed")
		os.Exit(1)
	}
	addr := os.Getenv("MAPS_LISTEN_ADDR")
	if addr == "" {
		addr = "127.0.0.1:8793"
	}
	srv := &http.Server{Addr: addr, Handler: h, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 10 * time.Second, WriteTimeout: 10 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 16 << 10}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	go func() {
		<-ctx.Done()
		c, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		_ = srv.Shutdown(c)
	}()
	slog.Info("verified map assets ready", "revision", h.Revision())
	if e = srv.ListenAndServe(); e != nil && e != http.ErrServerClosed {
		slog.Error("assets listener failed")
		os.Exit(1)
	}
}
