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

// reachable requires Java's exact credential-free readiness answer from
// GET /internal/maps/v1/ready. Only an allowed mTLS peer reaches it, so a TLS
// handshake alone (which in TLS 1.3 can finish before the server rejects the
// client) or an unrelated listener cannot satisfy it. This is transport and
// peer-admission readiness, NOT Identity database/cache or session health.
func (c *JavaClient) reachable(ctx context.Context) error {
	request, err := http.NewRequestWithContext(ctx, http.MethodGet, c.base+"/internal/maps/v1/ready", nil)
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
	var answer struct {
		Version *int  `json:"version"`
		Ready   *bool `json:"ready"`
	}
	if response.StatusCode != http.StatusOK || mediaErr != nil || media != "application/json" ||
		response.Header.Get("Content-Encoding") != "" || readErr != nil || len(raw) > 1024 || ctx.Err() != nil ||
		httpapi.StrictObject(raw, &answer) != nil || answer.Version == nil || *answer.Version != 1 ||
		answer.Ready == nil || !*answer.Ready {
		return readiness.ErrUnavailable
	}
	return nil
}
