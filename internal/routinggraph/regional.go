package routinggraph

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/url"
	"strings"
	"time"
)

// CountryEngineSlots is how many engine operations a country pool runs at once.
// It equals the Valhalla worker threads in deploy/compose.production.json
// (tests/deploy/test_national_services.py ties the two).
const CountryEngineSlots = 2

// RegionalDevelopment is explicitly separate from the synthetic legality gate.
// The trusted local host verifies the sealed regional source/graph inventory.
// Canaries prove this development composition only, never production legality.
type RegionalDevelopment struct {
	pool  *Pool
	lease Lease
}

func NewRegionalDevelopment(ctx context.Context, engine, graph string, smoke Profile, access map[string]map[string]string, verify func(context.Context) error) (*RegionalDevelopment, error) {
	return newSourceDevelopment(ctx, engine, graph, smoke, access, nil, verify)
}

// NewSourceDevelopment keeps per-edge original-source access guards for a disk-backed index.
// It does not admit a country or certify complete profile legality.
func NewSourceDevelopment(ctx context.Context, engine, graph string, smoke Profile, policy func(context.Context, string, string) (string, bool), verify func(context.Context) error) (*RegionalDevelopment, error) {
	if policy == nil {
		return nil, ErrInvalid
	}
	return newSourceDevelopment(ctx, engine, graph, smoke, nil, policy, verify)
}
func newSourceDevelopment(ctx context.Context, engine, graph string, smoke Profile, access map[string]map[string]string, policy func(context.Context, string, string) (string, bool), verify func(context.Context) error) (*RegionalDevelopment, error) {
	u, e := url.Parse(engine)
	if e != nil || u.Scheme != "http" || u.Host == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || u.Path != "" || !strings.HasPrefix(graph, "sha256:") || !digestPattern.MatchString(strings.TrimPrefix(graph, "sha256:")) || (policy == nil && len(access) == 0) || len(access) > 500000 || verify == nil {
		return nil, ErrInvalid
	}
	raw, _ := json.Marshal(smoke)
	if _, e = profile(raw); e != nil {
		return nil, e
	}
	h := sha256.Sum256(raw)
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.Proxy = nil
	transport.MaxConnsPerHost = 1
	transport.MaxIdleConnsPerHost = 1
	transport.ResponseHeaderTimeout = 3 * time.Second
	slots := 1
	if policy != nil {
		slots = CountryEngineSlots
		transport.MaxConnsPerHost = slots
		transport.MaxIdleConnsPerHost = slots
	}
	p := &Pool{manifest: Manifest{Release: graph, ProfileSHA: hex.EncodeToString(h[:])}, profile: smoke, base: engine, client: engineClient(transport, 4*time.Second), gate: make(chan struct{}, slots), regionalVerify: verify, regionalAccess: access}
	p.sourcePolicy = policy
	if policy != nil {
		p.countryBudget = true
		transport.ResponseHeaderTimeout = 12 * time.Second
		p.client.Timeout = 18 * time.Second
	}
	l, _ := p.Pin("")
	if _, e = l.Check(ctx); e != nil {
		p.Close()
		return nil, e
	}
	return &RegionalDevelopment{p, l}, nil
}
func (r *RegionalDevelopment) Close()                          { r.pool.Close() }
func (r *RegionalDevelopment) Check(ctx context.Context) error { _, e := r.lease.Check(ctx); return e }
func (r *RegionalDevelopment) QueueSnapshot() QueueSnapshot    { return r.pool.QueueSnapshot() }
func (r *RegionalDevelopment) Directions(ctx context.Context, points []Point, opt ProfileOptions) ([]Direction, error) {
	return r.lease.directionsConfigured(ctx, points, opt, false)
}

// Alternatives is Directions with up to two more routes, for two stops less than ShortRouteMetres apart. Three long
// routes would not fit the answer limit, so a longer request gets one route.
func (r *RegionalDevelopment) Alternatives(ctx context.Context, points []Point, opt ProfileOptions) ([]Direction, error) {
	return r.lease.directionsConfigured(ctx, points, opt, len(points) == 2 && straightMetres(points) < ShortRouteMetres)
}
func sourceAccess(tags map[string]string, profile string) string {
	v := tags["access"]
	keys := []string{"vehicle", "motor_vehicle", "motorcar"}
	switch profile {
	case "truck":
		keys = []string{"vehicle", "motor_vehicle", "hgv"}
	case "bicycle":
		keys = []string{"vehicle", "bicycle"}
	case "pedestrian":
		keys = []string{"foot"}
	}
	for _, k := range keys {
		if x, ok := tags[k]; ok {
			v = x
		}
	}
	for k := range tags {
		if strings.HasSuffix(k, ":conditional") {
			v = "unsupported_conditional"
		}
	}
	return v
}
