package edge

import (
	"context"
	"errors"
	"net/http"
	"net/http/httputil"
	"net/url"
	"path"
	"regexp"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/mapadmission"
	"mapsservice.local/maps/internal/platform/hop"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net"
)

// ClientHeader carries the gateway's keyed pseudonym of the end client. The edge
// listener accepts only the gateway's mutual-TLS certificate, so the header is
// set by a trusted hop; ApiGateway strips any inbound copy before setting it.
const ClientHeader = "X-Maps-Client"

var clientKey = regexp.MustCompile(`^[0-9a-f]{64}$`)

// TrustedClient reads ClientHeader. Exactly one well-formed value is required.
func TrustedClient(r *http.Request) (string, error) {
	values := r.Header.Values(ClientHeader)
	if len(values) != 1 || !clientKey.MatchString(values[0]) {
		return "", errors.New("trusted client key missing")
	}
	return values[0], nil
}

// HeavyPolicy is the adopted per-minute budget for every heavy operation:
// config/contracts/controls.v1.json process_budgets_per_minute (network 600,
// expensive_per_actor 60). Anonymous clients get the expensive budget per client.
func HeavyPolicy(limiter mapadmission.Limiter) mapadmission.Policy {
	p := mapadmission.Policy{ResolveConcurrency: 64, ResolveTimeout: 3 * time.Second, Budgets: map[mapadmission.Operation]mapadmission.Budget{}, Limiter: limiter, Client: TrustedClient}
	for _, op := range []mapadmission.Operation{mapadmission.Route, mapadmission.Matrix, mapadmission.Trace, mapadmission.Isochrone, mapadmission.Optimise, mapadmission.Elevation, mapadmission.Export} {
		p.Budgets[op] = mapadmission.Budget{Network: 600, Anonymous: 60, Scoped: 60}
	}
	return p
}

// heavyRoutes are the proxied route operations with the gateway's per-operation
// envelope limits. Public routes are anonymous; editor routes need a verified
// actor behind the guard and use that actor's scoped budget.
type heavyRoute struct {
	pattern string
	limit   int64
	editor  bool
}

const (
	pointBodyBytes = 4096
	batchBodyBytes = 1 << 20
)

var heavyRoutes = []heavyRoute{
	{"POST /api/v1/routes/calculate", pointBodyBytes, false},
	{"POST /api/v1/routes/directions", pointBodyBytes, false},
	{"POST /api/v1/routes/matrix", batchBodyBytes, false},
	{"POST /api/v1/routes/match", batchBodyBytes, false},
	{"POST /api/v1/routes/isochrones", batchBodyBytes, false},
	{"POST /api/v1/routes/optimise", batchBodyBytes, false},
	{"POST /api/v1/routes/elevation", batchBodyBytes, false},
	{"POST /api/v1/editor-routes/calculate", pointBodyBytes, true},
	{"POST /api/v1/editor-routes/directions", pointBodyBytes, true},
	{"POST /api/v1/editor-routes/matrix", batchBodyBytes, true},
	{"POST /api/v1/editor-routes/match", batchBodyBytes, true},
	{"POST /api/v1/editor-routes/isochrones", batchBodyBytes, true},
	{"POST /api/v1/editor-routes/optimise", batchBodyBytes, true},
	{"POST /api/v1/editor-routes/elevation", batchBodyBytes, true},
}

// routeReads are public capability documents proxied without admission.
var routeReads = []string{"GET /api/v1/routes/capabilities", "GET /api/v1/routes/analyses/capabilities"}

// declaredLimit is the header-only size refusal applied before the identity
// slot, the shared limiter and any authority lookup. It consumes no body.
func declaredLimit(r *http.Request) (int64, bool) {
	for _, route := range heavyRoutes {
		if method, p, _ := strings.Cut(route.pattern, " "); r.Method == method && r.URL.Path == p {
			return route.limit, true
		}
	}
	if operation, _, matched := mapadmission.Classify(r.URL.Path); matched && operation == mapadmission.Export && r.Method == http.MethodPost {
		return httpapi.EmptyBodyBytes, true
	}
	return 0, false
}

// HandlerWithHeavyAdmission puts every heavy operation behind one shared
// budget. Public /api/v1/routes/* (anonymous; the gateway strips credentials)
// and /api/v1/editor-routes/* (a verified Java actor, CSRF-guarded) are
// proxied to the routing upstream; exports continue to next on the same budget.
func HandlerWithHeavyAdmission(auth *identity.JavaAdapter, upstream *url.URL, next http.Handler) (http.Handler, error) {
	if auth == nil || next == nil {
		return nil, mapadmission.ErrPolicy
	}
	mux := http.NewServeMux()
	if upstream != nil {
		if upstream.Scheme != "http" && upstream.Scheme != "https" || upstream.Host == "" || upstream.Path != "" && upstream.Path != "/" || upstream.RawQuery != "" || upstream.User != nil {
			return nil, errors.New("invalid routing upstream")
		}
		proxy := routingProxy(upstream)
		for _, route := range heavyRoutes {
			limit := route.limit
			var h http.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if !httpapi.BoundBody(w, r, limit, limit) {
					return
				}
				proxy.ServeHTTP(w, r)
			})
			if route.editor {
				h = auth.GuardBody(h, limit)
			}
			mux.Handle(route.pattern, h)
		}
		for _, pattern := range routeReads {
			mux.Handle(pattern, proxy)
		}
	}
	mux.Handle("/", next)
	resolve := func(ctx context.Context, r *http.Request, _ mapadmission.Operation) (access.Identity, error) {
		p, err := auth.Resolve(r.WithContext(ctx))
		if err != nil {
			return nil, err
		}
		if _, subject, _, _ := p.Authority(); subject == "" {
			return nil, nil
		}
		return p, nil
	}
	admitted, err := mapadmission.New(mux, HeavyPolicy(auth.HeavyLimiter()), resolve)
	if err != nil {
		return nil, err
	}
	heavy := auth.Wrap(admitted)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// Only heavy operations take the shared admission path. Everything else,
		// including machine execution with its own peer rules, is untouched.
		_, _, matched := mapadmission.Classify(path.Clean(r.URL.Path))
		if !matched && !strings.HasPrefix(r.URL.Path, mapadmission.RoutePrefix) && !strings.HasPrefix(r.URL.Path, mapadmission.EditorPrefix) {
			next.ServeHTTP(w, r)
			return
		}
		if limit, ok := declaredLimit(r); ok && r.ContentLength > limit {
			w.Header().Set("Cache-Control", "private, no-store")
			httpapi.Fail(w, r, http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "The request body is unavailable.")
			return
		}
		heavy.ServeHTTP(w, r)
	}), nil
}

// routingProxy forwards to the routing upstream without any end-user
// credential or client pseudonym; editor paths map onto the same operations.
type proxyStartKey struct{}

func started(r *http.Request) time.Time {
	if t, ok := r.Context().Value(proxyStartKey{}).(time.Time); ok {
		return t
	}
	return time.Now()
}

func routingProxy(upstream *url.URL) http.Handler {
	proxy := reverseProxy(upstream)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		proxy.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), proxyStartKey{}, time.Now())))
	})
}

func reverseProxy(upstream *url.URL) *httputil.ReverseProxy {
	// Per-hop policy (hop.RoutingEngine): a 300 ms connect bound, one jittered retry
	// only for a replayable request that never reached the engine, and a breaker
	// that answers 503 at once while the engine is unreachable.
	base := &http.Transport{DialContext: (&net.Dialer{Timeout: 300 * time.Millisecond, KeepAlive: 30 * time.Second}).DialContext,
		MaxIdleConnsPerHost: 32, IdleConnTimeout: 90 * time.Second, ResponseHeaderTimeout: 25 * time.Second, DisableCompression: true}
	transport, err := hop.New(base, hop.RoutingEngine, hop.Logged(hop.RoutingEngine))
	if err != nil {
		panic(err) // the adopted policy is a constant
	}
	return &httputil.ReverseProxy{
		Transport: transport,
		Rewrite: func(pr *httputil.ProxyRequest) {
			pr.SetURL(upstream)
			pr.Out.URL.Path = mapadmission.RoutePrefix + strings.TrimPrefix(strings.TrimPrefix(pr.In.URL.Path, mapadmission.RoutePrefix), mapadmission.EditorPrefix)
			pr.Out.URL.RawPath = ""
			pr.Out.Host = upstream.Host
			for _, h := range []string{"Cookie", "Authorization", "X-CSRF-Token", ClientHeader, "Origin", "Referer"} {
				pr.Out.Header.Del(h)
			}
		},
		ModifyResponse: func(res *http.Response) error {
			res.Header.Del("Set-Cookie")
			// The edge's telemetry already set its own X-Request-ID; copying the routing
			// service's beside it would give the client two ids and break attribution.
			res.Header.Del("X-Request-ID")
			if strings.HasPrefix(res.Request.URL.Path, mapadmission.RoutePrefix) && res.Request.Method == http.MethodPost {
				res.Header.Set("Cache-Control", "private, no-store")
			}
			return nil
		},
		ErrorHandler: func(w http.ResponseWriter, r *http.Request, err error) {
			httpapi.DependencyFailure(r.Context(), httpapi.RoutingUpstream, started(r), err)
			if errors.Is(err, hop.ErrOpen) {
				w.Header().Set("Retry-After", "2")
			}
			httpapi.Fail(w, r, http.StatusServiceUnavailable, "ROUTING_UNAVAILABLE", "Routing is unavailable.")
		},
	}
}
