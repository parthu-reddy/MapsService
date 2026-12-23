package httpapi_test

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgconn"

	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/spatial"
)

var telemetryCanaries = []string{"synthetic-token-telemetry-9271", "41 Synthetic Private Street", "77.1234567", "12.7654321", "private_metadata_key_9271", "private_metadata_value_9271"}

func noPrivateTelemetry(t *testing.T, output string) {
	t.Helper()
	for _, canary := range telemetryCanaries {
		if strings.Contains(output, canary) || strings.Contains(output, strings.ReplaceAll(canary, " ", "%20")) || strings.Contains(output, strings.ReplaceAll(canary, " ", "+")) {
			t.Fatal("Private canary leaked into telemetry")
		}
	}
}

func TestTelemetryNativeHTTPPrivacy(t *testing.T) {
	var logs bytes.Buffer
	telemetry := httpapi.NewTelemetry("edge", &logs)
	mux := http.NewServeMux()
	mux.Handle("/api/v1/routes/", routing.Handler())
	// Exercise the response/telemetry boundary for an existing fixed domain
	// classification. Actual native slot contention belongs to the routing suite.
	mux.HandleFunc("/api/v1/routes/fixture-busy", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CalculateRoute)
		httpapi.Fail(w, r, http.StatusTooManyRequests, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
	})
	mux.Handle("/api/v1/postal-codes/", spatial.Handler())
	mux.Handle("/api/v1/countries/", spatial.Handler())
	mux.Handle("/", edge.Handler())
	srv := httptest.NewServer(server.HandlerWithTelemetry("edge", mux, nil, telemetry))
	defer srv.Close()
	valid := `{"locations":[{"lon":77.1234567,"lat":12.7654321},{"lon":77.2,"lat":12.8}],"profile":"car"}`
	private := `{"address":"41 Synthetic Private Street","private_metadata_key_9271":"private_metadata_value_9271"}`
	cases := []struct {
		method, path, body, media, operation, code string
		status                                     int
	}{
		{"GET", "/healthz", private, "application/json", "health", "OK", 200},
		{"GET", "/api/v1/capabilities", private, "application/json", "capabilities", "OK", 200},
		{"GET", "/readyz", "", "", "ready", "NOT_READY", 503},
		{"GET", "/api/v1/postal-codes/at-point?lon=77.1234567&lat=12.7654321", "", "", "postal_point", "DATA_RELEASE_UNAVAILABLE", 503},
		{"GET", "/api/v1/countries/IN/postal-codes/123456", "", "", "postal_lookup", "DATA_RELEASE_UNAVAILABLE", 503},
		{"GET", "/api/v1/countries/IN/postal-codes/123456/geometry", "", "", "postal_geometry", "DATA_RELEASE_UNAVAILABLE", 503},
		{"GET", "/api/v1/countries/IN/postal-codes/123456/neighbors", "", "", "postal_neighbors", "DATA_RELEASE_UNAVAILABLE", 503},
		{"GET", "/api/v1/postal-codes/at-point?lon=77.1234567&lat=12.7654321&private_metadata_key_9271=private_metadata_value_9271", "", "", "postal_point", "MALFORMED_REQUEST", 400},
		{"POST", "/api/v1/routes/calculate", valid, "application/json", "calculate_route", "GRAPH_UNAVAILABLE", 503},
		{"POST", "/api/v1/routes/fixture-busy", valid, "application/json", "calculate_route", "ROUTING_BUSY", 429},
		{"POST", "/api/v1/routes/calculate", private, "application/json", "calculate_route", "MALFORMED_REQUEST", 400},
		{"POST", "/api/v1/routes/calculate", private[:len(private)-1], "application/json", "calculate_route", "MALFORMED_REQUEST", 400},
		{"POST", "/api/v1/routes/calculate", private, "text/plain", "calculate_route", "UNSUPPORTED_MEDIA_TYPE", 415},
		{"POST", "/api/v1/routes/calculate", private + strings.Repeat(" ", 4097), "application/json", "calculate_route", "PAYLOAD_TOO_LARGE", 413},
		{"POST", "/api/v1/routes/calculate", strings.Replace(valid, "77.1234567", "1e309", 1), "application/json", "calculate_route", "UNSAFE_NUMBER", 422},
		{"GET", "/api/v1/routes/calculate", "", "", "calculate_route", "METHOD_NOT_ALLOWED", 405},
		{"SYNTHETIC-TOKEN-9271", "/synthetic-token-telemetry-9271/41%20Synthetic%20Private%20Street", private, "application/json", "unmatched", "NOT_FOUND", 404},
		{"GET", "/healthz?private_metadata_key_9271=%ZZ", "", "", "health", "MALFORMED_REQUEST", 400},
		{"POST", "/metrics", private, "application/json", "metrics", "METHOD_NOT_ALLOWED", 405},
		{"GET", "/metrics?private_metadata_key_9271=private_metadata_value_9271", "", "", "metrics", "MALFORMED_REQUEST", 400},
	}
	ids := map[string]bool{}
	var observations []map[string]any
	for _, fixture := range cases {
		req, err := http.NewRequest(fixture.method, srv.URL+fixture.path, strings.NewReader(fixture.body))
		if err != nil {
			t.Fatal(err)
		}
		req.Header.Set("Content-Type", fixture.media)
		req.Header.Set("Authorization", "Bearer "+telemetryCanaries[0])
		req.Header.Set("Cookie", "private="+telemetryCanaries[4])
		req.Header.Set("X-Request-ID", telemetryCanaries[0])
		req.Header.Set("Traceparent", "00-11111111111111111111111111111111-2222222222222222-01")
		req.Header.Set("Baggage", telemetryCanaries[4]+"="+telemetryCanaries[5])
		req.Header.Set("X-Forwarded-For", telemetryCanaries[2])
		req.Header.Set("X-Forwarded-Host", telemetryCanaries[0]+".invalid")
		response, err := srv.Client().Do(req)
		if err != nil {
			t.Fatal(err)
		}
		raw, err := io.ReadAll(response.Body)
		response.Body.Close()
		if err != nil || response.StatusCode != fixture.status {
			t.Fatal("Unexpected fixture outcome")
		}
		id := response.Header.Get("X-Request-ID")
		if !regexp.MustCompile(`^[0-9a-f]{32}$`).MatchString(id) || ids[id] || id == "11111111111111111111111111111111" {
			t.Fatal("Untrusted/repeated correlation ID")
		}
		ids[id] = true
		if fixture.code != "OK" {
			var envelope httpapi.ErrorEnvelope
			if json.Unmarshal(raw, &envelope) != nil || envelope.Error.Code != fixture.code || envelope.Error.RequestID != id {
				t.Fatal("Error envelope lost safe code/correlation")
			}
		}
		observations = append(observations, map[string]any{"request_id": id, "operation": fixture.operation, "code": fixture.code, "status": fixture.status})
	}
	metrics := telemetry.MetricsText()
	noPrivateTelemetry(t, logs.String()+metrics)
	lines := strings.Split(strings.TrimSpace(logs.String()), "\n")
	if len(lines) != 2*len(cases) {
		t.Fatal("Missing/duplicate completion or trace record")
	}
	for i, observation := range observations {
		var request, span map[string]any
		if json.Unmarshal([]byte(lines[i*2]), &request) != nil || json.Unmarshal([]byte(lines[i*2+1]), &span) != nil {
			t.Fatal("Non-structured telemetry")
		}
		for _, record := range []map[string]any{request, span} {
			fields := []string{"time", "level", "msg", "service", "operation", "method", "status", "code", "request_id", "trace_id", "event", "span_id", "duration_seconds"}
			if record["event"] == "span" {
				fields = append(fields, "parent_span_id")
			}
			if len(record) != len(fields) {
				t.Fatal("Telemetry field allowlist changed")
			}
			for _, field := range fields {
				if _, exists := record[field]; !exists {
					t.Fatal("Required telemetry field missing")
				}
			}
			if record["operation"] != observation["operation"] || record["code"] != observation["code"] || record["status"] != float64(observation["status"].(int)) || record["request_id"] != observation["request_id"] || record["trace_id"] != observation["request_id"] || record["duration_seconds"].(float64) < 0 {
				t.Fatal("Telemetry lost expected status/operation/correlation")
			}
		}
		if request["event"] != "request" || span["event"] != "span" || span["parent_span_id"] != request["span_id"] || span["span_id"] == request["span_id"] || !regexp.MustCompile(`^[0-9a-f]{16}$`).MatchString(span["span_id"].(string)) {
			t.Fatal("Handler trace is not a child of the request span")
		}
		if strings.Contains(metrics, observation["request_id"].(string)) {
			t.Fatal("Request ID entered metric labels")
		}
	}
	// Inspect the real internal exporter after the fixed requests above.
	response, err := srv.Client().Get(srv.URL + "/metrics")
	if err != nil {
		t.Fatal(err)
	}
	exported, err := io.ReadAll(response.Body)
	response.Body.Close()
	if err != nil || response.StatusCode != 200 || !strings.HasPrefix(response.Header.Get("Content-Type"), "text/plain;") || !bytes.Equal(exported, []byte(metrics)) {
		t.Fatal("Internal metrics export differs from aggregate counters")
	}
	if dir := os.Getenv("MAPS_TELEMETRY_EVIDENCE"); dir != "" {
		for name, data := range map[string][]byte{"native-telemetry.jsonl": []byte(logs.String()), "native-metrics.txt": exported} {
			if err := os.WriteFile(filepath.Join(dir, name), data, 0600); err != nil {
				t.Fatal(err)
			}
		}
		raw, _ := json.MarshalIndent(observations, "", "  ")
		if err := os.WriteFile(filepath.Join(dir, "native-expectations.json"), raw, 0600); err != nil {
			t.Fatal(err)
		}
	}
}

func TestTelemetryPanicCancellationAndResponseSemantics(t *testing.T) {
	t.Run("dependency diagnostics preserve cause and privacy", func(t *testing.T) {
		for _, fixture := range []struct {
			err         error
			kind, state string
		}{
			{fmt.Errorf("%s: %w", telemetryCanaries[0], &pgconn.PgError{Code: "57014", Message: "canceling statement due to statement timeout", Detail: telemetryCanaries[5]}), "statement_timeout", "57014"},
			{&pgconn.PgError{Code: "23514", Message: telemetryCanaries[2], Detail: telemetryCanaries[5]}, "constraint_violation", "23514"},
			{&pgconn.PgError{Code: "55P03", Message: telemetryCanaries[2]}, "lock_unavailable", "55P03"},
			{&pgconn.PgError{Code: telemetryCanaries[4], Message: telemetryCanaries[5]}, "database_error", "other"},
			{fmt.Errorf("%s: %w", telemetryCanaries[1], context.DeadlineExceeded), "deadline_exceeded", ""},
			{context.Canceled, "context_canceled", ""},
			{errors.New(telemetryCanaries[5]), "dependency_error", ""},
		} {
			var output bytes.Buffer
			telemetry := httpapi.NewTelemetry("spatial", &output)
			w := httptest.NewRecorder()
			telemetry.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				httpapi.DependencyFailure(r.Context(), httpapi.GeometryMeasurement, time.Now(), fixture.err)
				httpapi.DependencyFailure(r.Context(), httpapi.DiagnosticStage(255), time.Now().Add(time.Second), fixture.err)
				for _, stage := range []httpapi.DiagnosticStage{httpapi.AuthorityPageBegin, httpapi.AuthorityPageSubject, httpapi.AuthorityPageGuard, httpapi.AuthorityPageQuery, httpapi.AuthorityPageScan, httpapi.AuthorityPageRecheck, httpapi.AuthorityPageProjection, httpapi.AuthorityPageCommit, httpapi.RoutingTemplateOperation, httpapi.RoutingTemplateAuthority, httpapi.RoutingTemplateRead, httpapi.RoutingTemplateInsert, httpapi.RoutingTemplateHead, httpapi.RoutingTemplateIntegrity, httpapi.RoadMetadataExport, httpapi.RoadMetadataImport, httpapi.RoadMetadataCorrection, httpapi.RoadMetadataRead, httpapi.RoadMetadataReview, httpapi.RoadMetadataIntegrity, httpapi.RoutingControlCompile, httpapi.RoutingAnalysisMatch, httpapi.RoutingAnalysisIsochrone, httpapi.SpatialRelationAnalysis, httpapi.RoutingControlMutation, httpapi.AreaRevisionWrite, httpapi.AreaRevisionRead, httpapi.AreaRepairConsentWrite, httpapi.AreaPublicationWrite, httpapi.AreaPublicationProjectionRead, httpapi.RoutingAnalysisElevation, httpapi.RoutingProfileGraph, httpapi.RoutingProfileCoverage, httpapi.DeliveryJobExecute, httpapi.RoutingAnalysisMatrix, httpapi.RoutingAnalysisOptimise, httpapi.AreaRequestBodyRead, httpapi.PlaceRead, httpapi.PlaceWrite} {
					httpapi.DependencyFailure(r.Context(), stage, time.Now(), fixture.err)
				}
				httpapi.Fail(w, r, 503, "GEOMETRY_UNAVAILABLE", "The request could not be completed.")
			})).ServeHTTP(w, httptest.NewRequest("GET", "/"+telemetryCanaries[4], nil))
			noPrivateTelemetry(t, output.String()+telemetry.MetricsText())
			lines := strings.Split(strings.TrimSpace(output.String()), "\n")
			if len(lines) != 43 {
				t.Fatal("Missing diagnostic/completion records")
			}
			for i, line := range lines[:41] {
				var record map[string]any
				if json.Unmarshal([]byte(line), &record) != nil {
					t.Fatal("Unstructured diagnostic")
				}
				stage := "geometry_measurement"
				if i == 1 {
					stage = "unknown"
				}
				operation := "area_validation"
				if i >= 2 && i < 10 {
					operation = "authority_page"
					stage = []string{"authority_page_begin", "authority_page_subject", "authority_page_guard", "authority_page_query", "authority_page_scan", "authority_page_recheck", "authority_page_projection", "authority_page_commit"}[i-2]
				}
				if i >= 10 && i < 16 {
					operation = "routing_template"
					stage = []string{"routing_template_operation", "routing_template_authority", "routing_template_read", "routing_template_insert", "routing_template_head", "routing_template_integrity"}[i-10]
				}
				if i >= 16 && i < 22 {
					operation = "road_metadata"
					stage = []string{"road_metadata_export", "road_metadata_import", "road_metadata_correction", "road_metadata_read", "road_metadata_review", "road_metadata_integrity"}[i-16]
				}
				if i == 22 {
					operation = "routing_control"
					stage = "routing_control_compile"
				}
				if i == 23 || i == 24 {
					operation = "routing_analysis"
					stage = []string{"routing_analysis_match", "routing_analysis_isochrone"}[i-23]
				}
				if i == 25 {
					operation, stage = "spatial_relations", "spatial_relation_analysis"
				}
				if i == 26 {
					operation, stage = "routing_control", "routing_control_mutation"
				}
				if i == 27 {
					operation, stage = "area_mutation", "area_revision_write"
				}
				if i == 28 {
					operation, stage = "area_read", "area_revision_read"
				}
				if i == 29 {
					operation, stage = "area_mutation", "area_repair_consent_write"
				}
				if i == 30 {
					operation, stage = "area_mutation", "area_publication_write"
				}
				if i == 31 {
					operation, stage = "area_read", "area_publication_projection_read"
				}
				if i == 32 {
					operation, stage = "routing_analysis", "routing_analysis_elevation"
				}
				if i == 36 {
					operation, stage = "routing_analysis", "routing_analysis_matrix"
				}
				if i == 37 {
					operation, stage = "routing_analysis", "routing_analysis_optimise"
				}
				if i == 38 {
					operation, stage = "area_mutation", "request_body_read"
				}
				if i == 39 {
					operation, stage = "place_read", "place_read"
				}
				if i == 40 {
					operation, stage = "place_mutation", "place_write"
				}
				if i == 35 {
					operation, stage = "resource_job", "execute"
				}
				if i == 33 || i == 34 {
					operation = "routing_profile"
					stage = []string{"native_readiness", "coverage_readiness"}[i-33]
				}
				if len(record) != 13 || record["level"] != "ERROR" || record["event"] != "dependency_failure" || record["service"] != "spatial" || record["operation"] != operation || record["stage"] != stage || record["error_kind"] != fixture.kind || record["sqlstate"] != fixture.state || record["context_state"] != "active" || record["request_id"] != w.Header().Get("X-Request-ID") || record["trace_id"] != w.Header().Get("X-Request-ID") || record["duration_seconds"].(float64) < 0 {
					t.Fatalf("Diagnostic contract mismatch: %v", record)
				}
			}
		}
	})
	var logs, transportLogs bytes.Buffer
	telemetry := httpapi.NewTelemetry("untrusted-service-canary", &logs)
	handler := telemetry.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/panic":
			panic(telemetryCanaries[0])
		case "/partial":
			_, _ = w.Write([]byte("partial"))
			http.NewResponseController(w).Flush()
			panic(telemetryCanaries[5])
		case "/unknown-code":
			httpapi.Observe(r, httpapi.Operation(255))
			httpapi.Fail(w, r, 422, telemetryCanaries[4], "safe response")
		case "/informational":
			w.WriteHeader(103)
			w.WriteHeader(202)
			w.WriteHeader(503)
		default:
			_, _ = w.Write([]byte("ok"))
		}
	}))
	srv := httptest.NewUnstartedServer(handler)
	srv.Config.ErrorLog = log.New(&transportLogs, "", 0)
	srv.Start()
	defer srv.Close()
	for _, path := range []string{"/panic", "/partial", "/unknown-code", "/informational", "/implicit"} {
		response, err := srv.Client().Get(srv.URL + path)
		if err != nil {
			if path != "/partial" {
				t.Fatal(err)
			}
			continue
		}
		raw, readErr := io.ReadAll(response.Body)
		response.Body.Close()
		switch path {
		case "/panic":
			if response.StatusCode != 500 || !bytes.Contains(raw, []byte(`"code":"INTERNAL_ERROR"`)) {
				t.Fatal("Panic did not return a safe failure")
			}
			if path := os.Getenv("MAPS_HTTP_EVIDENCE"); path != "" {
				file, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0600)
				if err != nil {
					t.Fatal(err)
				}
				err = json.NewEncoder(file).Encode(observation{"synthetic-panic", "GET", "/panic", 500, raw, response.Header.Get("X-Request-ID")})
				file.Close()
				if err != nil {
					t.Fatal(err)
				}
			}
		case "/partial":
			if readErr == nil || string(raw) != "partial" {
				t.Fatal("Partial panic did not abort the incomplete response")
			}
		case "/informational":
			if response.StatusCode != 202 {
				t.Fatal("Response observer changed informational/final semantics")
			}
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	handler.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/cancelled", nil).WithContext(ctx))
	noPrivateTelemetry(t, logs.String()+transportLogs.String()+telemetry.MetricsText())
	if transportLogs.Len() != 0 || !strings.Contains(logs.String(), `"code":"REQUEST_CANCELLED"`) || !strings.Contains(logs.String(), `"code":"OTHER_ERROR"`) || !strings.Contains(logs.String(), `"service":"unknown"`) {
		t.Fatal("Panic/cancellation/unknown-code safety lost")
	}
}

func TestTelemetryConcurrentCardinality(t *testing.T) {
	var logs bytes.Buffer
	telemetry := httpapi.NewTelemetry("routing", &logs)
	handler := telemetry.Wrap(http.HandlerFunc(httpapi.NotFound))
	const count = 32
	var wg sync.WaitGroup
	for i := range count {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			req := httptest.NewRequest(fmt.Sprintf("PRIVATE%d", i), fmt.Sprintf("http://private.invalid/resource/%d?private=%d", i, i), nil)
			handler.ServeHTTP(httptest.NewRecorder(), req)
		}(i)
	}
	wg.Wait()
	metrics := telemetry.MetricsText()
	if strings.Count(metrics, "maps_http_requests_total{") != 1 || !strings.Contains(metrics, "code=\"NOT_FOUND\"} 32\n") || !strings.Contains(metrics, `method="OTHER"`) {
		t.Fatal("Unbounded labels or lost concurrent observations")
	}
	ids, spans := map[string]bool{}, map[string]bool{}
	for _, line := range strings.Split(strings.TrimSpace(logs.String()), "\n") {
		var row map[string]any
		if json.Unmarshal([]byte(line), &row) != nil {
			t.Fatal("Concurrent JSON record corrupted")
		}
		span := row["span_id"].(string)
		if spans[span] {
			t.Fatal("Concurrent span ID reused")
		}
		spans[span] = true
		if row["event"] == "request" {
			id := row["request_id"].(string)
			if ids[id] {
				t.Fatal("Concurrent request ID reused")
			}
			ids[id] = true
		}
	}
	if len(ids) != count || len(spans) != 2*count {
		t.Fatal("Concurrent correlations missing")
	}
}

func TestSelectionDiagnosticsKeepFiniteStagesAndCorrelation(t *testing.T) {
	for _, fixture := range []struct {
		stage httpapi.DiagnosticStage
		name  string
	}{
		{httpapi.RoutingSelectionWrite, "selection_write"}, {httpapi.RoutingNativeBinding, "native_binding"},
	} {
		var output bytes.Buffer
		telemetry := httpapi.NewTelemetry("routing", &output)
		w := httptest.NewRecorder()
		telemetry.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			httpapi.DependencyFailure(r.Context(), fixture.stage, time.Now(), errors.New(telemetryCanaries[0]))
			w.WriteHeader(204)
		})).ServeHTTP(w, httptest.NewRequest("GET", "/", nil))
		noPrivateTelemetry(t, output.String())
		var record map[string]any
		if err := json.Unmarshal([]byte(strings.Split(output.String(), "\n")[0]), &record); err != nil {
			t.Fatal(err)
		}
		if record["operation"] != "saved_selection" || record["stage"] != fixture.name || record["request_id"] != w.Header().Get("X-Request-ID") || record["duration_seconds"].(float64) < 0 {
			t.Fatal("Selection diagnostic lost finite operation, stage or correlation")
		}
	}
}
