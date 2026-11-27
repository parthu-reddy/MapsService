package routingcontrols

import (
	"context"
	"errors"
	"fmt"
	"mime"
	"net/http"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Commands is the existing transactional control store boundary. It grants no
// authority: each command rechecks the trusted principal and current grants.
type Commands interface {
	Propose(context.Context, access.Identity, string, Rule) (access.Receipt, error)
	Revise(context.Context, access.Identity, string, string, int64, Rule) (access.Receipt, error)
	Approve(context.Context, access.Identity, string, string, int64) (access.Receipt, error)
	Withdraw(context.Context, access.Identity, string, string, int64) (access.Receipt, error)
}

// ControlETag binds the strong precondition to this control and revision.
func ControlETag(id string, revision int64) string {
	return fmt.Sprintf(`"control:%s:%d"`, id, revision)
}
func controlPrecondition(id, tag string) (int64, error) {
	if tag == "" {
		return 0, access.ErrPreconditionRequired
	}
	prefix := `"control:` + id + ":"
	if !strings.HasPrefix(tag, prefix) || !strings.HasSuffix(tag, `"`) {
		return 0, access.ErrStale
	}
	value := strings.TrimSuffix(strings.TrimPrefix(tag, prefix), `"`)
	revision, err := strconv.ParseInt(value, 10, 64)
	if err != nil || revision < 1 || strconv.FormatInt(revision, 10) != value {
		return 0, access.ErrStale
	}
	return revision, nil
}

// CandidateHandler exposes only typed domain commands. The hosting application
// supplies its verified context principal and shared CSRF/origin/quota controls.
// No product binary mounts this adapter before the Java integration gates pass.
func CandidateHandler(commands Commands, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Body != nil {
			defer r.Body.Close()
		}
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		httpapi.Observe(r, httpapi.RoutingControlOperation)
		started := time.Now()
		fail := func(err error) {
			status, code := 503, "CONTROL_UNAVAILABLE"
			switch {
			case errors.Is(err, access.ErrUnauthenticated):
				status, code = 401, "AUTHENTICATION_REQUIRED"
			case errors.Is(err, access.ErrNotFound), errors.Is(err, access.ErrDenied):
				status, code = 404, "NOT_FOUND"
			case errors.Is(err, ErrSelfApproval):
				status, code = 403, "CONTROL_SELF_APPROVAL_FORBIDDEN"
			case errors.Is(err, access.ErrPreconditionRequired):
				status, code = 428, "PRECONDITION_REQUIRED"
			case errors.Is(err, access.ErrStale):
				status, code = 412, "STALE_REVISION"
			case errors.Is(err, access.ErrIdempotencyConflict):
				status, code = 409, "IDEMPOTENCY_CONFLICT"
			case errors.Is(err, ErrConflict):
				status, code = 409, "CONTROL_CONFLICT"
			case errors.Is(err, ErrGraph):
				status, code = 409, "CONTROL_GRAPH_INCOMPATIBLE"
			case errors.Is(err, ErrUnsupported):
				status, code = 422, "UNSUPPORTED_ROUTING_CONTROL"
			case errors.Is(err, ErrLimit):
				status, code = 422, "CONTROL_TOO_COMPLEX"
			case errors.Is(err, ErrValueRange):
				status, code = 422, "INVALID_ROUTING_CONTROL"
			case errors.Is(err, ErrInput):
				status, code = 400, "INVALID_ROUTING_CONTROL"
			case errors.Is(err, context.DeadlineExceeded):
				status, code = 504, "CONTROL_TIMEOUT"
			case errors.Is(err, context.Canceled):
				status, code = 499, "REQUEST_CANCELLED"
			}
			if status >= 500 || status == 499 {
				httpapi.DependencyFailure(r.Context(), httpapi.RoutingControlMutation, started, err)
			}
			httpapi.Fail(w, r, status, code, "The routing control command could not be completed.")
		}
		const base = "/api/v1/routing-controls"
		if r.URL.Path != base && !strings.HasPrefix(r.URL.Path, base+"/") {
			httpapi.NotFound(w, r)
			return
		}
		if httpapi.RejectQuery(w, r) {
			return
		}
		suffix := strings.TrimPrefix(r.URL.Path, base)
		var parts []string
		if suffix != "" {
			parts = strings.Split(strings.TrimPrefix(suffix, "/"), "/")
		}
		method := http.MethodPost
		if len(parts) == 1 {
			method = http.MethodPut
		}
		if len(parts) > 2 || len(parts) > 0 && !uuid.MatchString(parts[0]) || len(parts) == 2 && parts[1] != "approve" && parts[1] != "withdraw" {
			httpapi.NotFound(w, r)
			return
		}
		if !httpapi.Method(w, r, method) {
			return
		}
		limit := int64(MaxBytes)
		if len(parts) == 2 {
			limit = 4096
		}
		if !httpapi.BoundBody(w, r, limit, limit) {
			return
		}
		media, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
		if err != nil || media != "application/json" {
			httpapi.Fail(w, r, 415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json.")
			return
		}
		var p access.Identity
		if resolve != nil {
			p = resolve(r)
		}
		if p == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		key := r.Header.Get("Idempotency-Key")
		if !commandKeyPattern.MatchString(key) {
			fail(ErrInput)
			return
		}
		expected := int64(0)
		if len(parts) > 0 {
			expected, err = controlPrecondition(parts[0], r.Header.Get("If-Match"))
			if err != nil {
				fail(err)
				return
			}
		}
		var rule Rule
		if len(parts) < 2 {
			rule, err = DecodeRule(r.Body)
		} else {
			var empty struct{}
			if !httpapi.DecodeObjectLimit(w, r, &empty, 4096) {
				return
			}
		}
		if err != nil {
			fail(err)
			return
		}
		if commands == nil {
			fail(access.ErrUnavailable)
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
		defer cancel()
		var receipt access.Receipt
		switch {
		case len(parts) == 0:
			receipt, err = commands.Propose(ctx, p, key, rule)
		case len(parts) == 1:
			receipt, err = commands.Revise(ctx, p, parts[0], key, expected, rule)
		case parts[1] == "approve":
			receipt, err = commands.Approve(ctx, p, parts[0], key, expected)
		case parts[1] == "withdraw":
			receipt, err = commands.Withdraw(ctx, p, parts[0], key, expected)
		}
		if err != nil {
			fail(err)
			return
		}
		w.Header().Set("ETag", ControlETag(receipt.ResourceID, receipt.Revision))
		httpapi.JSON(w, 200, receipt)
	})
}
