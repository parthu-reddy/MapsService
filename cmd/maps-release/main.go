package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/releasestartup"
)

func main() {
	os.Exit(run())
}

func run() int {
	logger := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	run := hex.EncodeToString(entropy[:])
	c, err := releasestartup.Load(os.Getenv("MAPS_RELEASE_CONFIG"))
	if err != nil {
		logger.Error("public_startup_failed", "operation", "public_startup", "stage", "configuration", "run_id", run, "duration_seconds", time.Since(started).Seconds(), "error_kind", "configuration_invalid")
		return 1
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	host, err := releasestartup.Start(ctx, c)
	if err != nil {
		return 1
	}
	server := &http.Server{Addr: c.Listen, Handler: host, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 15 * time.Second, WriteTimeout: 25 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 16 << 10}
	drained := make(chan struct{})
	go func() {
		defer close(drained)
		<-ctx.Done()
		drain, cancel := context.WithTimeout(context.Background(), 25*time.Second)
		defer cancel()
		if server.Shutdown(drain) != nil {
			_ = server.Close()
		}
	}()
	err = server.ListenAndServe()
	stop()
	<-drained
	closeErr := host.Close()
	if err != nil && err != http.ErrServerClosed {
		logger.Error("public_startup_failed", "operation", "public_startup", "stage", "listener", "run_id", run, "duration_seconds", time.Since(started).Seconds(), "error_kind", "listener_unavailable")
		return 1
	}
	if closeErr != nil {
		return 1
	}
	return 0
}
