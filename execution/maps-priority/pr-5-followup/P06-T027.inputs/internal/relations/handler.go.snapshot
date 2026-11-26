package relations

import (
	"context"
	"errors"
	"net/http"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// CandidateHandler adapts the bounded domain to HTTP. The host must supply
// current trusted authority; request fields and headers never choose an actor.
// This handler is not mounted in the product before Java integration.
func CandidateHandler(analyzer *Analyzer, resolve func(*http.Request) Actor) http.Handler {
	return handler(analyzer, resolve, nil)
}

// CurrentHandler accepts only principals supplied by the in-process Java guard.
// AnalyzeIdentity checks the current Maps approval inside its own transaction.
func CurrentHandler(analyzer *Analyzer, resolve func(*http.Request) access.Identity) http.Handler {
	return handler(analyzer, nil, resolve)
}

func handler(analyzer *Analyzer, resolve func(*http.Request) Actor, current func(*http.Request) access.Identity) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/api/v1/spatial/relations", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		httpapi.Observe(r, httpapi.SpatialRelations)
		if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
			return
		}
		actor := Actor{}
		if resolve != nil {
			actor = resolve(r)
		}
		if actor.ID == "" && current == nil {
			httpapi.Fail(w, r, 401, "AUTHENTICATION_REQUIRED", "Authentication is required.")
			return
		}
		if !actor.Approved && current == nil {
			httpapi.Fail(w, r, 403, "FORBIDDEN", "Current approval is required.")
			return
		}
		if encoding := r.Header.Get("Content-Encoding"); encoding != "" && encoding != "identity" {
			httpapi.Fail(w, r, 415, "UNSUPPORTED_CONTENT_ENCODING", "Use an uncompressed JSON request.")
			return
		}
		var q Request
		if !httpapi.DecodeObjectLimit(w, r, &q, ByteLimit) {
			return
		}
		started := time.Now()
		var page Page
		var err error
		if current != nil {
			page, err = analyzer.AnalyzeIdentity(r.Context(), current(r), q)
		} else {
			page, err = analyzer.Analyze(r.Context(), actor, q)
		}
		if err != nil {
			status, code := 503, "SPATIAL_UNAVAILABLE"
			var issue *Issue
			if errors.As(err, &issue) {
				status, code = issue.Status, issue.Code
			}
			if errors.Is(err, context.DeadlineExceeded) {
				status, code = 504, "SPATIAL_TIMEOUT"
			}
			if errors.Is(err, context.Canceled) {
				status, code = 499, "REQUEST_CANCELLED"
			}
			if status >= 500 || status == 499 {
				httpapi.DependencyFailure(r.Context(), httpapi.SpatialRelationAnalysis, started, err)
			}
			httpapi.Fail(w, r, status, code, "Spatial analysis could not be completed.")
			return
		}
		httpapi.JSON(w, 200, page)
	})
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}
