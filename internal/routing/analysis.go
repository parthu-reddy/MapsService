package routing

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/http"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routinganalysis"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
)

// AnalysisWorkers requires separately supervised native processes for ordinary
// routes and each expensive feature. Separate semaphores alone do not isolate CPU.
type AnalysisWorkers struct{ Ordinary, Matrix, Isochrone, Match, Optimise *routinggraph.Pool }
type analysisService struct {
	workers  map[string]*routinggraph.Pool
	coverage *Coverage
	profiles *routinggraph.ProfileGate
	dem      *routinganalysis.Grid
	gates    map[string]chan struct{}
	quotas   map[string]*httpapi.Controls
	compile  *ControlCompiler
}

var analysisDeadlines = map[string]time.Duration{"matrix": 20 * time.Second, "optimise": 20 * time.Second, "isochrones": 10 * time.Second, "match": 8 * time.Second, "elevation": 2 * time.Second}

func AnalysisCandidateHandler(workers AnalysisWorkers, coverage *Coverage, profiles *routinggraph.ProfileGate, dem *routinganalysis.Grid) (http.Handler, error) {
	return analysisConfigured(workers, coverage, profiles, dem, nil)
}
func AnalysisWithControls(workers AnalysisWorkers, coverage *Coverage, profiles *routinggraph.ProfileGate, dem *routinganalysis.Grid, compile ControlCompiler) (http.Handler, error) {
	return analysisConfigured(workers, coverage, profiles, dem, &compile)
}
func analysisConfigured(workers AnalysisWorkers, coverage *Coverage, profiles *routinggraph.ProfileGate, dem *routinganalysis.Grid, compile *ControlCompiler) (http.Handler, error) {
	all := []*routinggraph.Pool{workers.Ordinary, workers.Matrix, workers.Isochrone, workers.Match, workers.Optimise}
	if coverage == nil || profiles == nil {
		return nil, ErrCoverageUnavailable
	}
	for i, p := range all {
		if p == nil {
			return nil, routinggraph.ErrUnavailable
		}
		l, e := p.Pin(profiles.Graph())
		if e != nil || l.GraphRelease != coverage.graph {
			return nil, routinggraph.ErrStale
		}
		for j := 0; j < i; j++ {
			if p.SameEngine(all[j]) {
				return nil, errors.New("ANALYSIS_REQUIRES_SEPARATE_WORKERS")
			}
		}
	}
	s := &analysisService{workers: map[string]*routinggraph.Pool{"matrix": workers.Matrix, "isochrones": workers.Isochrone, "match": workers.Match, "optimise": workers.Optimise}, coverage: coverage, profiles: profiles, dem: dem, gates: map[string]chan struct{}{}}
	s.compile = compile
	s.quotas = map[string]*httpapi.Controls{}
	for name := range analysisDeadlines {
		s.gates[name] = make(chan struct{}, 1)
		policy := httpapi.DefaultControlPolicy("")
		policy.Network = 60
		s.quotas[name] = httpapi.NewControls(policy)
	}
	mux := http.NewServeMux()
	mux.HandleFunc("/api/v1/routes/analyses/capabilities", s.capabilities)
	for name := range analysisDeadlines {
		mux.HandleFunc("/api/v1/routes/"+name, func(w http.ResponseWriter, r *http.Request) { s.handle(w, r, name) })
	}
	mux.HandleFunc("/", httpapi.NotFound)
	return mux, nil
}
func (s *analysisService) capabilities(w http.ResponseWriter, r *http.Request) {
	if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 4*time.Second)
	defer cancel()
	features := map[string]any{}
	for name, deadline := range analysisDeadlines {
		reason, available := "GRAPH_UNAVAILABLE", false
		if name == "elevation" {
			available = s.dem != nil
			reason = "DEM_UNAVAILABLE"
			if available {
				reason = "SYNTHETIC_DEM_ONLY"
			}
		} else {
			select {
			case s.gates[name] <- struct{}{}:
				l, e := s.workers[name].Pin(s.profiles.Graph())
				if e == nil {
					_, e = l.Check(ctx)
				}
				if e == nil {
					var txErr error
					tx, txErr := coverageTx(ctx, s.coverage.db)
					e = txErr
					if e == nil {
						var valid bool
						e = tx.QueryRow(ctx, `SELECT public.ST_IsValid(public.ST_GeomFromEWKB($1))`, s.coverage.ewkb).Scan(&valid)
						rollbackCoverage(tx)
						if e == nil && !valid {
							e = ErrCoverageUnavailable
						}
					}
				}
				<-s.gates[name]
				available = e == nil
				if available {
					reason = "SYNTHETIC_ONLY_EACH_REQUEST_REQUIRES_TRAVERSAL_PROOF"
				}
			default:
				reason = "ANALYSIS_BUSY"
			}
		}
		if available && name != "elevation" && s.compile != nil {
			if s.compile.Compile == nil {
				available = false
				reason = "CONTROL_POLICY_UNAVAILABLE"
			} else {
				policy, e := s.compile.Compile(ctx, "car", time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
				if e != nil {
					available = false
					reason = "CONTROL_POLICY_UNAVAILABLE"
				} else {
					options, err := (routinggraph.ProfileOptions{Profile: "car"}).WithControls(policy)
					if err != nil || options.AnalysisSupport(name) != nil {
						available = false
						reason = "CONTROL_POLICY_UNSUPPORTED"
					}
				}
			}
		}
		features[name] = map[string]any{"available": available, "reason": reason, "deadline_ms": deadline.Milliseconds(), "max_concurrent_requests": 1, "max_queued_requests": 0}
	}
	payload := map[string]any{"scope": "inactive_owned_synthetic_analyses", "production_admitted": false, "graph_release": s.profiles.Graph(), "profile_gate": s.profiles.Release(), "coverage_snapshot": s.coverage.id, "features": features, "matrix_max_sources": 25, "matrix_max_targets": 25, "trace_max_points": 5000, "stop_max_occurrences": 10, "isochrone_max_contours": 4, "isochrone_max_time_s": 3600, "isochrone_max_distance_m": 20000, "isochrone_max_expanded_edges": 128, "max_output_vertices": 25000, "max_response_bytes": 2 << 20, "elevation_max_samples": 5000, "elevation_max_vertices": 1000, "elevation_max_length_m": 100000, "elevation_min_spacing_m": 10, "eta_model": "static_model", "live_traffic": false, "transit": false, "fleet_optimisation": false}
	if s.compile != nil {
		payload["typed_controls"] = s.compile.Binding
	}
	if s.dem != nil {
		payload["elevation_dem"] = s.dem.Metadata()
	}
	httpapi.JSON(w, 200, payload)
}
func analysisFail(w http.ResponseWriter, r *http.Request, e error) {
	status, code := 503, "ANALYSIS_UNAVAILABLE"
	switch {
	case errors.Is(e, routinganalysis.ErrInput):
		status, code = 422, "TOO_COMPLEX"
	case errors.Is(e, routinggraph.ErrInput):
		status, code = 400, "MALFORMED_REQUEST"
	case errors.Is(e, routinggraph.ErrProfileLegality):
		status, code = 422, "CAPABILITY_UNAVAILABLE"
	case errors.Is(e, routinggraph.ErrStale):
		status, code = 409, "RELEASE_MISMATCH"
	case errors.Is(e, ErrOutsideCoverage):
		status, code = 422, "OUT_OF_COVERAGE"
	case errors.Is(e, ErrCoverageUnavailable):
		code = "COVERAGE_UNAVAILABLE"
	case errors.Is(e, routinggraph.ErrBusy):
		status, code = 429, "ANALYSIS_BUSY"
	case errors.Is(e, routinggraph.ErrNoRoute), errors.Is(e, routinganalysis.ErrNoOrder):
		status, code = 422, "NO_COMPLETE_STOP_ORDER"
	case errors.Is(e, routinggraph.ErrRouteAccess):
		status, code = 422, "ROUTE_ACCESS_REJECTED"
	case errors.Is(e, routinggraph.ErrMatchUncertain):
		status, code = 422, "TRACE_MATCH_UNCERTAIN"
	case errors.Is(e, routinggraph.ErrAnalysisProof):
		code = "ANALYSIS_PATH_PROOF_UNAVAILABLE"
	case errors.Is(e, routinganalysis.ErrDEM):
		code = "DEM_UNAVAILABLE"
	case errors.Is(e, routingcontrols.ErrUnsupported):
		status, code = 422, "UNSUPPORTED_ROUTING_CONTROL"
	case errors.Is(e, context.DeadlineExceeded):
		status, code = 504, "ANALYSIS_TIMEOUT"
	case errors.Is(e, context.Canceled):
		status, code = 408, "ANALYSIS_CANCELLED"
	}
	httpapi.Fail(w, r, status, code, "The bounded analysis could not be completed. No partial result is certified.")
}

type analysisEnvelope struct {
	ID            string          `json:"id"`
	Graph         string          `json:"graph_release"`
	Profile       string          `json:"profile_release,omitempty"`
	Gate          string          `json:"profile_gate,omitempty"`
	Coverage      string          `json:"coverage_snapshot,omitempty"`
	Source        string          `json:"coverage_source_release_id,omitempty"`
	Proof         string          `json:"coverage_proof,omitempty"`
	Scope         string          `json:"scope"`
	Computed      string          `json:"computed_at"`
	Data          any             `json:"data"`
	ControlPolicy *ControlContext `json:"control_policy,omitempty"`
}

func (s *analysisService) handle(w http.ResponseWriter, r *http.Request, name string) {
	w.Header().Set("Cache-Control", "no-store")
	if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
		return
	}
	if !s.quotas[name].AdmitNetwork(w, r) {
		return
	}
	var q analysisRequest
	if !httpapi.DecodeAnalysisObject(w, r, &q) {
		return
	}
	if e := q.validate(name); e != nil {
		analysisFail(w, r, e)
		return
	}
	select {
	case s.gates[name] <- struct{}{}:
		defer func() { <-s.gates[name] }()
	default:
		analysisFail(w, r, routinggraph.ErrBusy)
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), analysisDeadlines[name])
	defer cancel()
	out := analysisEnvelope{Scope: "inactive_owned_synthetic_analysis"}
	var result any
	var e error
	var failureStage *httpapi.DiagnosticStage
	failureStarted := time.Now()
	setStage := func(stage httpapi.DiagnosticStage) { failureStage = &stage; failureStarted = time.Now() }
	if name == "matrix" {
		setStage(httpapi.RoutingAnalysisMatrix)
	}
	if name == "optimise" {
		setStage(httpapi.RoutingAnalysisOptimise)
	}
	if name == "elevation" {
		setStage(httpapi.RoutingAnalysisElevation)
		// The graph pin identifies the caller's immutable path context. No route
		// ownership or DEM admission is inferred from possession of this hash.
		if q.GraphRelease != s.profiles.Graph() {
			e = routinggraph.ErrStale
		} else if s.dem != nil && q.DEMRelease != "" && q.DEMRelease != s.dem.Metadata().Release {
			e = routinggraph.ErrStale
		} else {
			result, e = s.dem.Profile(ctx, q.elevation())
		}
		out.Graph = q.GraphRelease
	} else {
		var l routinggraph.Lease
		l, e = s.workers[name].Pin(q.GraphRelease)
		if e == nil && (l.GraphRelease != s.coverage.graph || q.CoverageSnapshot != "" && q.CoverageSnapshot != s.coverage.id || q.ProfileGate != "" && q.ProfileGate != s.profiles.Release()) {
			e = routinggraph.ErrStale
		}
		options := q.options()
		if e == nil && s.compile != nil {
			setStage(httpapi.RoutingControlCompile)
			var policy routingcontrols.Accepted
			if s.compile.Compile == nil {
				e = routingcontrols.ErrUnsupported
			} else {
				policy, e = s.compile.Compile(ctx, q.Profile, time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
			}
			if e == nil {
				p := policy.Policy()
				out.ControlPolicy = &ControlContext{Fingerprint: policy.CacheKey(), Epoch: p.Epoch, Departure: p.Departure, PayloadSHA256: p.PayloadHash, Revisions: p.Revisions}
				options, e = options.WithControls(policy)
				if e == nil {
					e = options.AnalysisSupport(name)
				}
			}
		}
		var profile string
		profile, eProfile := options.Release(l.GraphRelease)
		if e == nil {
			e = eProfile
		}
		if e == nil && q.ProfileRelease != "" && q.ProfileRelease != profile {
			e = routinggraph.ErrStale
		}
		out.Graph, out.Profile, out.Gate, out.Coverage, out.Source = l.GraphRelease, profile, s.profiles.Release(), s.coverage.id, s.coverage.release
		out.Proof = "every_input_and_every_non_identity_path_snapped_endpoint_and_whole_polyline6"
		if e == nil {
			var batch *routinggraph.AnalysisSession
			if name == "matrix" || name == "optimise" {
				batch, e = s.profiles.BeginAnalysis(ctx, l)
			}
			if e != nil {
				if ctx.Err() != nil {
					e = ctx.Err()
				}
				if failureStage != nil {
					httpapi.DependencyFailure(ctx, *failureStage, failureStarted, e)
				}
				analysisFail(w, r, e)
				return
			}
			route := func(ctx context.Context, points []routinggraph.Point) (routinggraph.Route, error) {
				v, err := batch.Route(points, options)
				if err == nil {
					err = s.coverage.path(ctx, v.Route)
				}
				if err != nil {
					return routinggraph.Route{}, err
				}
				v.Route.CoverageValidated = true
				v.Route.ComputedAt = ""
				return v.Route, nil
			}
			switch name {
			case "matrix":
				sources, _ := pointsOf(q.Sources)
				targets, _ := pointsOf(q.Targets)
				e = s.coverage.inputs(ctx, append(append([]routinggraph.Point(nil), sources...), targets...))
				if e == nil {
					result, e = buildAnalysisMatrix(ctx, sources, targets, route)
				}
			case "optimise":
				stops, _ := pointsOf(q.Stops)
				e = s.coverage.inputs(ctx, stops)
				if e == nil {
					result, e = optimiseAnalysis(ctx, stops, q.EndpointPolicy, route)
				}
			case "match":
				setStage(httpapi.RoutingAnalysisMatch)
				points := make([]routinggraph.Point, len(q.Trace))
				for i, p := range q.Trace {
					points[i] = routinggraph.Point{Lon: p.Lon, Lat: p.Lat}
				}
				e = s.analysisInputs(ctx, points)
				var match routinggraph.TraceMatch
				if e == nil {
					match, e = s.profiles.Match(ctx, l, options, q.Trace)
				}
				if e == nil {
					e = s.coverage.path(ctx, routinggraph.Route{GraphRelease: l.GraphRelease, Legs: []routinggraph.Leg{{Geometry: match.Geometry}}})
				}
				result = match
			case "isochrones":
				setStage(httpapi.RoutingAnalysisIsochrone)
				origin := routinggraph.Point{Lon: *q.Origin.Longitude, Lat: *q.Origin.Latitude}
				e = s.coverage.inputs(ctx, []routinggraph.Point{origin})
				var iso routinggraph.NativeIsochrones
				if e == nil {
					iso, e = s.profiles.Isochrones(ctx, l, options, origin, q.Metric, q.Cutoffs)
				}
				if e == nil {
					e = s.coverage.covers(ctx, "MultiLineString", iso.Traversal)
				}
				if e == nil {
					e = s.validateContours(ctx, iso.Contours)
				}
				out.Proof = "all_native_dijkstra_expanded_edges_source_guarded_and_wholly_covered_no_clipping"
				result = map[string]any{"origin": origin, "metric": q.Metric, "cutoffs": q.Cutoffs, "contours": iso.Contours, "expanded_edges_checked": len(iso.Traversal), "geometry_semantics": "native_raster_contour_estimate_not_pointwise_reachability_or_exact_boundary", "algorithm": iso.Algorithm}
			}
		}
	}
	if ctx.Err() != nil {
		e = ctx.Err()
	}
	if e != nil {
		if failureStage != nil {
			httpapi.DependencyFailure(ctx, *failureStage, failureStarted, e)
		}
		analysisFail(w, r, e)
		return
	}
	out.Data = result
	raw, _ := json.Marshal([]any{"routing-analysis-v1", name, q, out})
	sum := sha256.Sum256(raw)
	out.ID = "sha256:" + hex.EncodeToString(sum[:])
	out.Computed = time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano)
	raw, e = json.Marshal(out)
	if e != nil || len(raw) > 2<<20 {
		analysisFail(w, r, routinggraph.ErrAnalysisProof)
		return
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(200)
	_, _ = w.Write(raw)
}

// Preserve the existing coverage geometry byte bound while checking every
// trace point. The 5000-point API must not bypass it or silently drop a tail.
func (s *analysisService) analysisInputs(ctx context.Context, points []routinggraph.Point) error {
	for start := 0; start < len(points); start += 500 {
		if e := s.coverage.inputs(ctx, points[start:min(start+500, len(points))]); e != nil {
			return e
		}
	}
	return nil
}
func (s *analysisService) validateContours(ctx context.Context, features []json.RawMessage) error {
	total := 0
	for _, raw := range features {
		var feature struct {
			Geometry json.RawMessage `json:"geometry"`
		}
		if json.Unmarshal(raw, &feature) != nil {
			return routinggraph.ErrResponse
		}
		tx, e := coverageTx(ctx, s.coverage.db)
		if e != nil {
			return e
		}
		var valid, covered bool
		var vertices int
		e = tx.QueryRow(ctx, `WITH g AS (SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON($1::text),4326) v) SELECT coalesce(public.ST_IsValid(v) AND NOT public.ST_IsEmpty(v) AND public.ST_GeometryType(v) IN ('ST_Polygon','ST_MultiPolygon') AND public.ST_SRID(v)=4326,false),public.ST_NPoints(v),public.ST_Covers(public.ST_GeomFromEWKB($2),v) FROM g`, string(feature.Geometry), s.coverage.ewkb).Scan(&valid, &vertices, &covered)
		rollbackCoverage(tx)
		if e != nil {
			return ErrCoverageUnavailable
		}
		total += vertices
		if !valid || vertices < 4 || total > routinganalysis.PolygonVertexLimit {
			return routinggraph.ErrAnalysisProof
		}
		if !covered {
			return ErrOutsideCoverage
		}
	}
	return nil
}
