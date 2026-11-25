package routinggraph

import (
	"bytes"
	"context"
	"encoding/hex"
	"io"
	"log/slog"
	"net/http"
	"os"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// NativeTransport is enabled only in separately supervised private synthetic
// workers. It forwards a fixed native protocol to that process's own child;
// neither a request nor its headers can select an upstream or native path.
func NativeTransport(pool *Pool) http.Handler {
	logger := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	native := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		started := time.Now()
		operation := map[string]string{"/status": "status", "/route": "route", "/locate": "locate", "/trace_attributes": "match", "/expansion": "expansion", "/isochrone": "isochrone"}[r.URL.Path]
		parent := r.Header.Get("X-Maps-Parent-Request")
		if raw, err := hex.DecodeString(parent); err != nil || len(raw) != 16 {
			parent = ""
		}
		stage := "admission"
		fail := func(status int, cause string) {
			logger.Error("native_worker_refused", "operation", "native_"+operation, "stage", stage, "request_id", w.Header().Get("X-Request-ID"), "parent_request_id", parent, "elapsed_ms", time.Since(started).Milliseconds(), "cause", cause)
			httpapi.Fail(w, r, status, cause, "The isolated native worker could not complete this operation.")
		}
		if operation == "" || r.URL.RawPath != "" || r.URL.RawQuery != "" {
			httpapi.NotFound(w, r)
			return
		}
		if !httpapi.Method(w, r, "POST") {
			return
		}
		httpapi.Observe(r, httpapi.CalculateRoute)
		if pool == nil || r.Header.Get("X-Maps-Graph-Release") != pool.manifest.Release {
			fail(409, "RELEASE_MISMATCH")
			return
		}
		media := r.Header.Get("Content-Type")
		if len(r.Header.Values("Content-Type")) != 1 || (media != "application/json" && media != "application/x-protobuf") || len(r.Header.Values("Content-Encoding")) != 0 {
			fail(415, "UNSUPPORTED_MEDIA_TYPE")
			return
		}
		if r.ContentLength > 1<<20 {
			fail(413, "PAYLOAD_TOO_LARGE")
			return
		}
		// Admission precedes body buffering. There is no worker queue.
		select {
		case pool.gate <- struct{}{}:
			defer func() { <-pool.gate }()
		default:
			fail(429, "ANALYSIS_BUSY")
			return
		}
		// The budget runs from the end of the body: the upload is the client's time.
		r, cancel := httpapi.ProcessingBudget(r, 2*time.Second)
		defer cancel()
		ctx := r.Context()
		stage = "request_body"
		raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 1<<20))
		if err != nil {
			fail(413, "PAYLOAD_TOO_LARGE")
			return
		}
		stage = "artifact_integrity"
		manifest, err := pool.verify(ctx)
		if err != nil || manifest.Release != pool.manifest.Release {
			fail(503, "GRAPH_UNAVAILABLE")
			return
		}
		stage = "native_call"
		req, err := http.NewRequestWithContext(ctx, "POST", pool.base+r.URL.Path, bytes.NewReader(raw))
		if err != nil {
			fail(503, "GRAPH_UNAVAILABLE")
			return
		}
		// Build headers from scratch. In particular, do not relay cookies, account
		// credentials, proxy metadata, arbitrary native headers or redirect targets.
		req.Header.Set("Content-Type", media)
		response, err := pool.client.Do(req)
		if err != nil {
			fail(503, "GRAPH_UNAVAILABLE")
			return
		}
		defer response.Body.Close()
		raw, err = io.ReadAll(io.LimitReader(response.Body, (2<<20)+1))
		if err != nil || len(raw) > 2<<20 || (response.StatusCode != 200 && response.StatusCode != 400) {
			fail(503, "GRAPH_UNAVAILABLE")
			return
		}
		stage = "final_integrity"
		manifest, err = pool.verify(ctx)
		if err != nil || manifest.Release != pool.manifest.Release || ctx.Err() != nil {
			fail(503, "GRAPH_UNAVAILABLE")
			return
		}
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("X-Maps-Graph-Release", manifest.Release)
		w.WriteHeader(response.StatusCode)
		_, _ = w.Write(raw)
	})
	probes := Handler(pool)
	return httpapi.NewTelemetry("routing", os.Stderr).Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/healthz" || r.URL.Path == "/readyz" {
			probes.ServeHTTP(w, r)
			return
		}
		native.ServeHTTP(w, r)
	}))
}

type workerTransport struct {
	base  http.RoundTripper
	graph string
}

func (t workerTransport) RoundTrip(r *http.Request) (*http.Response, error) {
	request := r.Clone(r.Context())
	request.Header = r.Header.Clone()
	request.Header.Set("X-Maps-Graph-Release", t.graph)
	_, id := httpapi.RequestDiagnostics(r.Context())
	if id != "" {
		request.Header.Set("X-Maps-Parent-Request", id)
	}
	response, err := t.base.RoundTrip(request)
	if err != nil {
		return nil, err
	}
	if response.Header.Get("X-Maps-Graph-Release") != t.graph {
		response.Body.Close()
		return nil, ErrUnavailable
	}
	return response, nil
}
func (t workerTransport) CloseIdleConnections() {
	if c, ok := t.base.(interface{ CloseIdleConnections() }); ok {
		c.CloseIdleConnections()
	}
}

// NewWorker additionally checks the worker's graph pin on every native reply.
// The operator must still provide separate process/cgroup supervision.
func NewWorker(ctx context.Context, root *os.Root, engine string) (*Pool, error) {
	p, err := New(ctx, root, engine)
	if err != nil {
		return nil, err
	}
	p.client.Transport = workerTransport{p.client.Transport, p.manifest.Release}
	return p, nil
}
