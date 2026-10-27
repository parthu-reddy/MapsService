//go:build integration

package discovery

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"sort"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/server"
)

func nativeMixedLoad(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, service Service) {
	t.Helper()
	endpoint := httptest.NewTLSServer(server.Handler("spatial", Handler(service)))
	defer endpoint.Close()
	type observation struct {
		Class     string  `json:"class"`
		Status    int     `json:"status"`
		Elapsed   float64 `json:"elapsed_ms"`
		Cause     string  `json:"cause,omitempty"`
		RequestID string  `json:"request_id,omitempty"`
	}
	rows := []observation{}
	fetch := func(parent context.Context, class, path string) observation {
		began := time.Now()
		request, _ := http.NewRequestWithContext(parent, "GET", endpoint.URL+path, nil)
		response, err := endpoint.Client().Do(request)
		row := observation{Class: class, Elapsed: float64(time.Since(began).Microseconds()) / 1000}
		if err != nil {
			row.Cause = "client_cancelled_or_transport"
			return row
		}
		defer response.Body.Close()
		row.RequestID = response.Header.Get("X-Request-ID")
		if len(row.RequestID) != 32 {
			row.Cause = "missing_correlation"
		}
		_, err = io.Copy(io.Discard, io.LimitReader(response.Body, ResponseBytes+1))
		row.Status = response.StatusCode
		row.Elapsed = float64(time.Since(began).Microseconds()) / 1000
		if err != nil {
			row.Cause = "response_read"
		}
		return row
	}
	for n := 0; n < 5; n++ {
		for _, test := range []struct{ class, path string }{
			{"dense", "/api/v1/pois?category=amenity:cafe&bbox=77.59,12.97,77.62,13&limit=1"},
			{"empty", "/api/v1/search?q=NoSuchOwnedCanaryZZZ"},
			{"typo", "/api/v1/search?q=Meridan%20Test%20Cafe"},
			{"reverse", "/api/v1/reverse?lon=77.6&lat=12.98"},
			{"nearby", "/api/v1/pois?category=amenity:cafe&lon=77.6&lat=12.98&radius_m=1000&limit=1"},
		} {
			row := fetch(ctx, test.class, test.path)
			rows = append(rows, row)
			if row.Status != 200 || row.Cause != "" || row.Elapsed > 8000 {
				t.Fatal("mixed query failed", row)
			}
		}
	}
	large := fetch(ctx, "large_bbox", "/api/v1/pois?category=amenity:cafe&bbox=0,0,50,50")
	rows = append(rows, large)
	if large.Status != 422 {
		t.Fatal("large bbox quota", large)
	}
	lock, err := admin.Begin(ctx)
	if err != nil {
		t.Fatal(err)
	}
	defer lock.Rollback(ctx)
	if _, err := lock.Exec(ctx, `LOCK spatial.discovery_features IN ACCESS EXCLUSIVE MODE`); err != nil {
		t.Fatal(err)
	}
	held, cancel := context.WithCancel(ctx)
	defer cancel()
	finished := make(chan observation, 8)
	for i := 0; i < 8; i++ {
		go func() { finished <- fetch(held, "overload", "/api/v1/features/osm:node:101") }()
	}
	deadline := time.Now().Add(2 * time.Second)
	for pool.Stat().AcquiredConns() != 2 && time.Now().Before(deadline) {
		time.Sleep(time.Millisecond)
	}
	if pool.Stat().AcquiredConns() != 2 {
		t.Fatal("actual SQL load barrier not reached")
	}
	select {
	case row := <-finished:
		if row.Status != 429 {
			t.Fatal("expected explicitbusy before cancellation", row)
		}
		rows = append(rows, row)
	case <-time.After(2 * time.Second):
		t.Fatal("overload quota did not reject")
	}
	if os.Getenv("MAPS_DISCOVERY_PUBLIC_CANARY") == "owned" {
		if err := os.WriteFile("/results/search-heavy.request", []byte("actual owned search SQL pressure"), 0600); err != nil {
			t.Fatal(err)
		}
		deadline = time.Now().Add(5 * time.Second)
		for {
			if raw, err := os.ReadFile("/results/search-heavy.done"); err == nil {
				if string(raw) != "passed" {
					t.Fatal("public isolation canary failed")
				}
				break
			}
			if time.Now().After(deadline) {
				t.Fatal("public canary deadline")
			}
			time.Sleep(10 * time.Millisecond)
		}
	}
	cancel()
	rejected, cancelled := 1, 0
	for i := 0; i < 7; i++ {
		select {
		case row := <-finished:
			rows = append(rows, row)
			if row.Status == 429 {
				rejected++
			}
			if row.Status == 0 {
				cancelled++
			}
		case <-time.After(2 * time.Second):
			t.Fatal("cancelled discovery arrival remained pending")
		}
	}
	_ = lock.Rollback(ctx)
	if rejected < 1 || cancelled < 1 {
		t.Fatal("overload did not distinguish429/cancel", rows)
	}
	deadline = time.Now().Add(2 * time.Second)
	for pool.Stat().AcquiredConns() != 0 && time.Now().Before(deadline) {
		time.Sleep(time.Millisecond)
	}
	recovery := fetch(ctx, "recovery", "/api/v1/features/osm:node:101")
	rows = append(rows, recovery)
	if recovery.Status != 200 || pool.Stat().AcquiredConns() != 0 || pool.Stat().TotalConns() > 2 {
		t.Fatal("search capacity not recovered", recovery, pool.Stat())
	}
	distributions := map[string]any{}
	for _, class := range []string{"dense", "empty", "typo", "reverse", "nearby"} {
		values := []float64{}
		statuses := map[int]int{}
		for _, row := range rows {
			if row.Class == class {
				values = append(values, row.Elapsed)
				statuses[row.Status]++
			}
		}
		sort.Float64s(values)
		distributions[class] = map[string]any{"count": len(values), "p50_ms": values[2], "p95_ms": values[4], "max_ms": values[4], "statuses": statuses, "local_deadline_ms": 8000}
	}
	memory, _ := os.ReadFile("/sys/fs/cgroup/memory.peak")
	raw, _ := json.MarshalIndent(map[string]any{"observations": rows, "distributions": distributions, "overload429": rejected, "cancelled_arrivals": cancelled, "pool_max": pool.Stat().MaxConns(), "pool_total_after": pool.Stat().TotalConns(), "pool_acquired_after": pool.Stat().AcquiredConns(), "memory_peak_cgroup_bytes": string(memory), "scope": "five samples per local authored-fixture class; handler4/DB2; whole native fixture CPU1/2GiB. No productionratedcapacity or source admission."}, "", "  ")
	if err := os.WriteFile("/results/mixed-load.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
	t.Log(fmt.Sprintf("Actualmixedload25queries/5classes; overload429=%d cancelled=%d; SQLpool2 recovers; currentworkerCPU/memorycaps retained", rejected, cancelled))
}
