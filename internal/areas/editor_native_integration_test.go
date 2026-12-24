//go:build integration

package areas

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"runtime"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func runNativeEditor(t *testing.T, v *Validator) {
	t.Helper()
	h := EditorHandler(v)
	post := func(path, body string) (int, EditorResult, string) {
		r := httptest.NewRequest("POST", "/api/v1/area-editor/"+path, strings.NewReader(body))
		r.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		var result EditorResult
		_ = json.Unmarshal(w.Body.Bytes(), &result)
		return w.Code, result, w.Body.String()
	}
	good := `{"name":"Owned area","address":{"formatted":"ಕನ್ನಡ <script>inert</script>"},"attributes":{"null":null,"false":false,"zero":0,"nested":{"__proto__":"inert"}},"geometry":{"type":"Polygon","coordinates":[[[77.60000000000002,12.97000000000003],[77.61,12.97000000000003],[77.61,12.98],[77.60000000000002,12.98],[77.60000000000002,12.97000000000003]]]}}`
	bowtie := `{"name":"Repair me","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[77.6,12.97],[77.61,12.98],[77.6,12.98],[77.61,12.97],[77.6,12.97]]]}}`
	t.Run("EditorCanonicalExportImportPrecisionAndMetadata", func(t *testing.T) {
		status, result, raw := post("validate", good)
		if status != 200 || result.Summary == nil {
			t.Fatal(status, raw)
		}
		exported, _ := json.Marshal(map[string]any{"format": ExportFormat, "crs": "EPSG:4326", "document": result.Document})
		status, imported, raw := post("import", string(exported))
		if status != 200 {
			t.Fatal(status, raw)
		}
		d, e := Decode(bytes.NewReader(imported.Document))
		if e != nil {
			t.Fatal(e)
		}
		again, e := v.Validate(context.Background(), d)
		if e != nil || again.Summary() != *result.Summary {
			t.Fatal("canonical mismatch", e)
		}
		if !bytes.Contains(imported.Document, []byte("77.60000000000002")) || !bytes.Contains(imported.Document, []byte(`"null":null`)) {
			t.Fatal("roundtrip precision/types")
		}
	})
	t.Run("EditorRepairIsDerivativeAndCoverageValidated", func(t *testing.T) {
		status, _, raw := post("validate", bowtie)
		if status != 422 || !strings.Contains(raw, "Self-intersection") {
			t.Fatal(status, raw)
		}
		status, result, raw := post("repair", bowtie)
		if status != 200 || result.Summary == nil || result.Summary.Parts != 2 || result.Summary.Holes != 0 || result.Summary.AreaM2 <= 0 || len(result.InputSHA256) != 64 {
			t.Fatal(status, raw)
		}
		status, again, raw := post("repair", bowtie)
		if status != 200 || !bytes.Equal(result.Geometry, again.Geometry) {
			t.Fatal("unstable repair", raw)
		}
		outside := strings.ReplaceAll(bowtie, "77.6", "80.6")
		status, _, raw = post("repair", outside)
		if status != 422 || !strings.Contains(raw, "OUT_OF_COVERAGE") {
			t.Fatal(status, raw)
		}
		collapsed := strings.ReplaceAll(bowtie, `[77.61,12.98],[77.6,12.98],[77.61,12.97]`, `[77.61,12.97],[77.62,12.97],[77.61,12.97]`)
		status, _, raw = post("repair", collapsed)
		if status != 422 || !strings.Contains(raw, "REPAIR_UNAVAILABLE") {
			t.Fatal(status, raw)
		}
	})
	t.Run("EditorHTTPFailureCancellationAndRecovery", func(t *testing.T) {
		d, e := Decode(strings.NewReader(good))
		if e != nil {
			t.Fatal(e)
		}
		ctx, cancel := context.WithCancel(context.Background())
		cancel()
		if _, e = v.RepairPreview(ctx, d); e == nil {
			t.Fatal("cancelled repair succeeded")
		}
		status, _, raw := post("validate", good)
		if status != 200 {
			t.Fatal(status, raw)
		}
		status, _, raw = post("import", `{"format":"maps-area-v1","crs":"EPSG:3857","document":`+good+`}`)
		if status != 400 || !strings.Contains(raw, "UNSUPPORTED_CRS") {
			t.Fatal(status, raw)
		}
		// Repeated real database validation/repair, cancellation and malformed
		// imports must return every pool lease and leave no idle transaction.
		runtime.GC()
		var before runtime.MemStats
		runtime.ReadMemStats(&before)
		goroutines := runtime.NumGoroutine()
		var samples []map[string]uint64
		for batch := 0; batch < 3; batch++ {
			for i := 0; i < 20; i++ {
				for _, path := range []string{"validate", "repair", "import"} {
					body := good
					if path == "repair" {
						body = bowtie
					}
					if path == "import" {
						body = `{}`
					}
					status, _, raw := post(path, body)
					if path == "import" && status != 400 || path != "import" && status != 200 {
						t.Fatal("repeated request", path, status, raw)
					}
				}
				ctx, cancel := context.WithCancel(context.Background())
				cancel()
				if _, e := v.RepairPreview(ctx, d); e == nil {
					t.Fatal("cancelled repeated repair succeeded")
				}
			}
			var idle int
			if e := v.db.QueryRow(context.Background(), `SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND usename=current_user AND state='idle in transaction'`).Scan(&idle); e != nil || idle != 0 || v.db.Stat().AcquiredConns() != 0 {
				t.Fatal("database lease/transaction leaked", e, idle, v.db.Stat().AcquiredConns())
			}
			runtime.GC()
			var stats runtime.MemStats
			runtime.ReadMemStats(&stats)
			samples = append(samples, map[string]uint64{"heap_alloc": stats.HeapAlloc, "goroutines": uint64(runtime.NumGoroutine()), "acquired_connections": uint64(v.db.Stat().AcquiredConns()), "idle_transactions": uint64(idle)})
		}
		last := samples[len(samples)-1]
		if last["heap_alloc"] > before.HeapAlloc+4*1024*1024 || last["goroutines"] > uint64(goroutines+4) {
			t.Fatal("repeated resource growth", before.HeapAlloc, goroutines, samples)
		}
		metrics := map[string]any{"baseline_heap_alloc": before.HeapAlloc, "baseline_goroutines": goroutines, "batches": samples, "iterations": 60, "http_requests": 180, "cancelled_repairs": 60, "scope": "Bounded synthetic native run; GC-retained Go heap, goroutines, returned pool leases and no idle transactions. Not an indefinite leak or production-capacity guarantee."}
		if raw, e := json.MarshalIndent(metrics, "", "  "); e != nil {
			t.Fatal(e)
		} else if e = os.WriteFile("/results/editor-resources.json", raw, 0600); e != nil {
			t.Fatal(e)
		}
	})
	if t.Failed() || os.Getenv("MAPS_EDITOR_HOLD") == "" {
		return
	}
	var holding, cancelled, credentialLeaks atomic.Int64
	server := &http.Server{Addr: ":8080", ReadHeaderTimeout: 2 * time.Second, ReadTimeout: 4 * time.Second, WriteTimeout: 8 * time.Second, MaxHeaderBytes: 8192}
	server.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/fixture-status" {
			_ = json.NewEncoder(w).Encode(map[string]int64{"holding": holding.Load(), "cancelled": cancelled.Load(), "credential_leaks": credentialLeaks.Load()})
			return
		}
		// Session checks carry the account cookie by design; an editor request never may.
		// Studio opens for a signed-in account only, so the page is given a fixed one. This is not Java
		// authentication, and no editor request carries it: the check below counts any that does.
		if r.URL.Path == "/api/v1/auth/session" {
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]any{"available": true, "authenticated": true, "mfa": true, "subject": "owned-fixture", "csrf": strings.Repeat("a", 43), "expires_at": time.Now().Add(time.Hour).UTC().Format(time.RFC3339)})
			return
		}
		if strings.HasPrefix(r.URL.Path, "/api/v1/area-editor/") && (r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "") {
			credentialLeaks.Add(1)
		}
		if r.Header.Get("X-Owned-Delay") == "cancel" {
			raw, e := io.ReadAll(io.LimitReader(r.Body, RequestBytes+1))
			if e != nil {
				return
			}
			r.Body = io.NopCloser(bytes.NewReader(raw))
			holding.Add(1)
			defer holding.Add(-1)
			timer := time.NewTimer(6 * time.Second)
			defer timer.Stop()
			select {
			case <-r.Context().Done():
				cancelled.Add(1)
				return
			case <-timer.C:
			}
		}
		h.ServeHTTP(w, r)
	})
	done := make(chan error, 1)
	go func() { done <- server.ListenAndServe() }()
	defer server.Close()
	t.Log("editor HTTP fixture ready")
	deadline := time.Now().Add(35 * time.Minute)
	for time.Now().Before(deadline) {
		if _, e := os.Stat("/results/browser.done"); e == nil {
			return
		}
		select {
		case e := <-done:
			t.Fatal(e)
		default:
		}
		time.Sleep(100 * time.Millisecond)
	}
	t.Fatal("bounded browser fixture deadline expired")
}
