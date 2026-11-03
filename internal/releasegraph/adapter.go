// Package releasegraph binds the existing verified routing candidate boundary
// to one immutable release-pool graph backend. It does not publish a release,
// install a graph, or mount a product route.
package releasegraph

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"math"
	"net/http"
	"net/http/httptest"
	"regexp"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/routinggraph"
)

var releaseID = regexp.MustCompile(`^sha256:[a-f0-9]{64}$`)

var kinds = []string{"graph", "profiles", "bindings", "controls"}

// Context is the exact routing state that an operator-owned candidate handler
// has already validated. All values are release identities, never URLs or
// caller-provided route parameters.
type Context struct {
	GraphRelease     string
	ProfileRelease   string
	CoverageSnapshot string
	ProfileGate      string
	ControlCatalogue string
	ControlCompiler  string
}

// Config joins one verified routing handler to immutable release descriptors.
// Probe returns the live pool's typed graph/smoke-profile proof. The handler
// checks coverage/profile-gate capabilities and owns route input validation.
type Config struct {
	Manifest    releases.Manifest
	Descriptors map[string][]byte
	Context     Context
	Handler     http.Handler
	Analysis    http.Handler
	Probe       func(context.Context) (routinggraph.Proof, error)
}

type Adapter struct {
	refs     map[string]releases.Ref
	context  Context
	handler  http.Handler
	analysis http.Handler
	probe    func(context.Context) (routinggraph.Proof, error)
	hash     string
	closed   atomic.Bool
	ordinary *operationGate
}

func digest(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func canonical(v any) []byte {
	raw, _ := json.Marshal(v)
	return raw
}

// DescriptorPayloads returns independent canonical payload copies for the four
// graph artifacts. The trusted build/admission path uses these bytes to create
// descriptors before Adapter construction; request handlers never accept them.
func DescriptorPayloads(c Context) (map[string][]byte, error) {
	if !valid(c) {
		return nil, releasepool.ErrContext
	}
	return map[string][]byte{
		"graph": canonical(struct {
			Version        int    `json:"version"`
			GraphRelease   string `json:"graph_release"`
			ProfileRelease string `json:"profile_release"`
		}{1, c.GraphRelease, c.ProfileRelease}),
		"profiles": canonical(struct {
			Version      int    `json:"version"`
			GraphRelease string `json:"graph_release"`
			ProfileGate  string `json:"profile_gate"`
		}{1, c.GraphRelease, c.ProfileGate}),
		"bindings": canonical(struct {
			Version          int    `json:"version"`
			GraphRelease     string `json:"graph_release"`
			CoverageSnapshot string `json:"coverage_snapshot"`
			ProfileGate      string `json:"profile_gate"`
		}{1, c.GraphRelease, c.CoverageSnapshot, c.ProfileGate}),
		"controls": canonical(struct {
			Version     int      `json:"version"`
			ProfileGate string   `json:"profile_gate"`
			Profiles    []string `json:"profiles"`
			Catalogue   string   `json:"catalog_sha256,omitempty"`
			Compiler    string   `json:"compiler_sha256,omitempty"`
		}{1, c.ProfileGate, []string{"car", "truck", "bicycle", "pedestrian"}, c.ControlCatalogue, c.ControlCompiler}),
	}, nil
}

func valid(c Context) bool {
	controls := c.ControlCatalogue == "" && c.ControlCompiler == "" || len(c.ControlCatalogue) == 64 && len(c.ControlCompiler) == 64 && releaseID.MatchString("sha256:"+c.ControlCatalogue) && releaseID.MatchString("sha256:"+c.ControlCompiler)
	return controls && releaseID.MatchString(c.GraphRelease) && releaseID.MatchString(c.ProfileRelease) &&
		releaseID.MatchString(c.CoverageSnapshot) && releaseID.MatchString(c.ProfileGate)
}

type capabilities struct {
	TypedControls *struct {
		Catalogue string `json:"catalog_sha256"`
		Compiler  string `json:"compiler_sha256"`
	} `json:"typed_controls"`
	Scope              string   `json:"scope"`
	GraphRelease       string   `json:"graph_release"`
	CoverageSnapshot   string   `json:"coverage_snapshot"`
	ProfileGate        string   `json:"profile_gate"`
	ProductionAdmitted bool     `json:"production_admitted"`
	AccessPolicy       string   `json:"access_policy"`
	ETAModel           string   `json:"eta_model"`
	LiveTraffic        bool     `json:"live_traffic"`
	DepartureTime      bool     `json:"departure_time"`
	FerryExclusion     bool     `json:"ferry_exclusion"`
	TruckDimensions    []string `json:"truck_dimensions"`
	Modes              []struct {
		Profile   string `json:"profile"`
		Available bool   `json:"available"`
	} `json:"modes"`
}

func (a *Adapter) check(ctx context.Context) error {
	id := releasepool.RequestCorrelation(ctx)
	if id == "" {
		id = correlation()
	}
	release, ok := a.ordinary.acquire(ctx)
	if !ok {
		graphFailure(ctx, id, "ordinary_admission", time.Now(), "ordinary_capacity_unavailable")
		return releasepool.ErrUnavailable
	}
	defer release()
	return a.checkWithID(ctx, id)
}

func (a *Adapter) checkWithID(ctx context.Context, id string) error {
	started := time.Now()
	fail := func(stage, cause string) error {
		graphFailure(ctx, id, stage, started, cause)
		return releasepool.ErrUnavailable
	}
	if a.closed.Load() || ctx.Err() != nil {
		return fail("context", "context_unavailable")
	}
	proof, err := a.probe(ctx)
	if err != nil || a.closed.Load() || ctx.Err() != nil {
		return fail("native_proof", "native_unavailable")
	}
	// This is the immutable pool smoke profile, not the per-mode profile
	// identity returned by a calculated route.
	if proof.GraphRelease != a.context.GraphRelease || proof.ProfileRelease != a.context.ProfileRelease ||
		proof.Status != "candidate_ready" || proof.ProductionAdmitted ||
		math.IsNaN(proof.CanaryMetres) || math.IsInf(proof.CanaryMetres, 0) || proof.CanaryMetres <= 0 {
		return fail("native_identity", "native_context_mismatch")
	}
	request := httptest.NewRequest(http.MethodGet, "http://release.invalid/api/v1/routes/capabilities", nil).WithContext(ctx)
	response := &buffer{header: make(http.Header), limit: 64 << 10}
	a.handler.ServeHTTP(response, request)
	if response.status != http.StatusOK || response.overflow {
		return fail("capabilities", "capabilities_unavailable")
	}
	var got capabilities
	if json.Unmarshal(response.body.Bytes(), &got) != nil || got.Scope != "inactive_synthetic_validated_profiles" ||
		got.GraphRelease != a.context.GraphRelease ||
		got.CoverageSnapshot != a.context.CoverageSnapshot || got.ProfileGate != a.context.ProfileGate ||
		got.ProductionAdmitted || got.AccessPolicy != "source_guarded_private_denial_destination_endpoints_only" ||
		got.ETAModel != "static_model" || got.LiveTraffic || got.DepartureTime || !got.FerryExclusion ||
		len(got.TruckDimensions) != 4 || got.TruckDimensions[0] != "height_m" || got.TruckDimensions[1] != "width_m" ||
		got.TruckDimensions[2] != "length_m" || got.TruckDimensions[3] != "weight_kg" || len(got.Modes) != 6 {
		return fail("capabilities", "capabilities_mismatch")
	}
	want := map[string]bool{"car": true, "truck": true, "bicycle": true, "pedestrian": true, "motorcycle": false, "transit": false}
	for _, mode := range got.Modes {
		available, ok := want[mode.Profile]
		if !ok || available != mode.Available {
			return fail("capabilities", "capabilities_mismatch")
		}
		delete(want, mode.Profile)
	}
	if len(want) != 0 {
		return fail("capabilities", "capabilities_mismatch")
	}
	if a.context.ControlCatalogue == "" {
		if got.TypedControls != nil {
			return fail("capabilities", "controls_context_mismatch")
		}
	} else if got.TypedControls == nil || got.TypedControls.Catalogue != a.context.ControlCatalogue || got.TypedControls.Compiler != a.context.ControlCompiler {
		return fail("capabilities", "controls_context_mismatch")
	}
	if a.closed.Load() || ctx.Err() != nil {
		return fail("context", "context_unavailable")
	}
	return nil
}

// New validates exact immutable descriptor payloads, current routing
// capabilities, and the supplied live probe before exposing a backend.
func New(parent context.Context, c Config) (*Adapter, error) {
	ctx, cancel := context.WithTimeout(parent, 15*time.Second)
	defer cancel()
	if !valid(c.Context) || c.Handler == nil || c.Probe == nil || len(c.Descriptors) != len(kinds) || c.Manifest.Validate() != nil {
		return nil, releasepool.ErrContext
	}
	raw, err := json.Marshal(c.Manifest)
	if err != nil {
		return nil, releasepool.ErrContext
	}
	manifest, err := releases.Decode(raw)
	if err != nil {
		return nil, releasepool.ErrContext
	}
	payloads, err := DescriptorPayloads(c.Context)
	if err != nil {
		return nil, err
	}
	refs := make(map[string]releases.Ref, len(kinds))
	for kind, payload := range payloads {
		descriptor, err := releases.DecodeArtifact(c.Descriptors[kind])
		if err != nil {
			return nil, releasepool.ErrContext
		}
		canonicalDescriptor := canonical(descriptor)
		ref := manifest.Components[kind]
		if descriptor.Kind != kind || descriptor.Release != ref.Release ||
			digest(c.Descriptors[kind]) != ref.SHA256 || !bytes.Equal(canonicalDescriptor, c.Descriptors[kind]) ||
			descriptor.PayloadSHA256 != digest(payload) {
			return nil, releasepool.ErrContext
		}
		for dependency, want := range descriptor.Requires {
			if manifest.Components[dependency] != want {
				return nil, releasepool.ErrContext
			}
		}
		refs[kind] = ref
	}
	// One bounded waiter may span brief scheduler jitter; native execution
	// remains single-operation and parent/endpoint deadlines are unchanged.
	a := &Adapter{refs: refs, context: c.Context, handler: c.Handler, analysis: c.Analysis, probe: c.Probe, hash: digest(raw), ordinary: newOperationGate(500*time.Millisecond, 5)}
	if err := a.check(ctx); err != nil {
		return nil, err
	}
	if a.analysis != nil && a.checkAnalysis(ctx) != nil {
		return nil, releasepool.ErrUnavailable
	}
	return a, nil
}

// Backend exposes only the two public candidate operations. It deliberately
// does not turn the owning routing handler into a general API proxy.
func (a *Adapter) Backend() releasepool.Backend {
	refs := make(map[string]releases.Ref, len(a.refs))
	for kind, ref := range a.refs {
		refs[kind] = ref
	}
	return releasepool.Backend{Components: refs, Probe: a.check, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		started := time.Now()
		id := releasepool.RequestCorrelation(r.Context())
		if id == "" {
			id = w.Header().Get("X-Request-ID")
		}
		if id == "" {
			id = correlation()
		}
		w.Header().Set("X-Request-ID", id)
		w.Header().Set("Cache-Control", "no-store")
		unavailable := func(stage, cause string) {
			graphFailure(r.Context(), id, stage, started, cause)
			w.WriteHeader(http.StatusServiceUnavailable)
		}
		if a.closed.Load() || r.Context().Err() != nil {
			unavailable("projection", "context_unavailable")
			return
		}
		handler := a.handler
		analysis := false
		switch r.URL.Path {
		case "/capabilities", "/directions":
		case "/analyses/capabilities", "/matrix", "/isochrones", "/match", "/optimise", "/elevation":
			analysis = true
			handler = a.analysis
		default:
			handler = nil
		}
		if r.URL.RawPath != "" || r.URL.RawQuery != "" || handler == nil {
			http.NotFound(w, r)
			return
		}
		req := r.Clone(r.Context())
		url := *r.URL
		url.Path = "/api/v1/routes" + r.URL.Path
		req.URL = &url
		if !analysis {
			release, ok := a.ordinary.acquire(r.Context())
			if !ok {
				graphFailure(r.Context(), id, "ordinary_admission", started, "ordinary_capacity_unavailable")
				if r.Context().Err() != nil {
					w.WriteHeader(http.StatusServiceUnavailable)
				} else {
					httpapi.Fail(w, r, http.StatusTooManyRequests, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
				}
				return
			}
			defer release()
			if a.closed.Load() || r.Context().Err() != nil {
				unavailable("projection", "context_unavailable")
				return
			}
		}
		// Let the owner validate once. Retain every byte until successful data
		// passes the full live proof; an outage must not mask grammar errors.
		out := &buffer{header: make(http.Header), limit: releasepool.MaxResponseBytes}
		handler.ServeHTTP(out, req)
		if out.overflow || out.status >= 300 && out.status < 400 {
			unavailable("projection", "response_rejected")
			return
		}
		if out.status == 0 || out.status >= 200 && out.status < 300 {
			if analysis && a.checkAnalysis(r.Context()) != nil {
				unavailable("analysis_capabilities", "analysis_context_unavailable")
				return
			}
			var checkError error
			if analysis {
				checkError = a.check(r.Context())
			} else {
				checkError = a.checkWithID(r.Context(), id)
			}
			if checkError != nil {
				w.WriteHeader(http.StatusServiceUnavailable)
				return
			}
		}
		if a.closed.Load() || r.Context().Err() != nil {
			unavailable("projection", "context_unavailable")
			return
		}
		for _, name := range []string{"Content-Type", "Allow"} {
			if value := out.header.Get(name); value != "" {
				w.Header().Set(name, value)
			}
		}
		status := out.status
		if status == 0 {
			status = http.StatusOK
		}
		w.WriteHeader(status)
		_, _ = w.Write(out.body.Bytes())
	}), Close: func() { a.closed.Store(true) }}
}

func (a *Adapter) Release() string { return a.hash }

// The owner and the outer coordinator have their own budgets; this buffer also
// bounds direct adapter calls and refuses all bytes after an oversized write.
type buffer struct {
	header        http.Header
	body          bytes.Buffer
	status, limit int
	overflow      bool
}

func (b *buffer) Header() http.Header { return b.header }
func (b *buffer) WriteHeader(status int) {
	if b.status == 0 && status >= 200 {
		b.status = status
	}
}
func (b *buffer) Write(raw []byte) (int, error) {
	if b.overflow || len(raw) > b.limit-b.body.Len() {
		b.overflow = true
		return 0, releasepool.ErrUnavailable
	}
	if b.status == 0 {
		b.status = http.StatusOK
	}
	return b.body.Write(raw)
}
