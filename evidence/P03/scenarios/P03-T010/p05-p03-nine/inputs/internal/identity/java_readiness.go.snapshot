package identity

import (
	"context"
	"crypto/tls"
	"net"
	"net/http"
	"net/url"

	"mapsservice.local/maps/internal/platform/readiness"
)

// ReadinessChecks report the Java-mode edge's own private-serving dependencies:
// the relay session database and an authenticated TLS session with Java
// Identity. Neither probe sends a credential, so readiness never reaches the
// Java verifier and cannot be mistaken for a session decision. Java's own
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

// reachable completes a mutually authenticated TLS handshake with the
// configured Identity listener and verifies its certificate, then closes.
func (c *JavaClient) reachable(ctx context.Context) error {
	transport, ok := c.http.Transport.(*http.Transport)
	target, err := url.Parse(c.base)
	if !ok || err != nil || transport.TLSClientConfig == nil {
		return readiness.ErrUnavailable
	}
	host, port := target.Hostname(), target.Port()
	if port == "" {
		port = "443"
	}
	config := transport.TLSClientConfig.Clone()
	config.ServerName = host
	dialer := &tls.Dialer{NetDialer: &net.Dialer{Timeout: javaCallLimit}, Config: config}
	conn, err := dialer.DialContext(ctx, "tcp", net.JoinHostPort(host, port))
	if err != nil {
		return readiness.ErrUnavailable
	}
	return conn.Close()
}
