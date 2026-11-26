package identity

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"mapsservice.local/maps/internal/platform/hop"
	"net"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type javaCorrelationKey struct{}

func javaContext(ctx context.Context) context.Context {
	if value, ok := ctx.Value(javaCorrelationKey{}).(string); ok && len(value) == 32 {
		return ctx
	}
	_, id := httpapi.RequestDiagnostics(ctx)
	if id == "" {
		var entropy [16]byte
		if _, err := rand.Read(entropy[:]); err != nil {
			return ctx
		}
		id = hex.EncodeToString(entropy[:])
	}
	return context.WithValue(ctx, javaCorrelationKey{}, id)
}
func javaCorrelation(ctx context.Context) string {
	value, _ := ctx.Value(javaCorrelationKey{}).(string)
	return value
}
func javaCause(err error) string {
	var networkErr net.Error
	switch {
	case err == nil:
		return "completed"
	case errors.Is(err, context.Canceled):
		return "cancelled"
	case errors.Is(err, context.DeadlineExceeded), errors.As(err, &networkErr) && networkErr.Timeout():
		return "deadline_exceeded"
	case errors.Is(err, access.ErrOverloaded):
		return "overloaded"
	case errors.Is(err, hop.ErrOpen):
		return "circuit_open"
	case errors.Is(err, access.ErrUnauthenticated):
		return "inactive"
	case errors.Is(err, access.ErrConflict):
		return "conflict"
	case errors.Is(err, errSessionChoiceUnavailable):
		return "choice_unavailable"
	default:
		return "dependency_unavailable"
	}
}
func javaDiagnostic(ctx context.Context, operation, stage, cause string, started time.Time) {
	ctx = javaContext(ctx)
	switch operation {
	case "otp", "session", "validate", "refresh", "logout", "resolve", "renew", "delegate", "reconcile", "domain", "upload":
	default:
		operation = "unknown"
	}
	switch stage {
	case "request", "admission", "transport", "decode", "response", "upstream_call", "cookie", "relay_load", "current_authority", "relay_recheck", "actor_admission", "pending_select", "reconcile_logout", "relay_confirm", "quarantine", "body", "identity_rejoin":
	default:
		stage = "unknown"
	}
	switch cause {
	case "completed", "cancelled", "deadline_exceeded", "overloaded", "inactive", "conflict", "choice_unavailable", "dependency_unavailable", "refused", "invalid_envelope", "invalid_pending_state", "too_slow", "aborted":
	default:
		cause = "dependency_unavailable"
	}
	logger, _ := httpapi.RequestDiagnostics(ctx)
	logger.Info("maps identity operation", "event", "maps_identity", "operation", operation, "stage", stage, "cause", cause,
		"request_id", javaCorrelation(ctx), "elapsed_ms", max(int64(0), time.Since(started).Milliseconds()))
}
