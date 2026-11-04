// maps-relay-keys performs one explicit bounded encryption-only migration batch.
// It cannot mint identities, extend sessions, change grants or approve retirement.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"os"
	"os/signal"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/identity"
)

func main() { os.Exit(run()) }
func run() int {
	started := time.Now()
	var random [16]byte
	_, _ = rand.Read(random[:])
	runID := hex.EncodeToString(random[:])
	stage := "configuration"
	emit := func(code string, result identity.RelayRewrapResult) {
		_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"operation": "identity_relay_rewrap", "stage": stage, "code": code, "run_id": runID, "elapsed_ms": time.Since(started).Milliseconds(), "rewrapped": result.Rewrapped, "remaining": result.Remaining, "retirement_requires_drained_old_writers": true, "production_ready": false})
	}
	flags := flag.NewFlagSet("maps-relay-keys", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	path := flags.String("config", "", "protected Maps Java adapter configuration")
	limit := flags.Int("batch-size", 16, "maximum rows in this one batch (1-32)")
	if flags.Parse(os.Args[1:]) != nil || flags.NArg() != 0 || *path == "" || *limit < 1 || *limit > 32 {
		emit("INVALID_CONFIG", identity.RelayRewrapResult{})
		return 2
	}
	config, err := identity.LoadJavaConfig(*path)
	if err != nil || config.RelayKeyringFile == "" {
		emit("INVALID_CONFIG", identity.RelayRewrapResult{})
		return 2
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	stage = "connect"
	adapter, err := identity.NewJavaAdapter(ctx, config)
	if err != nil {
		emit("UNAVAILABLE", identity.RelayRewrapResult{})
		return 1
	}
	defer adapter.Close()
	stage = "rewrap"
	work, finish := context.WithTimeout(ctx, 2*time.Second)
	defer finish()
	result, err := adapter.RewrapRelays(work, *limit)
	if err != nil {
		emit("UNAVAILABLE", identity.RelayRewrapResult{})
		return 1
	}
	stage = "complete"
	emit("COMPLETED", result)
	return 0
}
