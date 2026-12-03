package edge

import (
	"errors"
	"io"
	"mime"
	"net/http"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/releaseadmin"
	"mapsservice.local/maps/internal/releases"
)

// Request-body limits of the release administration routes. A prepared
// manifest and a catalogue bundle are bounded by their own strict decoders;
// every other command is one small JSON object.
const (
	ReleaseManifestBytes = releases.MaxManifestBytes
	CatalogueBundleBytes = catalogue.MaxBundleBytes
)

type releaseReview struct {
	ExpectedRevision int64  `json:"expected_revision"`
	Decision         string `json:"decision"`
	EvidenceSHA256   string `json:"evidence_sha256"`
}
type releaseSwitch struct {
	SHA256                 string `json:"sha256"`
	ExpectedActiveRevision int64  `json:"expected_active_revision"`
	Operation              string `json:"operation"`
}
type catalogueEnqueue struct {
	Kind             string `json:"kind"`
	ExpectedRevision int64  `json:"expected_revision"`
}
type catalogueStep struct {
	Action     string `json:"action"`
	Generation int    `json:"generation"`
}
type catalogueResolution struct {
	Review         catalogue.ReviewRef `json:"review"`
	DecisionSHA256 string              `json:"decision_sha256"`
}
type catalogueReview struct {
	ExpectedRevision int64 `json:"expected_revision"`
	catalogue.Decision
}
type catalogueSwitch struct {
	CandidateID            string `json:"candidate_id"`
	ExpectedActiveRevision int64  `json:"expected_active_revision"`
	Operation              string `json:"operation"`
}

// releaseFailure maps every store refusal to one fixed code. An unknown hash or
// candidate and one the caller may not see are both ErrNotFound in the stores,
// so they answer identically; no store message or input value is echoed.
func releaseFailure(w http.ResponseWriter, r *http.Request, stage string, started time.Time, err error) {
	status, code := http.StatusServiceUnavailable, "RELEASE_ADMIN_UNAVAILABLE"
	switch {
	case errors.Is(err, access.ErrUnauthenticated):
		status, code = http.StatusUnauthorized, "SIGN_IN_REQUIRED"
	case errors.Is(err, access.ErrDenied):
		status, code = http.StatusForbidden, "FORBIDDEN"
	case errors.Is(err, access.ErrNotFound):
		status, code = http.StatusNotFound, "NOT_FOUND"
	case errors.Is(err, access.ErrPreconditionRequired):
		status, code = http.StatusPreconditionRequired, "PRECONDITION_REQUIRED"
	case errors.Is(err, access.ErrStale):
		status, code = http.StatusConflict, "STALE_REVISION"
	case errors.Is(err, access.ErrIdempotencyConflict):
		status, code = http.StatusConflict, "IDEMPOTENCY_CONFLICT"
	case errors.Is(err, access.ErrConflict):
		status, code = http.StatusConflict, "CONFLICT"
	case errors.Is(err, releases.ErrInput), errors.Is(err, catalogue.ErrInput):
		status, code = http.StatusBadRequest, "INVALID_REQUEST"
	case errors.Is(err, releases.ErrGate), errors.Is(err, releases.ErrCompatibility), errors.Is(err, releases.ErrNativeRetired), errors.Is(err, catalogue.ErrGate):
		status, code = http.StatusConflict, "ADMISSION_REQUIRED"
	case errors.Is(err, catalogue.ErrState):
		status, code = http.StatusConflict, "STATE_CONFLICT"
	case errors.Is(err, releases.ErrQuota), errors.Is(err, catalogue.ErrQuota):
		status, code = http.StatusTooManyRequests, "QUOTA_EXCEEDED"
	}
	if status == http.StatusServiceUnavailable || status == http.StatusConflict && code == "ADMISSION_REQUIRED" {
		logger, request := httpapi.RequestDiagnostics(r.Context())
		logger.WarnContext(r.Context(), "release_admin_refused", "operation", "release_admin", "stage", stage, "request_id", request, "duration_seconds", time.Since(started).Seconds(), "error_kind", code)
	}
	httpapi.Fail(w, r, status, code, "The release operation was refused.")
}

// readExact reads a bounded application/json body for a store's own strict decoder.
func readExact(w http.ResponseWriter, r *http.Request, limit int64) ([]byte, bool) {
	if !httpapi.BoundBody(w, r, limit, limit) {
		return nil, false
	}
	media, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
	if err != nil || media != "application/json" {
		httpapi.Fail(w, r, 415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json.")
		return nil, false
	}
	raw, err := io.ReadAll(io.LimitReader(r.Body, limit+1))
	if err != nil || int64(len(raw)) > limit {
		httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "The request body could not be read.")
		return nil, false
	}
	return raw, true
}

// HandlerWithReleaseAdmin mounts release-set and layer-catalogue administration
// behind the current Java decision. Roles, MFA, owner separation, expected
// revisions and the audit actor are enforced by the stores from that decision;
// no request header, body field or path names an actor, file or URL.
func HandlerWithReleaseAdmin(auth *identity.JavaAdapter, admin *releaseadmin.Runtime, next http.Handler) http.Handler {
	if next == nil {
		next = HandlerWithIdentity(auth)
	}
	if auth == nil || admin == nil {
		return next
	}
	resolve := func(r *http.Request) access.Identity {
		p, err := auth.Resolve(r)
		if err != nil {
			return nil
		}
		return p
	}
	type operation func(http.ResponseWriter, *http.Request, access.Identity, string) (any, string, error)
	command := func(limit int64, op operation) http.Handler {
		return auth.GuardBody(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			httpapi.Observe(r, httpapi.ReleaseAdmin)
			started := time.Now()
			if httpapi.RejectQuery(w, r) {
				return
			}
			out, stage, err := op(w, r, resolve(r), r.Header.Get("Idempotency-Key"))
			if stage == "" {
				return // the operation already answered a malformed body
			}
			if err != nil {
				releaseFailure(w, r, stage, started, err)
				return
			}
			httpapi.JSON(w, http.StatusOK, out)
		}), limit)
	}
	decode := func(w http.ResponseWriter, r *http.Request, target any) bool {
		return httpapi.DecodeObject(w, r, target)
	}
	rs, cs := admin.Releases, admin.Catalogue
	mux := http.NewServeMux()
	// The advertised public map follows the active release pointer.
	mux.HandleFunc("/api/v1/capabilities", capabilities(rs.Current, admin.PublicURL))
	mux.Handle("POST /api/v1/releases/candidates", command(ReleaseManifestBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		raw, ok := readExact(w, r, ReleaseManifestBytes)
		if !ok {
			return nil, "", nil
		}
		m, err := releases.Decode(raw)
		if err != nil {
			return nil, "prepare", err
		}
		out, err := rs.Prepare(r.Context(), p, key, m)
		return out, "prepare", err
	}))
	mux.Handle("POST /api/v1/releases/candidates/{sha}/review", command(httpapi.ObjectBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		var body releaseReview
		if !decode(w, r, &body) {
			return nil, "", nil
		}
		if body.Decision != "admit" && body.Decision != "reject" {
			return nil, "review", releases.ErrInput
		}
		out, err := rs.Review(r.Context(), p, key, r.PathValue("sha"), body.ExpectedRevision, body.Decision == "admit", body.EvidenceSHA256)
		return out, "review", err
	}))
	mux.Handle("POST /api/v1/releases/active", command(httpapi.ObjectBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		var body releaseSwitch
		if !decode(w, r, &body) {
			return nil, "", nil
		}
		if body.Operation != "publish" && body.Operation != "revert" {
			return nil, "switch", releases.ErrInput
		}
		out, err := rs.Switch(r.Context(), p, key, body.SHA256, body.ExpectedActiveRevision, body.Operation == "revert")
		return out, "switch", err
	}))
	mux.Handle("POST /api/v1/catalogue/candidates", command(CatalogueBundleBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		raw, ok := readExact(w, r, CatalogueBundleBytes)
		if !ok {
			return nil, "", nil
		}
		b, err := catalogue.Decode(raw)
		if err != nil {
			return nil, "catalogue_create", err
		}
		out, err := cs.Create(r.Context(), p, key, b)
		return out, "catalogue_create", err
	}))
	mux.Handle("POST /api/v1/catalogue/candidates/{id}/jobs", command(httpapi.ObjectBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		var body catalogueEnqueue
		if !decode(w, r, &body) {
			return nil, "", nil
		}
		out, err := cs.Enqueue(r.Context(), p, key, r.PathValue("id"), body.Kind, body.ExpectedRevision)
		return out, "catalogue_enqueue", err
	}))
	mux.Handle("POST /api/v1/catalogue/candidates/{id}/jobs/{job}/steps", command(httpapi.ObjectBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		var body catalogueStep
		if !decode(w, r, &body) {
			return nil, "", nil
		}
		// Start, checkpoint and completion belong to the trusted worker
		// (catalogue.Worker.Dispatch), which binds the executed plan and its
		// evidence. A caller can only cancel or restart its own job.
		if body.Action != "cancel" && body.Action != "restart" {
			return nil, "catalogue_step", catalogue.ErrInput
		}
		out, err := cs.StepJob(r.Context(), p, key, r.PathValue("id"), r.PathValue("job"), catalogue.Step{Action: body.Action, Generation: body.Generation})
		return out, "catalogue_step", err
	}))
	mux.Handle("POST /api/v1/catalogue/candidates/{id}/jobs/{job}/reviews", command(httpapi.ObjectBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		var body catalogueResolution
		if !decode(w, r, &body) {
			return nil, "", nil
		}
		out, err := cs.ResolveReview(r.Context(), p, key, r.PathValue("id"), r.PathValue("job"), body.Review, body.DecisionSHA256)
		return out, "catalogue_resolve_review", err
	}))
	mux.Handle("POST /api/v1/catalogue/candidates/{id}/review", command(httpapi.ObjectBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		var body catalogueReview
		if !decode(w, r, &body) {
			return nil, "", nil
		}
		out, err := cs.Review(r.Context(), p, key, r.PathValue("id"), body.ExpectedRevision, body.Decision)
		return out, "catalogue_review", err
	}))
	mux.Handle("POST /api/v1/catalogue/active", command(httpapi.ObjectBytes, func(w http.ResponseWriter, r *http.Request, p access.Identity, key string) (any, string, error) {
		var body catalogueSwitch
		if !decode(w, r, &body) {
			return nil, "", nil
		}
		if body.Operation != "publish" && body.Operation != "revert" {
			return nil, "catalogue_switch", catalogue.ErrInput
		}
		out, err := cs.Switch(r.Context(), p, key, body.CandidateID, body.ExpectedActiveRevision, body.Operation == "revert")
		return out, "catalogue_switch", err
	}))
	reads := catalogue.Handler{Store: cs, Identity: resolve}
	// The active public catalogue is an anonymous read; every other read needs
	// a current identity and the stores' own role and ownership checks.
	mux.Handle("GET /api/v1/catalogue", auth.Wrap(reads))
	for _, route := range []string{"GET /api/v1/catalogue/candidates", "GET /api/v1/catalogue/reviews", "GET /api/v1/catalogue/candidates/{id}", "GET /api/v1/catalogue/candidates/{id}/jobs"} {
		mux.Handle(route, auth.Guard(reads))
	}
	mux.Handle("/", next)
	return mux
}
