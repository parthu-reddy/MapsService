// Package mapadmission adds Maps heavy-operation budgets at a trusted in-process
// principal boundary. It authenticates no credentials and grants no domain access.
package mapadmission

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"net/http"
	"path"
	"regexp"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type Operation string

const (
	Route     Operation = "route"
	Matrix    Operation = "matrix"
	Trace     Operation = "trace"
	Isochrone Operation = "isochrone"
	Optimise  Operation = "optimise"
	Elevation Operation = "elevation"
	Export    Operation = "export"
)

var operations = [...]Operation{Route, Matrix, Trace, Isochrone, Optimise, Elevation, Export}
var resourceID = regexp.MustCompile(`^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$`)

// EditorPrefix serves the same route operations to a verified actor only, on
// that actor's scoped budget. The public /api/v1/routes/ family stays anonymous.
const EditorPrefix = "/api/v1/editor-routes/"

// RoutePrefix is the public anonymous route-operation family.
const RoutePrefix = "/api/v1/routes/"

type Budget struct{ Network, Anonymous, Scoped int }

// Limiter takes one unit from bucket within the current window. It returns
// (0,nil) when admitted, (seconds until the window resets, nil) when refused,
// and an error when the decision cannot be made. Every instance serving the
// same clients must share one Limiter, or each instance grants a full budget.
type Limiter interface {
	Admit(ctx context.Context, bucket string, limit int) (int, error)
}

// Client returns the trusted, already-pseudonymous client key for r. It must
// come from an authenticated hop (the gateway over mutual TLS), never from a
// header an untrusted peer can set. An error refuses the request.
type Client func(*http.Request) (string, error)

type Policy struct {
	ResolveConcurrency int
	ResolveTimeout     time.Duration
	Budgets            map[Operation]Budget
	Limiter            Limiter
	Client             Client
}

// Resolve must consult the actual trusted current authority and operation scope.
// (nil,nil) explicitly means anonymous. An error must never become anonymous.
// The callback must honor its deadline; its in-flight count remains occupied
// until it returns. This interface specifies no Java wire protocol or token.
type Resolve func(context.Context, *http.Request, Operation) (access.Identity, error)

type handler struct {
	next      http.Handler
	resolve   Resolve
	timeout   time.Duration
	resolving chan struct{}
	budgets   map[Operation]Budget
	limiter   Limiter
	client    Client
}

var ErrPolicy = errors.New("invalid Maps admission policy")

// New wraps next. Policy values must be supplied explicitly; existing handler
// body/work/worker and authorization checks stay intact behind it.
func New(next http.Handler, policy Policy, resolve Resolve) (http.Handler, error) {
	if next == nil || resolve == nil || policy.Limiter == nil || policy.Client == nil || policy.ResolveConcurrency < 1 || policy.ResolveConcurrency > 256 || policy.ResolveTimeout <= 0 || policy.ResolveTimeout > 3*time.Second || len(policy.Budgets) != len(operations) {
		return nil, ErrPolicy
	}
	for _, operation := range operations {
		budget, ok := policy.Budgets[operation]
		if !ok || budget.Network < 1 || budget.Anonymous < 1 || budget.Scoped < 1 || budget.Network > 1000000 || budget.Anonymous > budget.Network || budget.Scoped > budget.Network {
			return nil, ErrPolicy
		}
	}
	budgets := make(map[Operation]Budget, len(operations))
	for _, operation := range operations {
		budgets[operation] = policy.Budgets[operation] // a later caller mutation cannot change admission
	}
	return &handler{next: next, resolve: resolve, timeout: policy.ResolveTimeout, resolving: make(chan struct{}, policy.ResolveConcurrency), budgets: budgets, limiter: policy.Limiter, client: policy.Client}, nil
}

// Classify reports the operation for a canonical path and whether it is the
// editor (scoped-only) family. Unmatched paths pass through untouched.
func Classify(name string) (Operation, bool, bool) {
	editor := strings.HasPrefix(name, EditorPrefix)
	route := name
	if editor {
		route = RoutePrefix + strings.TrimPrefix(name, EditorPrefix)
	}
	switch route {
	case "/api/v1/routes/calculate", "/api/v1/routes/directions":
		return Route, editor, true
	case "/api/v1/routes/matrix":
		return Matrix, editor, true
	case "/api/v1/routes/match":
		return Trace, editor, true
	case "/api/v1/routes/isochrones":
		return Isochrone, editor, true
	case "/api/v1/routes/optimise":
		return Optimise, editor, true
	case "/api/v1/routes/elevation":
		return Elevation, editor, true
	}
	if editor {
		return "", false, false
	}
	parts := strings.Split(name, "/")
	if len(parts) == 6 && parts[1] == "api" && parts[2] == "v1" && (parts[3] == "resources" || parts[3] == "areas") && resourceID.MatchString(parts[4]) && (parts[5] == "export" || parts[3] == "resources" && parts[5] == "export-jobs") {
		return Export, false, true
	}
	return "", false, false
}

// bucket names never contain an actor or client value: both are hashed.
func bucket(kind string, operation Operation, key string) string {
	h := sha256.Sum256([]byte(key))
	return kind + ":" + string(operation) + ":" + hex.EncodeToString(h[:])
}

func (h *handler) take(w http.ResponseWriter, r *http.Request, name string, limit int) bool {
	retry, err := h.limiter.Admit(r.Context(), name, limit)
	if err != nil {
		httpapi.DependencyFailure(r.Context(), httpapi.HeavyOperationResolve, time.Now(), err)
		httpapi.Fail(w, r, 503, "ADMISSION_UNAVAILABLE", "Operation admission is unavailable.")
		return false
	}
	if retry > 0 {
		w.Header().Set("Retry-After", strconv.Itoa(retry))
		httpapi.Fail(w, r, 429, "RATE_LIMITED", "The request budget is exhausted.")
		return false
	}
	return true
}

func (h *handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	operation, editor, matched := Classify(path.Clean(r.URL.Path))
	if !matched {
		h.next.ServeHTTP(w, r)
		return
	}
	w.Header().Set("Cache-Control", "private, no-store")
	w.Header().Add("Vary", "Cookie, Authorization")
	httpapi.Observe(r, httpapi.HeavyAdmission)
	if path.Clean(r.URL.Path) != r.URL.Path || r.URL.RawPath != "" || r.URL.EscapedPath() != r.URL.Path || r.URL.ForceQuery {
		httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Use the canonical operation path.")
		return
	}
	method := "POST"
	if operation == Export && !strings.HasSuffix(r.URL.Path, "/export-jobs") {
		method = "GET"
	}
	if !httpapi.Method(w, r, method) || httpapi.RejectQuery(w, r) {
		return
	}
	client, err := h.client(r)
	if err != nil || client == "" {
		httpapi.Fail(w, r, 503, "ADMISSION_UNAVAILABLE", "Operation admission is unavailable.")
		return
	}
	budget := h.budgets[operation]
	// The coarse per-client budget precedes authority lookup.
	if !h.take(w, r, bucket("network", operation, client), budget.Network) {
		return
	}
	select {
	case h.resolving <- struct{}{}:
	default:
		w.Header().Set("Retry-After", "1")
		httpapi.Fail(w, r, 429, "RATE_LIMITED", "Current authority lookup is busy.")
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), h.timeout)
	defer cancel()
	started := time.Now()
	principal, err := func() (access.Identity, error) {
		defer func() { <-h.resolving }()
		return h.resolve(ctx, r.WithContext(ctx), operation)
	}()
	if err == nil && principal != nil {
		principal, err = access.Current(ctx, principal)
	}
	if ctx.Err() != nil {
		err = ctx.Err()
	}
	if err == nil && principal == nil && editor {
		err = access.ErrUnauthenticated
	}
	if errors.Is(err, access.ErrOverloaded) {
		// The actor's identity admission is spent (the identity layer logged actor_admission/overloaded). It is the
		// actor's limit, not a lost dependency: answer it like a spent budget, with the identity layer's Retry-After.
		retry := 1
		var limited interface{ RetryAfterSeconds() int }
		if errors.As(err, &limited) && limited.RetryAfterSeconds() > 0 {
			retry = limited.RetryAfterSeconds()
		}
		w.Header().Set("Retry-After", strconv.Itoa(retry))
		httpapi.Fail(w, r, http.StatusTooManyRequests, "RATE_LIMITED", "The request budget is exhausted.")
		return
	}
	if err != nil {
		httpapi.DependencyFailure(ctx, httpapi.HeavyOperationResolve, started, err)
		status, code := 503, "AUTHORITY_UNAVAILABLE"
		if errors.Is(err, access.ErrDenied) {
			status, code = 403, "DENIED"
		} else if errors.Is(err, access.ErrUnauthenticated) {
			status, code = 401, "AUTHENTICATION_REQUIRED"
		}
		httpapi.Fail(w, r, status, code, "Current operation authority is unavailable.")
		return
	}
	if principal == nil {
		if !h.take(w, r, bucket("anonymous", operation, client), budget.Anonymous) {
			return
		}
	} else {
		issuer, subject, _, _ := principal.Authority()
		if issuer == "" || subject == "" || len(issuer) > 2048 || len(subject) > 2048 || strings.ContainsRune(issuer, '\x00') || strings.ContainsRune(subject, '\x00') {
			httpapi.DependencyFailure(ctx, httpapi.HeavyOperationResolve, started, access.ErrUnauthenticated)
			httpapi.Fail(w, r, 401, "AUTHENTICATION_REQUIRED", "Current operation authority is unavailable.")
			return
		}
		if !h.take(w, r, bucket("scoped", operation, issuer+"\x00"+subject), budget.Scoped) {
			return
		}
	}
	// Domain handlers still perform current resource ACL, body/complexity and
	// native concurrency checks. No identity headers are trusted or injected.
	h.next.ServeHTTP(w, r)
}
