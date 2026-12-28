package graphupgrade

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"log/slog"
	"math"
	"os"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/roadnative"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
)

// NativeCatalog is supplied by the trusted host, never by a browser. Bridge
// must come from roadnative.Import against this exact immutable engine lease.
// Descriptors bind the decoded native payloads to the admitted release registry.
type NativeCatalog struct {
	Lease                              routinggraph.Lease
	Bridge                             *roadnative.Bridge
	GraphDescriptor, ProfileDescriptor []byte
}

// NativePayloads supplies canonical build-side payloads, not source admission.
// The mode-specific profile and catalogue are distinct from the pool smoke profile.
func NativePayloads(lease routinggraph.Lease, bridge *roadnative.Bridge) (map[string][]byte, error) {
	if bridge == nil || bridge.Catalog() == nil {
		return nil, ErrInput
	}
	var c roads.CatalogDocument
	if json.Unmarshal(bridge.Catalog().JSON(), &c) != nil || c.Graph != lease.GraphRelease || lease.ProfileRelease == "" {
		return nil, releases.ErrCompatibility
	}
	graph, _ := json.Marshal(struct {
		Version int    `json:"version"`
		Graph   string `json:"graph_release"`
		Smoke   string `json:"smoke_profile_release"`
		Source  string `json:"source_sha256"`
	}{1, c.Graph, lease.ProfileRelease, c.SourceSHA256})
	profile, _ := json.Marshal(struct {
		Version int    `json:"version"`
		Graph   string `json:"graph_release"`
		Profile string `json:"profile_release"`
		Catalog string `json:"catalog_sha256"`
	}{1, c.Graph, c.Profile, bridge.Catalog().Hash()})
	return map[string][]byte{"graph": graph, "profiles": profile}, nil
}

type nativePin struct {
	graph, profile              releases.Ref
	graphID, profileID, catalog string
	check                       func(context.Context) (routinggraph.Proof, error)
	smoke                       string
}
type nativeBinding struct{ pins [2]nativePin }

var nativeLog = slog.New(slog.NewJSONHandler(os.Stderr, nil))

func nativeFailure(ctx context.Context, started time.Time, stage, kind string) error {
	if ctx.Err() == context.DeadlineExceeded {
		kind = "deadline_exceeded"
	} else if ctx.Err() != nil {
		kind = "context_canceled"
	}
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	nativeLog.ErrorContext(ctx, "graph_upgrade_native_failure", "operation", "graph_upgrade_native", "stage", stage,
		"request_id", hex.EncodeToString(entropy[:]), "duration_seconds", max(0, time.Since(started).Seconds()), "error_kind", kind)
	return access.ErrUnavailable
}

func decodeNative(input NativeCatalog) (nativePin, error) {
	payloads, err := NativePayloads(input.Lease, input.Bridge)
	if err != nil {
		return nativePin{}, err
	}
	refs := map[string]releases.Ref{}
	for kind, raw := range map[string][]byte{"graph": input.GraphDescriptor, "profiles": input.ProfileDescriptor} {
		d, err := releases.DecodeArtifact(raw)
		canonical, _ := json.Marshal(d)
		if err != nil || !bytes.Equal(raw, canonical) || d.Kind != kind || d.PayloadSHA256 != digest.Hex(payloads[kind]) {
			return nativePin{}, releases.ErrCompatibility
		}
		refs[kind] = releases.Ref{Release: d.Release, SHA256: digest.Hex(raw)}
	}
	var c roads.CatalogDocument
	_ = json.Unmarshal(input.Bridge.Catalog().JSON(), &c)
	return nativePin{refs["graph"], refs["profiles"], c.Graph, c.Profile, input.Bridge.Catalog().Hash(), input.Lease.Check, input.Lease.ProfileRelease}, nil
}

// NewNative binds both real native catalogues to the existing queue. It does
// not register catalogues, approve releases, infer road identity or own engines.
// The host keeps the immutable bundles/engines alive until mutation work drains.
// Historical reads and owner cancellation remain possible after engine retirement.
func NewNative(ctx context.Context, db access.Beginner, admission Admission, source, target NativeCatalog) (Store, error) {
	started := time.Now()
	if db == nil || admission == nil {
		return Store{}, ErrInput
	}
	a, err := decodeNative(source)
	if err != nil {
		nativeFailure(ctx, started, "source_binding", "binding_mismatch")
		return Store{}, err
	}
	b, err := decodeNative(target)
	if err != nil {
		nativeFailure(ctx, started, "target_binding", "binding_mismatch")
		return Store{}, err
	}
	if a.graphID == b.graphID {
		return Store{}, releases.ErrCompatibility
	}
	native := &nativeBinding{[2]nativePin{a, b}}
	if err := native.live(ctx); err != nil {
		return Store{}, err
	}
	return Store{DB: db, Releases: admission, Target: target.Bridge.Catalog(),
		SourceProfile: ProfileBinding{a.profile.SHA256, a.profileID}, TargetProfile: ProfileBinding{b.profile.SHA256, b.profileID}, native: native}, nil
}

func (n *nativeBinding) live(ctx context.Context) error {
	for i, p := range n.pins {
		started := time.Now()
		stage := "source_native"
		if i == 1 {
			stage = "target_native"
		}
		proof, err := p.check(ctx)
		if err != nil || ctx.Err() != nil {
			return nativeFailure(ctx, started, stage, "native_unavailable")
		}
		if proof.GraphRelease != p.graphID || proof.ProfileRelease != p.smoke || proof.Status != "candidate_ready" || proof.ProductionAdmitted || !(proof.CanaryMetres > 0) || math.IsInf(proof.CanaryMetres, 0) {
			return nativeFailure(ctx, started, stage, "native_identity_mismatch")
		}
	}
	return nil
}

func (n *nativeBinding) matches(ctx context.Context, sets []releases.Snapshot, s Store) error {
	started := time.Now()
	if len(sets) != 2 || s.Target == nil || s.Target.Hash() != n.pins[1].catalog ||
		s.SourceProfile != (ProfileBinding{n.pins[0].profile.SHA256, n.pins[0].profileID}) ||
		s.TargetProfile != (ProfileBinding{n.pins[1].profile.SHA256, n.pins[1].profileID}) {
		return nativeFailure(ctx, started, "release_pins", "binding_mismatch")
	}
	for i, pin := range n.pins {
		if sets[i].Manifest == nil || sets[i].Manifest.Components["graph"] != pin.graph || sets[i].Manifest.Components["profiles"] != pin.profile {
			return nativeFailure(ctx, started, "release_pins", "binding_mismatch")
		}
	}
	return n.live(ctx)
}

func (s Store) graphID(sets []releases.Snapshot, index int) string {
	if s.native != nil {
		return s.native.pins[index].graphID
	}
	return sets[index].Manifest.Components["graph"].Release
}

// Pin the immutable original road catalogue even on a successful retry after
// the review advanced the current section. Authority is checked by the caller.
func (s Store) nativeSubject(ctx context.Context, tx pgx.Tx, p access.Identity, ref Ref, kind string) error {
	if s.native == nil || kind != "road_section" {
		return nil
	}
	snapshot, err := roads.NewStore(borrowed{tx}, nil).ReadSection(ctx, p, ref.ID, ref.Revision)
	if err != nil {
		return err
	}
	var selection struct {
		Catalog string `json:"catalog_sha256"`
	}
	if json.Unmarshal(snapshot.Selection.JSON(), &selection) != nil || selection.Catalog != s.native.pins[0].catalog {
		return releases.ErrCompatibility
	}
	return nil
}
