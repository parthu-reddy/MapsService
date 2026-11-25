//go:build integration

package areas

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/http/httputil"
	"net/url"
	"os"
	"runtime"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
)

// This extends the owning native fixture, rather than replacing it with a nil
// repository. Compressed request bodies are unsupported (product decision, 25
// November 2026): a small body that would expand past the limit is refused 415
// from its header, before decoding, identity or SQL work.
func testCompressedNative(t *testing.T, ctx context.Context, admin *pgx.Conn, pool, validation *pgxpool.Pool, repo Repository) {
	t.Helper()
	state := func() map[string]string {
		t.Helper()
		out := map[string]string{}
		for _, table := range []string{"resource_authorities", "area_records", "area_revisions", "permission_events", "mutation_outbox", "mutation_receipts"} {
			var digest string
			query := fmt.Sprintf(`SELECT md5(coalesce(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text,'[]')) FROM spatial.%s t`, table)
			if err := admin.QueryRow(ctx, query).Scan(&digest); err != nil {
				t.Fatal(err)
			}
			out[table] = digest
		}
		return out
	}
	before := state()
	acquires := pool.Stat().AcquireCount() + validation.Stat().AcquireCount()
	var compressed bytes.Buffer
	z := gzip.NewWriter(&compressed)
	if _, err := io.Copy(z, strings.NewReader(strings.Repeat(" ", RequestBytes+1))); err != nil {
		t.Fatal(err)
	}
	if err := z.Close(); err != nil {
		t.Fatal(err)
	}
	if compressed.Len()*100 >= RequestBytes {
		t.Fatal("fixture must expand at least one hundred fold", compressed.Len())
	}
	policy := httpapi.DefaultControlPolicy("")
	policy.BodyBytes = RequestBytes
	logs, err := os.Create("/results/compressed-telemetry.jsonl")
	if err != nil {
		t.Fatal(err)
	}
	defer logs.Close()
	var identityCalls atomic.Int32
	resolve := func(*http.Request) access.Identity { identityCalls.Add(1); return nil }
	mux := http.NewServeMux()
	mux.Handle("/api/v1/area-editor/", EditorHandler(repo.Validator))
	mux.Handle("/api/v1/areas/", ReplacementHandler(repo, resolve))
	// Each service adapter requires the existing shared controls. The ingress
	// fixture forwards real bytes; it does not implement an alternative gateway.
	direct := httptest.NewTLSServer(server.HandlerWithTelemetry("spatial", httpapi.NewControls(policy).Wrap(mux), nil, httpapi.NewTelemetry("spatial", logs)))
	defer direct.Close()
	target, _ := url.Parse(direct.URL)
	proxy := httputil.NewSingleHostReverseProxy(target)
	proxy.Transport = direct.Client().Transport
	ingress := httptest.NewTLSServer(proxy)
	defer ingress.Close()
	rows := []map[string]any{}
	var warm, final runtime.MemStats
	for round := 0; round < 3; round++ {
		for _, endpoint := range []struct {
			name string
			host *httptest.Server
		}{{"direct", direct}, {"ingress", ingress}} {
			for _, path := range []string{"/api/v1/area-editor/validate", "/api/v1/area-editor/repair", "/api/v1/area-editor/import", "/api/v1/areas/00000000-0000-4000-8000-000000000001"} {
				for _, chunked := range []bool{false, true} {
					var body io.Reader = bytes.NewReader(compressed.Bytes())
					if chunked {
						body = struct{ io.Reader }{body}
					}
					method := "POST"
					if strings.Contains(path, "/areas/") {
						method = "PATCH"
					}
					r, err := http.NewRequestWithContext(ctx, method, endpoint.host.URL+path, body)
					if err != nil {
						t.Fatal(err)
					}
					r.Header.Set("Content-Type", "application/json")
					r.Header.Set("Content-Encoding", "gzip")
					started := time.Now()
					response, err := endpoint.host.Client().Do(r)
					if err != nil {
						t.Fatal(err)
					}
					var envelope struct {
						Error struct{ Code, RequestID string } `json:"error"`
					}
					raw, err := io.ReadAll(io.LimitReader(response.Body, 4097))
					response.Body.Close()
					if err != nil || json.Unmarshal(raw, &envelope) != nil || response.StatusCode != 415 || envelope.Error.Code != "UNSUPPORTED_MEDIA_TYPE" {
						t.Fatalf("bounded refusal %d %s", response.StatusCode, raw)
					}
					var decoded struct {
						Error struct {
							RequestID string `json:"request_id"`
						} `json:"error"`
					}
					if json.Unmarshal(raw, &decoded) != nil || len(decoded.Error.RequestID) != 32 || decoded.Error.RequestID != response.Header.Get("X-Request-ID") {
						t.Fatal("uncorrelated refusal")
					}
					rows = append(rows, map[string]any{"round": round, "path": path, "transport": endpoint.name, "chunked": chunked, "status": response.StatusCode, "request_id": decoded.Error.RequestID, "elapsed_ms": time.Since(started).Milliseconds()})
				}
			}
		}
		runtime.GC()
		if round == 0 {
			runtime.ReadMemStats(&warm)
		}
	}
	runtime.GC()
	runtime.ReadMemStats(&final)
	if final.HeapAlloc > warm.HeapAlloc+(32<<20) {
		t.Fatal("retained heap outside warmed 32 MiB envelope")
	}
	after := state()
	for table, digest := range before {
		if after[table] != digest {
			t.Fatal("persisted state changed", table)
		}
	}
	if identityCalls.Load() != 0 || acquires != pool.Stat().AcquireCount()+validation.Stat().AcquireCount() {
		t.Fatal("compressed input reached identity or native SQL")
	}
	ingress.Close()
	direct.Close()
	logBytes, err := os.ReadFile(logs.Name())
	if err != nil {
		t.Fatal(err)
	}
	if bytes.Contains(logBytes, []byte("Content-Encoding")) || bytes.Contains(logBytes, []byte("00000000-0000")) {
		t.Fatal("request metadata in ordinary logs")
	}
	payload := map[string]any{"observations": rows, "state_before": before, "state_after": after, "compressed_bytes": compressed.Len(), "expanded_bytes": RequestBytes + 1, "limit_bytes": RequestBytes, "refusal": "415 UNSUPPORTED_MEDIA_TYPE", "identity_calls": identityCalls.Load(), "sql_acquires_delta": 0, "warmed_heap_bytes": warm.HeapAlloc, "final_heap_bytes": final.HeapAlloc, "retained_heap_bound_bytes": 32 << 20, "scope": "Actual Go service admission and forwarding ingress; Java ingress remains separately unverified."}
	raw, err := json.MarshalIndent(payload, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile("/results/compressed-ingress.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
}
