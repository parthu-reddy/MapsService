package httpapi

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"sort"
	"strings"
	"sync"
	"time"
)

// Operation is a code-owned name, never a URL, resource ID or metadata key.
type Operation uint8

const (
	Unmatched Operation = iota
	Health
	Ready
	CapabilitiesOperation
	PostalPoint
	CalculateRoute
	Metrics
	PostalLookup
	PostalGeometry
	PostalNeighbors
	SpatialRelations
	RoutingControlOperation
	AreaMutation
	AreaRead
	HeavyAdmission
	ReleaseAdmin
	PlaceReadOperation
	PlaceMutation
	ServicesRelay
	BusinessPlaces
)

var operationNames = [...]string{"unmatched", "health", "ready", "capabilities", "postal_point", "calculate_route", "metrics", "postal_lookup", "postal_geometry", "postal_neighbors", "spatial_relations", "routing_control", "area_mutation", "area_read", "heavy_admission", "release_admin", "place_read", "place_mutation", "services_relay", "business_places"}

type requestTelemetryKey struct{}
type requestTelemetry struct {
	traceID, serverSpan, handlerSpan string
	operation                        Operation
	code                             string
	started, handlerStarted          time.Time
	owner                            *Telemetry
}

// Observe names the actual handler branch without copying any request values.
// It must be called synchronously before that handler starts domain work.
func Observe(r *http.Request, operation Operation) {
	if state, ok := r.Context().Value(requestTelemetryKey{}).(*requestTelemetry); ok {
		if int(operation) >= len(operationNames) {
			operation = Unmatched
		}
		state.operation, state.handlerStarted = operation, time.Now()
	}
}

func recordFailure(r *http.Request, code string) {
	if state, ok := r.Context().Value(requestTelemetryKey{}).(*requestTelemetry); ok {
		// Unknown future codes cannot turn arbitrary input into log/metric labels.
		switch code {
		case "NOT_FOUND", "METHOD_NOT_ALLOWED", "MALFORMED_REQUEST", "UNSUPPORTED_MEDIA_TYPE",
			"PAYLOAD_TOO_LARGE", "UNSAFE_NUMBER", "NOT_READY", "DATA_RELEASE_UNAVAILABLE", "GRAPH_UNAVAILABLE", "INTERNAL_ERROR", "UNKNOWN_POSTAL_CODE", "GEOMETRY_UNAVAILABLE", "INCOMPLETE_DATASET", "RELEASE_MISMATCH", "POSTAL_UNAVAILABLE", "COVERAGE_UNAVAILABLE", "ADJACENCY_UNAVAILABLE", "UNSUPPORTED_COUNTRY", "TOO_COMPLEX", "RATE_LIMITED", "ROUTING_BUSY", "SERVICES_UNAVAILABLE", "PLACES_UNAVAILABLE":
			state.code = code
		default:
			state.code = "OTHER_ERROR"
		}
	}
}

type metricKey struct{ operation, method, statusClass, code string }
type metricValue struct {
	count   uint64
	seconds float64
}

// Telemetry retains only aggregate counters with a finite set of label values.
// Request IDs are emitted only to the bounded operator log sink, never metrics.
type Telemetry struct {
	service string
	logger  *slog.Logger
	mu      sync.Mutex
	metrics map[metricKey]metricValue
}

func NewTelemetry(service string, output io.Writer) *Telemetry {
	switch service {
	case "edge", "spatial", "routing":
	default:
		service = "unknown"
	}
	return &Telemetry{service: service, logger: slog.New(slog.NewJSONHandler(output, nil)), metrics: make(map[metricKey]metricValue)}
}

type responseObservation struct {
	http.ResponseWriter
	status int
}

func (w *responseObservation) Unwrap() http.ResponseWriter { return w.ResponseWriter }
func (w *responseObservation) WriteHeader(status int) {
	if status >= 100 && status < 200 && status != http.StatusSwitchingProtocols {
		w.ResponseWriter.WriteHeader(status)
		return
	}
	if w.status == 0 {
		w.status = status
		w.ResponseWriter.WriteHeader(status)
	}
}
func (w *responseObservation) Write(body []byte) (int, error) {
	if w.status == 0 {
		w.WriteHeader(http.StatusOK)
	}
	return w.ResponseWriter.Write(body)
}
func (w *responseObservation) Flush() {
	if w.status == 0 {
		w.WriteHeader(http.StatusOK)
	}
	_ = http.NewResponseController(w.ResponseWriter).Flush()
}

// Wrap starts a fresh trust boundary: client correlation/trace/baggage headers
// are ignored. There is no request/response capture or unbounded span queue.
func (t *Telemetry) Wrap(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var entropy [32]byte
		if _, err := rand.Read(entropy[:]); err != nil {
			http.Error(w, "Service unavailable", 503)
			return
		}
		id := hex.EncodeToString(entropy[:16])
		state := &requestTelemetry{traceID: id, serverSpan: hex.EncodeToString(entropy[16:24]), handlerSpan: hex.EncodeToString(entropy[24:]), code: "OK", started: time.Now(), owner: t}
		state.handlerStarted = state.started
		w.Header().Set("X-Request-ID", id)
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Cache-Control", "no-store")
		ctx := context.WithValue(r.Context(), requestIDKey{}, id)
		r = r.WithContext(context.WithValue(ctx, requestTelemetryKey{}, state))
		observed := &responseObservation{ResponseWriter: w}
		defer func() {
			abort := false
			if failure := recover(); failure != nil {
				// Never log panic values/stacks: they can contain private payloads.
				state.code = "INTERNAL_ERROR"
				if observed.status == 0 {
					Fail(observed, r, 500, "INTERNAL_ERROR", "The request could not be completed.")
				} else {
					abort = true
				}
			} else if state.code == "OK" && r.Context().Err() != nil {
				state.code = "REQUEST_CANCELLED"
			}
			if observed.status == 0 {
				observed.status = http.StatusOK
			}
			t.complete(r, state, observed.status)
			if abort {
				// net/http suppresses this sentinel's raw panic log and closes the
				// incomplete response instead of appending a second error envelope.
				panic(http.ErrAbortHandler)
			}
		}()
		next.ServeHTTP(observed, r)
	})
}

func safeMethod(method string) string {
	switch method {
	case "GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "CONNECT", "TRACE":
		return method
	default:
		return "OTHER"
	}
}

func (t *Telemetry) complete(r *http.Request, state *requestTelemetry, status int) {
	end := time.Now()
	operation := operationNames[state.operation]
	method := safeMethod(r.Method)
	if state.code == "OK" && status >= 400 {
		state.code = "OTHER_ERROR"
	}
	class := "other"
	if status >= 100 && status <= 599 {
		class = fmt.Sprintf("%dxx", status/100)
	}
	key := metricKey{operation, method, class, state.code}
	t.mu.Lock()
	value := t.metrics[key]
	value.count++
	value.seconds += end.Sub(state.started).Seconds()
	t.metrics[key] = value
	t.mu.Unlock()
	// Fixed fields only. No URL, headers, payload, remote address, user/resource
	// identity, arbitrary error text or diagnostic stack is ever handed to slog.
	common := []any{"service", t.service, "operation", operation, "method", method, "status", status, "code", state.code, "request_id", state.traceID, "trace_id", state.traceID}
	t.logger.Info("request_completed", append(append([]any{}, common...), "event", "request", "span_id", state.serverSpan, "duration_seconds", end.Sub(state.started).Seconds())...)
	t.logger.Info("span_completed", append(append([]any{}, common...), "event", "span", "span_id", state.handlerSpan, "parent_span_id", state.serverSpan, "duration_seconds", end.Sub(state.handlerStarted).Seconds())...)
}

// MetricsText exports aggregates only; its series are bounded by fixed enums.
func (t *Telemetry) MetricsText() string {
	t.mu.Lock()
	defer t.mu.Unlock()
	lines := []string{}
	for key, value := range t.metrics {
		labels := fmt.Sprintf("service=%q,operation=%q,method=%q,status_class=%q,code=%q", t.service, key.operation, key.method, key.statusClass, key.code)
		lines = append(lines, fmt.Sprintf("maps_http_requests_total{%s} %d\n", labels, value.count), fmt.Sprintf("maps_http_request_duration_seconds_sum{%s} %.9f\n", labels, value.seconds))
	}
	sort.Strings(lines)
	return "# TYPE maps_http_requests_total counter\n# TYPE maps_http_request_duration_seconds_sum counter\n" + strings.Join(lines, "")
}

func (t *Telemetry) MetricsHandler(w http.ResponseWriter, r *http.Request) {
	Observe(r, Metrics)
	if !Method(w, r, "GET") || RejectQuery(w, r) {
		return
	}
	w.Header().Set("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
	_, _ = io.WriteString(w, t.MetricsText())
}
