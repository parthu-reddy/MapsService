// Read-only acceptance probe for the actual first-party engine admission queue.
package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"sync"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
)

type input struct {
	BuildSHA string               `json:"build_sha256"`
	Graph    string               `json:"graph"`
	Smoke    routinggraph.Profile `json:"smoke"`
	RunID    string               `json:"run_id"`
}

func main() {
	at := time.Now()
	stage := "input"
	var config input
	fail := func(kind string) {
		_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"status": "failed", "operation": "routing_admission_queue", "stage": stage, "run_id": config.RunID, "elapsed_ms": time.Since(at).Seconds() * 1000, "error_kind": kind})
		os.Exit(1)
	}
	raw, err := os.ReadFile("/qa/queue-input.json")
	if err != nil || len(raw) > 65536 || json.Unmarshal(raw, &config) != nil {
		fail("INPUT_UNAVAILABLE")
	}
	verify := func(ctx context.Context) error {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		raw, err := os.ReadFile("/output/build.json")
		if err != nil {
			return routinggraph.ErrUnavailable
		}
		h := sha256.Sum256(raw)
		if hex.EncodeToString(h[:]) != config.BuildSHA {
			return routinggraph.ErrStale
		}
		return nil
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	stage = "native_readiness"
	// Only a readiness canary is exercised. Profile/path source legality remains
	// with the retained independent corpus, not this queue-boundary probe.
	source, err := routinggraph.NewSourceDevelopment(ctx, "http://127.0.0.1:8002", config.Graph, config.Smoke, func(context.Context, string, string) (string, bool) { return "", false }, verify)
	if err != nil {
		fail("NATIVE_READINESS_UNAVAILABLE")
	}
	defer source.Close()
	stage = "concurrent_checks"
	before := source.QueueSnapshot()
	if before.InFlight != 0 || before.PendingChecks != 0 {
		fail("QUEUE_NOT_IDLE")
	}
	const rounds, concurrent = 3, 8
	maximum := before
	durations := []float64{}
	failures := 0
	samples := 0
	for round := 0; round < rounds; round++ {
		start := make(chan struct{})
		results := make(chan struct {
			elapsed float64
			failed  bool
		}, concurrent)
		var workers sync.WaitGroup
		for i := 0; i < concurrent; i++ {
			workers.Add(1)
			go func() {
				defer workers.Done()
				<-start
				at := time.Now()
				err := source.Check(ctx)
				results <- struct {
					elapsed float64
					failed  bool
				}{time.Since(at).Seconds() * 1000, err != nil}
			}()
		}
		done := make(chan struct{})
		go func() { workers.Wait(); close(done) }()
		close(start)
		tick := time.NewTicker(100 * time.Microsecond)
	observe:
		for {
			sample := source.QueueSnapshot()
			samples++
			if sample.Capacity != 1 || sample.InFlight > 1 || sample.PendingChecks < 0 || sample.PendingChecks > concurrent {
				fail("ADMISSION_BOUND_EXCEEDED")
			}
			if sample.InFlight > maximum.InFlight {
				maximum.InFlight = sample.InFlight
			}
			if sample.PendingChecks > maximum.PendingChecks {
				maximum.PendingChecks = sample.PendingChecks
			}
			select {
			case <-done:
				break observe
			case <-tick.C:
			case <-ctx.Done():
				fail("PROBE_TIMEOUT")
			}
		}
		tick.Stop()
		for i := 0; i < concurrent; i++ {
			row := <-results
			durations = append(durations, row.elapsed)
			if row.failed {
				failures++
			}
		}
	}
	after := source.QueueSnapshot()
	if failures != 0 || maximum.InFlight != 1 || maximum.PendingChecks < 1 || after.InFlight != 0 || after.PendingChecks != 0 {
		fail("QUEUE_OR_RECOVERY_ASSERTION")
	}
	_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"status": "passed", "operation": "routing_admission_queue", "stage": "complete", "run_id": config.RunID, "elapsed_ms": time.Since(at).Seconds() * 1000, "error_kind": "none", "rounds": rounds, "concurrent_checks": concurrent, "completed": len(durations), "failures": failures, "before": before, "maximum_observed": maximum, "after": after, "samples": samples, "request_elapsed_ms": durations, "measurement_boundary": "Actual Go routinggraph admission semaphore: one active native slot and waiting readiness requests. Not Valhalla internal stage queues or a capacity rating."})
}
