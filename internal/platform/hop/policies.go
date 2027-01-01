package hop

import (
	"log/slog"
	"time"
)

// The adopted per-hop policies (docs/development/HOP-POLICY.md). Deadlines and
// bulkheads stay with each hop's own client; these add the retry bound and the
// breaker. PostGIS has no entry: it is fail-fast (connect 300 ms, server-side
// statement/lock timeouts, the request's operation deadline and a two-connection
// pool) with no in-request retry, because a retried transaction could repeat an
// ambiguous commit; clients retry writes with their Idempotency-Key.
var (
	// RoutingEngine is edge -> routing service (route and analysis proxy). The
	// 250 ms reserve ends an unanswered attempt before the edge's operation
	// deadline and the gateway's equal response timeout, so a silent partition
	// counts toward the breaker instead of ending as the caller's cancellation.
	RoutingEngine = Policy{Name: "routing_engine", Attempts: 2, RetryMin: 25 * time.Millisecond, RetryMax: 75 * time.Millisecond,
		FailureThreshold: 5, OpenMin: time.Second, OpenMax: 2 * time.Second, Reserve: 250 * time.Millisecond}
	// ServicesDoor is edge -> the services door of the Food Delivery platform. The retry covers only a request that
	// never left; a booking that may have arrived is never sent twice.
	ServicesDoor = Policy{Name: "services_door", Attempts: 2, RetryMin: 25 * time.Millisecond, RetryMax: 75 * time.Millisecond,
		FailureThreshold: 5, OpenMin: time.Second, OpenMax: 2 * time.Second, Reserve: 250 * time.Millisecond}
	// JavaIdentity is edge -> Java IdentityService (session/validate/refresh). No
	// retry: every call is bounded by the 2 s client deadline and the browser or
	// gateway decides whether to try again.
	JavaIdentity = Policy{Name: "java_identity", Attempts: 1, FailureThreshold: 5, OpenMin: time.Second, OpenMax: 2 * time.Second}
)

// Logged returns Options that log each breaker transition as structured telemetry.
func Logged(p Policy) Options {
	return Options{
		Changed: func(s State) {
			slog.Warn("hop_breaker", "operation", "hop_breaker", "stage", string(s), "hop", p.Name, "error_kind", map[State]string{Open: "circuit_open", HalfOpen: "circuit_probe", Closed: "none"}[s])
		},
		Retried: func() {
			slog.Info("hop_retry", "operation", "hop_retry", "stage", "retry_sent", "hop", p.Name, "error_kind", "connect_failed")
		},
	}
}
