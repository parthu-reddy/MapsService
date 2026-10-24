package httpapi

import (
	"context"
	"errors"
	"log/slog"
	"os"
	"time"

	"github.com/jackc/pgx/v5/pgconn"
)

// DiagnosticStage is code-owned; request values cannot select log fields.
type DiagnosticStage uint8

const (
	ValidationConfiguration DiagnosticStage = iota
	ValidationContext
	ValidationBegin
	ValidationSettings
	CoverageContext
	CoverageInventory
	CoverageUnion
	GeometryTopology
	GeometryMeasurement
	GeometryEncoding
	GeometryRoundTrip
	GeometryRepair
)

var diagnosticStages = [...]string{"validation_configuration", "validation_context", "validation_begin", "validation_settings", "coverage_context", "coverage_inventory", "coverage_union", "geometry_topology", "geometry_measurement", "geometry_encoding", "geometry_round_trip", "geometry_repair"}

var nativeDiagnostics = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// DependencyFailure emits a bounded operator diagnostic without SQL, arguments,
// raw error strings, geometry, metadata, identities or connection credentials.
// HTTP calls share the server-generated correlation; native calls use stderr,
// retained by the owning run. It neither alters responses nor retries work.
func DependencyFailure(ctx context.Context, stage DiagnosticStage, started time.Time, err error) {
	name := "unknown"
	if int(stage) < len(diagnosticStages) {
		name = diagnosticStages[stage]
	}
	kind, sqlstate := "dependency_unavailable", ""
	var pg *pgconn.PgError
	switch {
	case errors.As(err, &pg) && pg != nil:
		kind, sqlstate = "database_error", "other"
		switch pg.Code {
		case "57014":
			sqlstate, kind = pg.Code, "query_canceled"
			if pg.Message == "canceling statement due to statement timeout" {
				kind = "statement_timeout"
			}
		case "55P03":
			sqlstate, kind = pg.Code, "lock_unavailable"
		case "53300":
			sqlstate, kind = pg.Code, "connections_exhausted"
		case "57P01", "08000", "08003", "08006":
			sqlstate, kind = pg.Code, "connection_unavailable"
		case "42501", "42P01", "42883":
			sqlstate = pg.Code
		}
	case errors.Is(err, context.DeadlineExceeded):
		kind = "deadline_exceeded"
	case errors.Is(err, context.Canceled):
		kind = "context_canceled"
	case err != nil:
		kind = "dependency_error"
	}
	contextState := "active"
	if errors.Is(ctx.Err(), context.DeadlineExceeded) {
		contextState = "deadline_exceeded"
	} else if ctx.Err() != nil {
		contextState = "canceled"
	}
	duration := time.Since(started).Seconds()
	if duration < 0 {
		duration = 0
	}
	logger, service, id := nativeDiagnostics, "native", ""
	if state, ok := ctx.Value(requestTelemetryKey{}).(*requestTelemetry); ok && state.owner != nil {
		logger, service, id = state.owner.logger, state.owner.service, state.traceID
	}
	logger.ErrorContext(ctx, "dependency_failed", "event", "dependency_failure", "service", service, "operation", "area_validation", "stage", name, "error_kind", kind, "sqlstate", sqlstate, "context_state", contextState, "request_id", id, "trace_id", id, "duration_seconds", duration)
}
