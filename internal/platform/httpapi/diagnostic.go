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
	// The rest are the handlers that answer for a whole feature: the cause of a 5xx they send.
	CatalogueRequest
	InspectionRequest
	RoadMetadataRequest
	RoadSelection
	SavedRouteRead
	SavedRouteWrite
	// ServicesDoor is the edge's hop to the services door of the Food Delivery platform.
	ServicesDoor
)

// What each stage is called in the log. A new stage is one constant and one line here.
var diagnosticStages = [...]struct{ operation, name string }{
	ValidationConfiguration:       {"area_validation", "validation_configuration"},
	ValidationContext:             {"area_validation", "validation_context"},
	ValidationBegin:               {"area_validation", "validation_begin"},
	ValidationSettings:            {"area_validation", "validation_settings"},
	CoverageContext:               {"area_validation", "coverage_context"},
	CoverageInventory:             {"area_validation", "coverage_inventory"},
	CoverageUnion:                 {"area_validation", "coverage_union"},
	GeometryTopology:              {"area_validation", "geometry_topology"},
	GeometryMeasurement:           {"area_validation", "geometry_measurement"},
	GeometryEncoding:              {"area_validation", "geometry_encoding"},
	GeometryRoundTrip:             {"area_validation", "geometry_round_trip"},
	GeometryRepair:                {"area_validation", "geometry_repair"},
	AuthorityPageBegin:            {"authority_page", "authority_page_begin"},
	AuthorityPageSubject:          {"authority_page", "authority_page_subject"},
	AuthorityPageGuard:            {"authority_page", "authority_page_guard"},
	AuthorityPageQuery:            {"authority_page", "authority_page_query"},
	AuthorityPageScan:             {"authority_page", "authority_page_scan"},
	AuthorityPageRecheck:          {"authority_page", "authority_page_recheck"},
	AuthorityPageProjection:       {"authority_page", "authority_page_projection"},
	AuthorityPageCommit:           {"authority_page", "authority_page_commit"},
	RoutingTemplateOperation:      {"routing_template", "routing_template_operation"},
	RoutingTemplateAuthority:      {"routing_template", "routing_template_authority"},
	RoutingTemplateRead:           {"routing_template", "routing_template_read"},
	RoutingTemplateInsert:         {"routing_template", "routing_template_insert"},
	RoutingTemplateHead:           {"routing_template", "routing_template_head"},
	RoutingTemplateIntegrity:      {"routing_template", "routing_template_integrity"},
	RoadMetadataExport:            {"road_metadata", "road_metadata_export"},
	RoadMetadataImport:            {"road_metadata", "road_metadata_import"},
	RoadMetadataCorrection:        {"road_metadata", "road_metadata_correction"},
	RoadMetadataRead:              {"road_metadata", "road_metadata_read"},
	RoadMetadataReview:            {"road_metadata", "road_metadata_review"},
	RoadMetadataIntegrity:         {"road_metadata", "road_metadata_integrity"},
	RoutingControlCompile:         {"routing_control", "routing_control_compile"},
	RoutingAnalysisMatch:          {"routing_analysis", "routing_analysis_match"},
	RoutingAnalysisIsochrone:      {"routing_analysis", "routing_analysis_isochrone"},
	SpatialRelationAnalysis:       {"spatial_relations", "spatial_relation_analysis"},
	RoutingControlMutation:        {"routing_control", "routing_control_mutation"},
	AreaRevisionWrite:             {"area_mutation", "area_revision_write"},
	AreaRevisionRead:              {"area_read", "area_revision_read"},
	AreaRepairConsentWrite:        {"area_mutation", "area_repair_consent_write"},
	AreaPublicationWrite:          {"area_mutation", "area_publication_write"},
	AreaPublicationProjectionRead: {"area_read", "area_publication_projection_read"},
	RoutingAnalysisElevation:      {"routing_analysis", "routing_analysis_elevation"},
	RoutingProfileGraph:           {"routing_profile", "native_readiness"},
	RoutingProfileCoverage:        {"routing_profile", "coverage_readiness"},
	HeavyOperationResolve:         {"heavy_admission", "principal_resolve"},
	RoutingSelectionWrite:         {"saved_selection", "selection_write"},
	RoutingNativeBinding:          {"saved_selection", "native_binding"},
	DeliveryJobExecute:            {"resource_job", "execute"},
	RoutingAnalysisMatrix:         {"routing_analysis", "routing_analysis_matrix"},
	RoutingAnalysisOptimise:       {"routing_analysis", "routing_analysis_optimise"},
	PublicTileFilter:              {"public_tile", "filter_protobuf"},
	DeliveryJobList:               {"resource_job", "list"},
	DeliveryJobListQuery:          {"resource_job", "list_query"},
	DeliveryJobListRecheck:        {"resource_job", "list_recheck"},
	DeliveryJobEnqueue:            {"resource_job", "enqueue"},
	DeliveryGrantChange:           {"resource_grant", "change"},
	AreaRequestBodyRead:           {"area_mutation", "request_body_read"},
	RoutingUpstream:               {"heavy_admission", "routing_upstream"},
	PlaceRead:                     {"place_read", "place_read"},
	PlaceWrite:                    {"place_mutation", "place_write"},
	CatalogueRequest:              {"catalogue", "request"},
	InspectionRequest:             {"inspection", "request"},
	RoadMetadataRequest:           {"road_metadata", "request"},
	RoadSelection:                 {"road_selection", "request"},
	SavedRouteRead:                {"saved_route", "read"},
	SavedRouteWrite:               {"saved_route", "write"},
	ServicesDoor:                  {"services_relay", "services_door"},
}

var nativeDiagnostics = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// failureKind names the cause from a closed list; the error's own text never leaves this function.
func failureKind(err error) (kind, sqlstate string) {
	kind = "dependency_unavailable"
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
	return kind, sqlstate
}

// ServerFault records the cause of an answer that is the server's own failure (5xx). A refusal (4xx) needs no record.
func ServerFault(ctx context.Context, stage DiagnosticStage, started time.Time, status int, err error) {
	if status >= 500 {
		DependencyFailure(ctx, stage, started, err)
	}
}

// DependencyFailure emits a bounded operator diagnostic without SQL, arguments,
// raw error strings, geometry, metadata, identities or connection credentials.
// HTTP calls share the server-generated correlation; native calls use stderr,
// retained by the owning run. It neither alters responses nor retries work.
func DependencyFailure(ctx context.Context, stage DiagnosticStage, started time.Time, err error) {
	at := struct{ operation, name string }{"area_validation", "unknown"}
	if int(stage) < len(diagnosticStages) {
		at = diagnosticStages[stage]
	}
	kind, sqlstate := failureKind(err)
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
	if id == "" {
		var entropy [16]byte
		if _, err := rand.Read(entropy[:]); err == nil {
			id = hex.EncodeToString(entropy[:])
		}
	}
	logger.ErrorContext(ctx, "dependency_failed", "event", "dependency_failure", "service", service, "operation", at.operation, "stage", at.name, "error_kind", kind, "sqlstate", sqlstate, "context_state", contextState, "request_id", id, "trace_id", id, "duration_seconds", duration)
}

// RequestDiagnostics exposes only the server-owned sink and generated correlation.
// Request headers never enter this context and callers cannot set its private key.
func RequestDiagnostics(ctx context.Context) (*slog.Logger, string) {
	if state, ok := ctx.Value(requestTelemetryKey{}).(*requestTelemetry); ok && state.owner != nil {
		return state.owner.logger, state.traceID
	}
	return nativeDiagnostics, ""
}
