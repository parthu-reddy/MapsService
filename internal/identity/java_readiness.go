package identity

import (
	"context"
	"io"
	"mime"
	"net/http"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/readiness"
)

// ReadinessChecks report the Java-mode edge's own private-serving dependencies:
// the relay session database and the authenticated Java Identity transport.
// Neither probe sends a credential, so readiness never reaches the Java
// verifier and cannot be mistaken for a session decision. Java's own
// database/cache health remains the Identity instance's health check.
func (a *JavaAdapter) ReadinessChecks() []readiness.Check {
	return []readiness.Check{
		{Name: "relay_database", Run: func(ctx context.Context) error {
			var primary bool
			if a.pool == nil || a.pool.QueryRow(ctx, `SELECT NOT pg_catalog.pg_is_in_recovery()`).Scan(&primary) != nil || !primary {
				return readiness.ErrUnavailable
			}
			return nil
		}},
		{Name: "identity", Run: a.client.reachable},
	}
}

// reachable requires the application's exact credential-free method refusal.
// A TLS handshake alone does not prove application peer admission (in TLS 1.3
// the client's handshake can finish before it receives a server rejection).
// This is transport readiness, NOT Identity database/cache or session health.
func (c *JavaClient) reachable(ctx context.Context) error {
	request, err := http.NewRequestWithContext(ctx, http.MethodGet, c.base+"/internal/maps/v1/validate", nil)
	if err != nil {
		return readiness.ErrUnavailable
	}
	request.Header.Set("Accept", "application/json")
	response, err := c.http.Do(request)
	if err != nil {
		return readiness.ErrUnavailable
	}
	defer response.Body.Close()
	media, _, mediaErr := mime.ParseMediaType(response.Header.Get("Content-Type"))
	raw, readErr := io.ReadAll(io.LimitReader(response.Body, 1025))
	var refusal struct {
		Version *int   `json:"version"`
		Active  *bool  `json:"active"`
		Code    string `json:"code"`
	}
	if response.StatusCode != http.StatusMethodNotAllowed || mediaErr != nil || media != "application/json" ||
		response.Header.Get("Content-Encoding") != "" || readErr != nil || len(raw) > 1024 || ctx.Err() != nil ||
		httpapi.StrictObject(raw, &refusal) != nil || refusal.Version == nil || *refusal.Version != 1 ||
		refusal.Active == nil || *refusal.Active || refusal.Code != "METHOD_NOT_ALLOWED" {
		return readiness.ErrUnavailable
	}
	return nil
}
