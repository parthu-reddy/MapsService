// Package mapadmission adds Maps heavy-operation budgets at a trusted in-process
// principal boundary. It authenticates no credentials and grants no domain access.
package mapadmission

import (
	"context"
	"errors"
	"net/http"
	"path"
	"regexp"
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

type Budget struct{ Network, Anonymous, Scoped int }
type Policy struct {
	Window                         time.Duration
	MaxBuckets, ResolveConcurrency int
	ResolveTimeout                 time.Duration
	Budgets                        map[Operation]Budget
}

// Resolve must consult the actual trusted current authority and operation scope.
// (nil,nil) explicitly means anonymous. An error must never become anonymous.
// The callback must honor its deadline; its in-flight count remains occupied
// until it returns. This interface specifies no Java wire protocol or token.
type Resolve func(context.Context, *http.Request, Operation) (access.Identity, error)
type limits struct{ network, anonymous, scoped *httpapi.Controls }
type handler struct {
	next      http.Handler
	resolve   Resolve
	timeout   time.Duration
	resolving chan struct{}
	limits    map[Operation]limits
}

// New is opt-in composition. Existing public handlers and their body/work/worker
// and authorization checks stay intact. Policy values must be supplied explicitly;
// this adapter does not adopt a rated workload or distributed quota service.
func New(next http.Handler, policy Policy, resolve Resolve) (http.Handler, error) {
	if next == nil || resolve == nil || policy.Window <= 0 || policy.Window > 24*time.Hour || policy.MaxBuckets < 1 || policy.MaxBuckets > 4096 || policy.ResolveConcurrency < 1 || policy.ResolveConcurrency > 256 || policy.ResolveTimeout <= 0 || policy.ResolveTimeout > 3*time.Second || len(policy.Budgets) != len(operations) {
		return nil, errors.New("invalid Maps admission policy")
	}
	h := &handler{next: next, resolve: resolve, timeout: policy.ResolveTimeout, resolving: make(chan struct{}, policy.ResolveConcurrency), limits: map[Operation]limits{}}
	for _, operation := range operations {
		budget, ok := policy.Budgets[operation]
		if !ok || budget.Network < 1 || budget.Anonymous < 1 || budget.Scoped < 1 || budget.Network > 1000000 || budget.Anonymous > budget.Network || budget.Scoped > budget.Network {
			return nil, errors.New("invalid Maps operation budget")
		}
		makeControls := func(network, actor int) *httpapi.Controls {
			p := httpapi.DefaultControlPolicy("")
			p.Network = network
			p.Actor = actor
			p.Expensive = actor
			p.Window = policy.Window
			p.MaxBuckets = policy.MaxBuckets
			return httpapi.NewControls(p)
		}
		h.limits[operation] = limits{makeControls(budget.Network, budget.Scoped), makeControls(budget.Anonymous, budget.Scoped), makeControls(budget.Network, budget.Scoped)}
	}
	return h, nil
}

func classify(name string) (Operation, bool) {
	switch name {
	case "/api/v1/routes/calculate", "/api/v1/routes/directions":
		return Route, true
	case "/api/v1/routes/matrix":
		return Matrix, true
	case "/api/v1/routes/match":
		return Trace, true
	case "/api/v1/routes/isochrones":
		return Isochrone, true
	case "/api/v1/routes/optimise":
		return Optimise, true
	case "/api/v1/routes/elevation":
		return Elevation, true
	}
	parts := strings.Split(name, "/")
	if len(parts) == 6 && parts[1] == "api" && parts[2] == "v1" && (parts[3] == "resources" || parts[3] == "areas") && resourceID.MatchString(parts[4]) && (parts[5] == "export" || parts[3] == "resources" && parts[5] == "export-jobs") {
		return Export, true
	}
	return "", false
}

func (h *handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	operation, matched := classify(path.Clean(r.URL.Path))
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
	l := h.limits[operation]
	if !l.network.AdmitNetwork(w, r) {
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
		if !l.anonymous.AdmitNetwork(w, r) {
			return
		}
	} else {
		issuer, subject, _, _ := principal.Authority()
		if issuer == "" || subject == "" || len(issuer) > 2048 || len(subject) > 2048 || strings.ContainsRune(issuer, '\x00') || strings.ContainsRune(subject, '\x00') {
			httpapi.DependencyFailure(ctx, httpapi.HeavyOperationResolve, started, access.ErrUnauthenticated)
			httpapi.Fail(w, r, 401, "AUTHENTICATION_REQUIRED", "Current operation authority is unavailable.")
			return
		}
		if !l.scoped.AdmitActor(w, r, issuer, subject) {
			return
		}
	}
	// Domain handlers still perform current resource ACL, body/complexity and
	// native concurrency checks. No identity headers are trusted or injected.
	h.next.ServeHTTP(w, r)
}
