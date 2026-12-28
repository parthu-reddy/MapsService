package identity

import (
	"bytes"
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"net/http/httptest"
	"regexp"
	"strings"
	"testing"
	"time"
)

func identityRecords(t *testing.T, raw string) []map[string]any {
	t.Helper()
	records := []map[string]any{}
	for _, line := range strings.Split(strings.TrimSpace(raw), "\n") {
		var record map[string]any
		if json.Unmarshal([]byte(line), &record) != nil {
			t.Fatal("diagnostic is not structured JSON")
		}
		if record["event"] != "maps_identity" {
			continue
		}
		for _, key := range []string{"operation", "stage", "cause", "request_id", "elapsed_ms"} {
			if _, ok := record[key]; !ok {
				t.Fatal("required diagnostic field missing", key)
			}
		}
		id, ok := record["request_id"].(string)
		if !ok || !regexp.MustCompile(`^[0-9a-f]{32}$`).MatchString(id) {
			t.Fatal("missing generated diagnostic correlation")
		}
		if record["elapsed_ms"].(float64) < 0 {
			t.Fatal("negative elapsed time")
		}
		records = append(records, record)
	}
	return records
}
func hasIdentityRecord(records []map[string]any, operation, stage, cause string) bool {
	for _, r := range records {
		if r["operation"] == operation && r["stage"] == stage && r["cause"] == cause {
			return true
		}
	}
	return false
}
func TestJavaDiagnosticsCarryServerCorrelationAndExcludePrivateValues(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	seen := make(chan string, 1)
	f.handle = func(_ http.ResponseWriter, r *http.Request, _ map[string]any) bool {
		seen <- r.Header.Get("X-Request-ID")
		return false
	}
	var sink bytes.Buffer
	handler := httpapi.NewTelemetry("edge", &sink).Wrap(a.Guard(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(204) })))
	request := peerRequest(f, a, "GET", "/api/v1/resources", cookie)
	request.Header.Set("X-Request-ID", "browser-chosen-private-canary")
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, request)
	if response.Code != 204 {
		t.Fatal("guard fixture failed")
	}
	id := response.Header().Get("X-Request-ID")
	if forwarded := <-seen; forwarded != id || forwarded == "" {
		t.Fatal("server correlation did not reach Java")
	}
	records := identityRecords(t, sink.String())
	for _, expected := range [][3]string{{"validate", "response", "completed"}, {"resolve", "actor_admission", "completed"}, {"domain", "request", "completed"}} {
		if !hasIdentityRecord(records, expected[0], expected[1], expected[2]) {
			t.Fatal("missing operation diagnostic", expected)
		}
	}
	for _, record := range records {
		if record["request_id"] != id {
			t.Fatal("request stages lost correlation")
		}
	}
	for _, private := range []string{state.Credential, state.Subject, state.SessionID, state.CSRF, cookie, "browser-chosen-private-canary"} {
		if strings.Contains(sink.String(), private) {
			t.Fatal("private value entered diagnostics")
		}
	}
	sink.Reset()
	store.unavailable = true
	response = httptest.NewRecorder()
	handler.ServeHTTP(response, peerRequest(f, a, "GET", "/api/v1/resources", cookie))
	if response.Code != 503 || !hasIdentityRecord(identityRecords(t, sink.String()), "resolve", "relay_load", "dependency_unavailable") {
		t.Fatal("store failure lost its stage")
	}

	sink.Reset()
	store.unavailable = false
	f.handle = func(_ http.ResponseWriter, r *http.Request, _ map[string]any) bool {
		<-r.Context().Done()
		return true
	}
	f.client.http.Timeout = 50 * time.Millisecond
	response = httptest.NewRecorder()
	handler.ServeHTTP(response, peerRequest(f, a, "GET", "/api/v1/resources", cookie))
	if response.Code != 503 || !strings.Contains(response.Body.String(), `"code":"AUTHORITY_UNAVAILABLE"`) {
		t.Fatal("timeout did not preserve the fail-closed response")
	}
	records = identityRecords(t, sink.String())
	if !hasIdentityRecord(records, "validate", "transport", "deadline_exceeded") {
		t.Fatal("Java transport deadline was indistinguishable from other dependency failures")
	}
	for _, record := range records {
		if record["request_id"] != response.Header().Get("X-Request-ID") {
			t.Fatal("timeout lost the request correlation")
		}
	}
	if strings.Contains(sink.String(), state.Credential) || strings.Contains(sink.String(), cookie) {
		t.Fatal("timeout diagnostic leaked a credential")
	}
}
func TestJavaReconcilerReportsFailureAndRecoveryWithoutClaimingRevocation(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	state.PendingLogout = true
	store.rows[digest.Hex(cookie)] = state
	var sink bytes.Buffer
	handler := httpapi.NewTelemetry("edge", &sink).Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { a.reconcile(r.Context()); w.WriteHeader(204) }))
	f.unavailable.Store(true)
	handler.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "http://internal/", nil))
	if store.rows[digest.Hex(cookie)].UpstreamRevoked {
		t.Fatal("failed revoke reported success")
	}
	if !hasIdentityRecord(identityRecords(t, sink.String()), "reconcile", "reconcile_logout", "dependency_unavailable") {
		t.Fatal("reconciler failure was silent")
	}
	sink.Reset()
	f.unavailable.Store(false)
	handler.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "http://internal/", nil))
	if !store.rows[digest.Hex(cookie)].UpstreamRevoked || !hasIdentityRecord(identityRecords(t, sink.String()), "logout", "relay_confirm", "completed") {
		t.Fatal("recovery confirmation missing")
	}
	sink.Reset()
	store.unavailable = true
	handler.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "http://internal/", nil))
	if !hasIdentityRecord(identityRecords(t, sink.String()), "reconcile", "pending_select", "dependency_unavailable") {
		t.Fatal("pending-store failure was silent")
	}
}
func TestJavaDomainOperationHasAnIndependentBudgetAndKeepsCancellation(t *testing.T) {
	f, a, _, cookie, _ := adapterFixture(t)
	if f.client.http.Timeout != 2*time.Second {
		t.Fatal("Java cutoff changed")
	}
	handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		select {
		case <-time.After(2100 * time.Millisecond):
			w.WriteHeader(204)
		case <-r.Context().Done():
			w.WriteHeader(408)
		}
	}))
	before := f.calls.Load()
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, peerRequest(f, a, "GET", "/api/v1/resources", cookie))
	if response.Code != 204 || f.calls.Load() != before+1 {
		t.Fatal("Java deadline consumed domain budget")
	}
	parent, cancel := context.WithTimeout(context.Background(), 100*time.Millisecond)
	defer cancel()
	request := peerRequest(f, a, "GET", "/api/v1/resources", cookie).WithContext(parent)
	response = httptest.NewRecorder()
	started := time.Now()
	handler.ServeHTTP(response, request)
	if response.Code != 408 || time.Since(started) > 500*time.Millisecond {
		t.Fatal("caller cancellation lost")
	}
}
