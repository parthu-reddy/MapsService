package httpapi

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"mapsservice.local/maps/internal/platform/hop"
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
	AuthorityPageBegin
	AuthorityPageSubject
	AuthorityPageGuard
	AuthorityPageQuery
	AuthorityPageScan
	AuthorityPageRecheck
	AuthorityPageProjection
	AuthorityPageCommit
	RoutingTemplateOperation
	RoutingTemplateAuthority
	RoutingTemplateRead
	RoutingTemplateInsert
	RoutingTemplateHead
	RoutingTemplateIntegrity
	RoadMetadataExport
	RoadMetadataImport
	RoadMetadataCorrection
	RoadMetadataRead
	RoadMetadataReview
	RoadMetadataIntegrity
	RoutingControlCompile
	RoutingAnalysisMatch
	RoutingAnalysisIsochrone
	SpatialRelationAnalysis
	RoutingControlMutation
	AreaRevisionWrite
	AreaRevisionRead
	AreaRepairConsentWrite
	AreaPublicationWrite
	AreaPublicationProjectionRead
	RoutingAnalysisElevation
	RoutingProfileGraph
	RoutingProfileCoverage
	HeavyOperationResolve
	RoutingSelectionWrite
	RoutingNativeBinding
	DeliveryJobExecute
	RoutingAnalysisMatrix
	RoutingAnalysisOptimise
	PublicTileFilter
	DeliveryJobList
	DeliveryJobListQuery
	DeliveryJobListRecheck
	DeliveryJobEnqueue
	DeliveryGrantChange
	// AreaRequestBodyRead is an area command body still arriving from the client. A failure
	// here is the transfer, never the revision or publication write that follows it.
	AreaRequestBodyRead
	// RoutingUpstream is the edge's hop to the routing service after admission.
	RoutingUpstream
	// PlaceRead and PlaceWrite are saved places: the private read and the command.
	PlaceRead
	PlaceWrite
)

var diagnosticStages = [...]string{"validation_configuration", "validation_context", "validation_begin", "validation_settings", "coverage_context", "coverage_inventory", "coverage_union", "geometry_topology", "geometry_measurement", "geometry_encoding", "geometry_round_trip", "geometry_repair", "authority_page_begin", "authority_page_subject", "authority_page_guard", "authority_page_query", "authority_page_scan", "authority_page_recheck", "authority_page_projection", "authority_page_commit", "routing_template_operation", "routing_template_authority", "routing_template_read", "routing_template_insert", "routing_template_head", "routing_template_integrity", "road_metadata_export", "road_metadata_import", "road_metadata_correction", "road_metadata_read", "road_metadata_review", "road_metadata_integrity", "routing_control_compile", "routing_analysis_match", "routing_analysis_isochrone"}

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
		case "23503", "23505", "23514":
			sqlstate, kind = pg.Code, "constraint_violation"
		case "42501", "42P01", "42883":
			sqlstate = pg.Code
		}
	case errors.Is(err, hop.ErrDeadline):
		kind = "upstream_deadline" // checked first: it wraps the attempt's cancellation
	case errors.Is(err, context.DeadlineExceeded):
		kind = "deadline_exceeded"
	case errors.Is(err, context.Canceled):
		kind = "context_canceled"
	case errors.Is(err, hop.ErrOpen):
		kind = "circuit_open"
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
	operation := "area_validation"
	if stage >= AuthorityPageBegin && stage <= AuthorityPageCommit {
		operation = "authority_page"
	}
	if stage >= RoutingTemplateOperation && stage <= RoutingTemplateIntegrity {
		operation = "routing_template"
	}
	if stage >= RoadMetadataExport && stage <= RoadMetadataIntegrity {
		operation = "road_metadata"
	}
	if stage == RoutingControlCompile {
		operation = "routing_control"
	}
	if stage == RoutingAnalysisMatch || stage == RoutingAnalysisIsochrone || stage == RoutingAnalysisElevation || stage == RoutingAnalysisMatrix || stage == RoutingAnalysisOptimise {
		operation = "routing_analysis"
	}
	if stage == RoutingAnalysisMatrix {
		name = "routing_analysis_matrix"
	}
	if stage == RoutingAnalysisOptimise {
		name = "routing_analysis_optimise"
	}
	if stage == RoutingAnalysisElevation {
		name = "routing_analysis_elevation"
	}
	if stage == RoutingProfileGraph || stage == RoutingProfileCoverage {
		operation, name = "routing_profile", "native_readiness"
		if stage == RoutingProfileCoverage {
			name = "coverage_readiness"
		}
	}
	if stage == RoutingControlMutation {
		operation, name = "routing_control", "routing_control_mutation"
	}
	if stage == RoutingSelectionWrite || stage == RoutingNativeBinding {
		operation, name = "saved_selection", "selection_write"
		if stage == RoutingNativeBinding {
			name = "native_binding"
		}
	}
	if stage == HeavyOperationResolve {
		operation, name = "heavy_admission", "principal_resolve"
	}
	if stage == RoutingUpstream {
		operation, name = "heavy_admission", "routing_upstream"
	}
	if stage == DeliveryJobExecute {
		operation, name = "resource_job", "execute"
	}
	switch stage {
	case DeliveryJobEnqueue:
		operation, name = "resource_job", "enqueue"
	case DeliveryGrantChange:
		operation, name = "resource_grant", "change"
	case DeliveryJobList:
		operation, name = "resource_job", "list"
	case DeliveryJobListQuery:
		operation, name = "resource_job", "list_query"
	case DeliveryJobListRecheck:
		operation, name = "resource_job", "list_recheck"
	}
	if stage == SpatialRelationAnalysis {
		operation, name = "spatial_relations", "spatial_relation_analysis"
	}
	if stage == AreaRevisionWrite {
		operation, name = "area_mutation", "area_revision_write"
	}
	if stage == AreaRequestBodyRead {
		operation, name = "area_mutation", "request_body_read"
	}
	if stage == PlaceRead {
		operation, name = "place_read", "place_read"
	}
	if stage == PlaceWrite {
		operation, name = "place_mutation", "place_write"
	}
	if stage == PublicTileFilter {
		operation, name = "public_tile", "filter_protobuf"
	}
	if stage == AreaRevisionRead {
		operation, name = "area_read", "area_revision_read"
	}
	if stage == AreaPublicationWrite {
		operation, name = "area_mutation", "area_publication_write"
	}
	if stage == AreaPublicationProjectionRead {
		operation, name = "area_read", "area_publication_projection_read"
	}
	if stage == AreaRepairConsentWrite {
		operation, name = "area_mutation", "area_repair_consent_write"
	}
	if stage == DeliveryJobExecute || stage == DeliveryJobEnqueue || stage == AreaRepairConsentWrite || stage == AreaPublicationWrite || stage == AreaPublicationProjectionRead || stage == RoutingProfileGraph || stage == RoutingProfileCoverage || stage == HeavyOperationResolve || stage == RoutingUpstream {
		if id == "" {
			var entropy [16]byte
			if _, err := rand.Read(entropy[:]); err == nil {
				id = hex.EncodeToString(entropy[:])
			}
		}
	}
	logger.ErrorContext(ctx, "dependency_failed", "event", "dependency_failure", "service", service, "operation", operation, "stage", name, "error_kind", kind, "sqlstate", sqlstate, "context_state", contextState, "request_id", id, "trace_id", id, "duration_seconds", duration)
}

// RequestDiagnostics exposes only the server-owned sink and generated correlation.
// Request headers never enter this context and callers cannot set its private key.
func RequestDiagnostics(ctx context.Context) (*slog.Logger, string) {
	if state, ok := ctx.Value(requestTelemetryKey{}).(*requestTelemetry); ok && state.owner != nil {
		return state.owner.logger, state.traceID
	}
	return nativeDiagnostics, ""
}
