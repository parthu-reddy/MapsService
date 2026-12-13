package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/url"
	"os"
	"sync/atomic"
	"time"
)

// Pool has one immutable graph and one process-owned engine. Candidate selection
// happens by choosing a new Pool; an existing lease cannot silently change graph.
// The supervisor binds the engine to this read-only bundle. URL alone is not an
// authenticated statement of which files a separately managed engine loaded.
type Pool struct {
	root           *os.Root
	manifest       Manifest
	profile        Profile
	base           string
	client         *http.Client
	gate           chan struct{}
	regionalVerify func(context.Context) error
	regionalAccess map[string]map[string]string
	countryBudget  bool
	sourcePolicy   func(context.Context, string, string) (string, bool)
	checkWaiters   atomic.Int64
	slotWaiters    atomic.Int64
}

// SlotWait bounds how long a country route or path trace waits for an engine slot
// before answering ErrBusy (429 ROUTING_BUSY). Other pools refuse a busy slot at once.
const SlotWait = 250 * time.Millisecond

// acquire takes an engine slot for one route or trace operation.
func (p *Pool) acquire(ctx context.Context) bool {
	select {
	case p.gate <- struct{}{}:
		return true
	default:
	}
	if !p.countryBudget {
		return false
	}
	p.slotWaiters.Add(1)
	defer p.slotWaiters.Add(-1)
	timer := time.NewTimer(SlotWait)
	defer timer.Stop()
	select {
	case p.gate <- struct{}{}:
		return true
	case <-timer.C:
		return false
	case <-ctx.Done():
		return false
	}
}
func (p *Pool) release() { <-p.gate }

// QueueSnapshot measures the process-owned admission boundary. Pending checks
// wait for an engine slot; country routes and traces wait at most SlotWait
// (WaitingOperations); other operations reject a busy slot rather than enqueue.
// It does not describe Valhalla's internal stages.
type QueueSnapshot struct {
	Capacity          int   `json:"capacity"`
	InFlight          int   `json:"in_flight"`
	PendingChecks     int64 `json:"pending_checks"`
	WaitingOperations int64 `json:"waiting_operations"`
}

func (p *Pool) QueueSnapshot() QueueSnapshot {
	if p == nil {
		return QueueSnapshot{}
	}
	return QueueSnapshot{Capacity: cap(p.gate), InFlight: len(p.gate), PendingChecks: p.checkWaiters.Load(), WaitingOperations: p.slotWaiters.Load()}
}

type Lease struct {
	pool           *Pool
	GraphRelease   string `json:"graph_release"`
	ProfileRelease string `json:"profile_release"`
}
type Proof struct {
	GraphRelease       string  `json:"graph_release"`
	ProfileRelease     string  `json:"profile_release"`
	Status             string  `json:"status"`
	CanaryMetres       float64 `json:"canary_metres"`
	ProductionAdmitted bool    `json:"production_admitted"`
}

func New(ctx context.Context, root *os.Root, engine string) (*Pool, error) {
	u, err := url.Parse(engine)
	if err != nil || u.Scheme != "http" || u.Host == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || (u.Path != "" && u.Path != "/") {
		return nil, ErrInvalid
	}
	m, err := Verify(ctx, root)
	if err != nil {
		return nil, err
	}
	raw, err := Read(root, "profile.json", MetadataLimit)
	if err != nil {
		return nil, err
	}
	p, err := profile(raw)
	if err != nil {
		return nil, err
	}
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.Proxy = nil
	transport.MaxConnsPerHost = 1
	transport.MaxIdleConnsPerHost = 1
	transport.ResponseHeaderTimeout = time.Second
	transport.DisableCompression = true
	client := &http.Client{Transport: transport, Timeout: 2 * time.Second, CheckRedirect: func(_ *http.Request, _ []*http.Request) error { return http.ErrUseLastResponse }}
	return &Pool{root: root, manifest: m, profile: p, base: u.Scheme + "://" + u.Host, client: client, gate: make(chan struct{}, 1)}, nil
}
func (p *Pool) Close() { p.client.CloseIdleConnections() }
func (p *Pool) Pin(expected string) (Lease, error) {
	if expected != "" && expected != p.manifest.Release {
		return Lease{}, ErrStale
	}
	return Lease{pool: p, GraphRelease: p.manifest.Release, ProfileRelease: "sha256:" + p.manifest.ProfileSHA}, nil
}
func (p *Pool) request(ctx context.Context, endpoint string, body []byte, out any) error {
	method := "GET"
	if body != nil {
		method = "POST"
	}
	req, err := http.NewRequestWithContext(ctx, method, p.base+endpoint, bytes.NewReader(body))
	if err != nil {
		return ErrUnavailable
	}
	req.Header.Set("Content-Type", "application/json")
	response, err := p.client.Do(req)
	if err != nil {
		return ErrUnavailable
	}
	defer response.Body.Close()
	if response.StatusCode != 200 {
		return ErrUnavailable
	}
	raw, err := io.ReadAll(io.LimitReader(response.Body, MetadataLimit+1))
	if err != nil || len(raw) > MetadataLimit || json.Unmarshal(raw, out) != nil {
		return ErrUnavailable
	}
	return nil
}
func (l Lease) Check(parent context.Context) (proof Proof, err error) {
	started := time.Now()
	stage := "lease"
	defer func() {
		if err != nil && l.pool != nil && l.pool.regionalVerify != nil {
			slog.Error("regional_graph_check_failed", "operation", "regional_graph_check", "stage", stage, "run_id", l.GraphRelease, "duration_seconds", time.Since(started).Seconds(), "error_kind", "graph_or_dependency_unavailable")
		}
	}()

	p := l.pool
	if p == nil {
		return Proof{}, ErrUnavailable
	}
	if l.GraphRelease != p.manifest.Release || l.ProfileRelease != "sha256:"+p.manifest.ProfileSHA {
		return Proof{}, ErrStale
	}
	ctx, cancel := context.WithTimeout(parent, 2*time.Second)
	defer cancel()
	// Try the slot before registering a pending check. This keeps ordinary
	// uncontended calls out of the queue count. Existing deadlines are unchanged.
	select {
	case p.gate <- struct{}{}:
		defer func() { <-p.gate }()
	default:
		p.checkWaiters.Add(1)
		select {
		case p.gate <- struct{}{}:
			p.checkWaiters.Add(-1)
			defer func() { <-p.gate }()
		case <-ctx.Done():
			p.checkWaiters.Add(-1)
			return Proof{}, ErrUnavailable
		}
	}
	stage = "artifact_integrity"
	m, err := p.verify(ctx)
	if err != nil || m.Release != l.GraphRelease {
		return Proof{}, ErrUnavailable
	}
	var status struct {
		Version  string `json:"version"`
		HasTiles bool   `json:"has_tiles"`
	}
	stage = "native_status"
	if p.request(ctx, "/status", []byte(`{"verbose":true}`), &status) != nil || status.Version != EngineVersion || !status.HasTiles {
		return Proof{}, ErrUnavailable
	}
	locations := []map[string]any{}
	for _, point := range p.profile.Locations {
		locations = append(locations, map[string]any{"lon": point.Lon, "lat": point.Lat, "radius": 50, "search_cutoff": 50})
	}
	body, _ := json.Marshal(map[string]any{"locations": locations, "costing": "auto", "costing_options": map[string]any{"auto": map[string]any{"use_highways": p.profile.UseHighways}}, "units": "kilometers"})
	var route struct {
		Trip struct {
			Status  *int   `json:"status"`
			Units   string `json:"units"`
			Summary struct {
				Length float64 `json:"length"`
				Time   float64 `json:"time"`
			} `json:"summary"`
			Legs []struct {
				Shape string `json:"shape"`
			} `json:"legs"`
		} `json:"trip"`
	}
	stage = "native_canary"
	if p.request(ctx, "/route", body, &route) != nil {
		return Proof{}, ErrUnavailable
	}
	stage = "canary_response"
	trip := route.Trip
	metres := trip.Summary.Length * 1000
	if trip.Status == nil || *trip.Status != 0 || trip.Units != "kilometers" || !finite(metres) || metres < p.profile.MinMetres || metres > p.profile.MaxMetres || !finite(trip.Summary.Time) || trip.Summary.Time <= 0 || len(trip.Legs) != 1 || !canaryShape(trip.Legs[0].Shape, p.profile.Locations) {
		return Proof{}, ErrUnavailable
	}
	if ctx.Err() != nil {
		return Proof{}, ErrUnavailable
	}
	return Proof{GraphRelease: l.GraphRelease, ProfileRelease: l.ProfileRelease, Status: "candidate_ready", CanaryMetres: metres, ProductionAdmitted: false}, nil
}

// Handler is an internal candidate probe, deliberately separate from product
// readiness. It never activates releases or exposes a route calculation API.
func Handler(pool *Pool) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"status":"live"}`))
	})
	mux.HandleFunc("GET /readyz", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Type", "application/json")
		var proof Proof
		err := ErrUnavailable
		if pool != nil {
			l, _ := pool.Pin("")
			proof, err = l.Check(r.Context())
		}
		if err != nil {
			w.WriteHeader(503)
			_ = json.NewEncoder(w).Encode(map[string]string{"code": "GRAPH_UNAVAILABLE", "status": "candidate_unavailable"})
			return
		}
		_ = json.NewEncoder(w).Encode(proof)
	})
	return mux
}

func (p *Pool) verify(ctx context.Context) (Manifest, error) {
	if p.regionalVerify != nil {
		if err := p.regionalVerify(ctx); err != nil {
			return Manifest{}, ErrUnavailable
		}
		return p.manifest, nil
	}
	return Verify(ctx, p.root)
}
