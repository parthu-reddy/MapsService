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
	"net/http"
	"net/http/httptest"
	"regexp"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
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
}

// Config joins one verified routing handler to immutable release descriptors.
// Probe must check the live graph, coverage read model, and profile gate. The
// handler remains responsible for route input validation and response semantics.
type Config struct {
	Manifest    releases.Manifest
	Descriptors map[string][]byte
	Context     Context
	Handler     http.Handler
	Probe       func(context.Context) error
}

type Adapter struct {
	refs    map[string]releases.Ref
	context Context
	handler http.Handler
	probe   func(context.Context) error
	hash    string
	closed  atomic.Bool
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
		}{1, c.ProfileGate, []string{"car", "truck", "bicycle", "pedestrian"}}),
	}, nil
}

func valid(c Context) bool {
	return releaseID.MatchString(c.GraphRelease) && releaseID.MatchString(c.ProfileRelease) &&
		releaseID.MatchString(c.CoverageSnapshot) && releaseID.MatchString(c.ProfileGate)
}

type capabilities struct {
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
	if a.closed.Load() || ctx.Err() != nil || a.probe(ctx) != nil || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	request := httptest.NewRequest(http.MethodGet, "http://release.invalid/api/v1/routes/capabilities", nil).WithContext(ctx)
	response := httptest.NewRecorder()
	a.handler.ServeHTTP(response, request)
	if response.Code != http.StatusOK || response.Body.Len() > 64<<10 {
		return releasepool.ErrUnavailable
	}
	var got capabilities
	if json.Unmarshal(response.Body.Bytes(), &got) != nil || got.Scope != "inactive_synthetic_validated_profiles" ||
		got.GraphRelease != a.context.GraphRelease ||
		got.CoverageSnapshot != a.context.CoverageSnapshot || got.ProfileGate != a.context.ProfileGate ||
		got.ProductionAdmitted || got.AccessPolicy != "source_guarded_private_denial_destination_endpoints_only" ||
		got.ETAModel != "static_model" || got.LiveTraffic || got.DepartureTime || !got.FerryExclusion ||
		len(got.TruckDimensions) != 4 || got.TruckDimensions[0] != "height_m" || got.TruckDimensions[1] != "width_m" ||
		got.TruckDimensions[2] != "length_m" || got.TruckDimensions[3] != "weight_kg" || len(got.Modes) != 6 {
		return releasepool.ErrUnavailable
	}
	want := map[string]bool{"car": true, "truck": true, "bicycle": true, "pedestrian": true, "motorcycle": false, "transit": false}
	for _, mode := range got.Modes {
		available, ok := want[mode.Profile]
		if !ok || available != mode.Available {
			return releasepool.ErrUnavailable
		}
		delete(want, mode.Profile)
	}
	if len(want) != 0 {
		return releasepool.ErrUnavailable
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
	a := &Adapter{refs: refs, context: c.Context, handler: c.Handler, probe: c.Probe, hash: digest(raw)}
	if err := a.check(ctx); err != nil {
		return nil, err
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
		if a.closed.Load() || r.Context().Err() != nil {
			w.Header().Set("Cache-Control", "no-store")
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		if r.URL.RawPath != "" || r.URL.RawQuery != "" || (r.URL.Path != "/capabilities" && r.URL.Path != "/directions") {
			http.NotFound(w, r)
			return
		}
		// Recheck the actual graph, coverage snapshot and profile certificate on
		// every public graph operation. A matching descriptor is not a readiness
		// cache, and a failed recheck never falls back to another set.
		if a.check(r.Context()) != nil {
			w.Header().Set("Cache-Control", "no-store")
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		req := r.Clone(r.Context())
		url := *r.URL
		url.Path = "/api/v1/routes" + r.URL.Path
		req.URL = &url
		a.handler.ServeHTTP(w, req)
	}), Close: func() { a.closed.Store(true) }}
}

func (a *Adapter) Release() string { return a.hash }
