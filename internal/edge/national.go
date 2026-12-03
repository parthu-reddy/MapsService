package edge

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// nationalFeatures maps a capability to the release service whose readiness it reports.
var nationalFeatures = map[string]string{"routing": "graph", "search": "search", "postal": "postal"}

var errNationalStatus = errors.New("NATIONAL_RELEASE_STATUS_INVALID")

// WithNationalCapabilities reports routing, search and postal from the national
// release service's own per-service readiness (internal/nationalrelease /status),
// read once per capabilities request. Map, editing and terrain stay as the inner
// handler answered them. An unreachable or malformed status leaves the three
// features unavailable: capabilities never claims a service it could not see.
func WithNationalCapabilities(next http.Handler, statusURL string) (http.Handler, error) {
	u, err := url.Parse(statusURL)
	if err != nil || u.Scheme != "http" || u.Host == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" {
		return nil, errNationalStatus
	}
	client := &http.Client{Timeout: 4 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	return nationalCapabilities(next, func(ctx context.Context) (map[string]bool, error) {
		req, err := http.NewRequestWithContext(ctx, "GET", u.String(), nil)
		if err != nil {
			return nil, err
		}
		res, err := client.Do(req)
		if err != nil {
			return nil, err
		}
		defer res.Body.Close()
		var v struct {
			Release  string          `json:"release"`
			Services map[string]bool `json:"services"`
		}
		raw, err := io.ReadAll(io.LimitReader(res.Body, 4097))
		if err != nil || res.StatusCode != 200 || len(raw) > 4096 || json.Unmarshal(raw, &v) != nil || len(v.Release) != 64 {
			return nil, errNationalStatus
		}
		return v.Services, nil
	}), nil
}

func nationalCapabilities(next http.Handler, status func(context.Context) (map[string]bool, error)) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/api/v1/capabilities" {
			next.ServeHTTP(w, r)
			return
		}
		inner := httptest.NewRecorder()
		next.ServeHTTP(inner, r)
		var out Capabilities
		d := json.NewDecoder(bytes.NewReader(inner.Body.Bytes()))
		d.DisallowUnknownFields()
		if inner.Code != 200 || d.Decode(&out) != nil || out.Features == nil {
			for k, v := range inner.Header() {
				w.Header()[k] = v
			}
			w.WriteHeader(inner.Code)
			_, _ = w.Write(inner.Body.Bytes())
			return
		}
		started := time.Now()
		services, err := status(r.Context())
		if err != nil {
			logger, request := httpapi.RequestDiagnostics(r.Context())
			logger.WarnContext(r.Context(), "capabilities_national_status_unavailable", "operation", "capabilities", "stage", "national_release_status", "request_id", request, "duration_seconds", time.Since(started).Seconds(), "error_kind", "national_status_unavailable")
		}
		for feature, service := range nationalFeatures {
			out.Features[feature] = Feature{false, ReasonUnavailable}
			if err == nil && services[service] {
				out.Features[feature] = Feature{true, ReasonActive}
			}
		}
		for k, v := range inner.Header() {
			if k != "Content-Length" {
				w.Header()[k] = v
			}
		}
		httpapi.JSON(w, 200, out)
	})
}
