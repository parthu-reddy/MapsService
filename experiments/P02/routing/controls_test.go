package routing

import (
	"context"
	"errors"
	"io"
	"net/http"
	"sync/atomic"
	"testing"
	"time"

	"google.golang.org/protobuf/proto"
	"mapsservice.local/p02-routing/enginepb"
)

var controlNow = time.Date(2026, 10, 19, 12, 0, 0, 0, time.UTC)
var allowControl ControlAuthoriser = func(context.Context, string, string) bool { return true }

func sampleControl() ControlRevision {
	return ControlRevision{ID: "height", Revision: "v1", Graph: testGraph, Profile: Truck, Kind: VehicleConstraint, Approved: true, From: controlNow.Add(-time.Hour), Until: controlNow.Add(time.Hour), HeightMetres: 3}
}
func allCapabilities() ControlCapabilities { return ControlCapabilities{true, true, true} }
func nativeDirections(t *testing.T) []byte {
	t.Helper()
	b, e := proto.Marshal(&enginepb.Api{Directions: &enginepb.Directions{Routes: []*enginepb.DirectionsRoute{{Legs: []*enginepb.DirectionsLeg{{Shape: "_`svWo|w~rC?oqP?oqP", Summary: &enginepb.Summary{Length: 1.953, Time: 234}}}}}}})
	if e != nil {
		t.Fatal(e)
	}
	return b
}
func TestTypedControlsCompileBeforeNativePathfinding(t *testing.T) {
	r := NewControlRegistry(allCapabilities())
	control := sampleControl()
	if e := r.Install(control); e != nil {
		t.Fatal(e)
	}
	compiled, e := r.Compile(context.Background(), testGraph, Truck, []string{"height"}, controlNow, allowControl)
	if e != nil {
		t.Fatal(e)
	}
	calls := 0
	c := clientFor(t, func(w http.ResponseWriter, request *http.Request) {
		calls++
		if request.Header.Get("Content-Type") != "application/x-protobuf" {
			t.Error("Unexpected format")
		}
		raw, _ := io.ReadAll(request.Body)
		api := new(enginepb.Api)
		if proto.Unmarshal(raw, api) != nil {
			t.Error("Malformed request")
		}
		o := api.GetOptions()
		if o.GetCostingType() != enginepb.Costing_truck || o.GetCostings()[int32(enginepb.Costing_truck)].GetOptions().GetHeight() != 3 || len(o.GetLocations()) != 2 {
			t.Error("Typed constraints were not compiled before request")
		}
		w.Write(nativeDirections(t))
	})
	v, e := r.Execute(context.Background(), c, compiled, testPoints, controlNow, allowControl)
	if e != nil || v.Metres < 1952 || v.Metres > 1954 || calls != 1 {
		t.Fatal(v, e, calls)
	}
}
func TestApprovalPermissionTimeProfileGraphAndRevisionGuards(t *testing.T) {
	for _, name := range []string{"unapproved", "permission", "before", "expiry", "wrong_profile", "wrong_graph"} {
		t.Run(name, func(t *testing.T) {
			r := NewControlRegistry(allCapabilities())
			v := sampleControl()
			now := controlNow
			auth := allowControl
			graph := testGraph
			profile := Truck
			switch name {
			case "unapproved":
				v.Approved = false
			case "permission":
				auth = func(context.Context, string, string) bool { return false }
			case "before":
				now = v.From.Add(-time.Nanosecond)
			case "expiry":
				now = v.Until
			case "wrong_profile":
				profile = Car
			case "wrong_graph":
				graph = "sha256:" + string(make([]byte, 64))
			}
			if e := r.Install(v); e != nil {
				t.Fatal(e)
			}
			if _, e := r.Compile(context.Background(), graph, profile, []string{v.ID}, now, auth); e == nil {
				t.Fatal("Invalid context compiled")
			}
		})
	}
	for _, offset := range []time.Duration{0, time.Nanosecond, time.Hour} {
		r := NewControlRegistry(allCapabilities())
		v := sampleControl()
		_ = r.Install(v)
		if _, e := r.Compile(context.Background(), testGraph, Truck, []string{v.ID}, v.From.Add(offset), allowControl); e != nil {
			t.Fatal("Inclusive start rejected", e)
		}
	}
}
func TestWithdrawalAndAuthorityChangeRejectCompiledRequestWithoutHTTP(t *testing.T) {
	r := NewControlRegistry(allCapabilities())
	v := sampleControl()
	_ = r.Install(v)
	compiled, _ := r.Compile(context.Background(), testGraph, Truck, []string{v.ID}, controlNow, allowControl)
	calls := 0
	c := clientFor(t, func(http.ResponseWriter, *http.Request) { calls++ })
	if _, e := r.Execute(context.Background(), c, compiled, testPoints, controlNow, func(context.Context, string, string) bool { return false }); !errors.Is(e, ErrControlDenied) {
		t.Fatal(e)
	}
	r.Withdraw(v.ID)
	if _, e := r.Execute(context.Background(), c, compiled, testPoints, controlNow, allowControl); !errors.Is(e, ErrControlDenied) {
		t.Fatal(e)
	}
	v.Revision = "v2"
	_ = r.Install(v)
	fresh, e := r.Compile(context.Background(), testGraph, Truck, []string{v.ID}, controlNow, allowControl)
	if e != nil || fresh.Fingerprint() == compiled.Fingerprint() {
		t.Fatal("Revision context not bound")
	}
	if _, e := r.Execute(context.Background(), c, compiled, testPoints, controlNow, allowControl); !errors.Is(e, ErrControlDenied) {
		t.Fatal(e)
	}
	if calls != 0 {
		t.Fatal("Stale control reached engine")
	}
}
func TestUnsupportedRequiredControlCannotAdvertiseSupport(t *testing.T) {
	r := NewControlRegistry(ControlCapabilities{true, true, false})
	walk := sampleWalk()
	s, e := VerifySelection(walk, testGraph, []DirectedIdentity{{"101", true}})
	if e != nil {
		t.Fatal(e)
	}
	v := sampleControl()
	v.ID = "preference"
	v.Profile = Car
	v.Kind = RoadPreference
	v.HeightMetres = 0
	v.Selected = s
	v.Factor = 2
	if e = r.Install(v); e != nil {
		t.Fatal(e)
	}
	if _, e = r.Compile(context.Background(), testGraph, Car, []string{v.ID}, controlNow, allowControl); !errors.Is(e, ErrUnsupportedControl) {
		t.Fatal("Essential unsupported capability silently accepted", e)
	}
	v.Kind = "arbitrary_script"
	if !errors.Is(r.Install(v), ErrUnsupportedControl) {
		t.Fatal("Unknown kind accepted")
	}
}

func TestPreferenceRequiresBoundNativeLegalityAndRejectsConflicts(t *testing.T) {
	r := NewControlRegistry(allCapabilities())
	w := sampleWalk()
	selected, e := VerifySelection(w, testGraph, []DirectedIdentity{{"101", true}})
	if e != nil {
		t.Fatal(e)
	}
	pref := sampleControl()
	pref.ID = "preference"
	pref.Kind = RoadPreference
	pref.HeightMetres = 0
	pref.Selected = selected
	pref.Factor = .1
	height := sampleControl()
	height.ID = "vehicle"
	if e = r.Install(pref); e != nil {
		t.Fatal(e)
	}
	if e = r.Install(height); e != nil {
		t.Fatal(e)
	}
	if _, e = r.Compile(context.Background(), testGraph, Truck, []string{height.ID, pref.ID}, controlNow, allowControl); !errors.Is(e, ErrUnsupportedControl) {
		t.Fatal("Missing native facts accepted", e)
	}
	facts := RestrictionSnapshot{graph: testGraph, profile: Truck, edges: map[string]edgeRestrictions{"101": {Allowed: true, MaximumHeight: 2.5}}}
	if e = r.AttachRestrictions(facts); e != nil {
		t.Fatal(e)
	}
	if _, e = r.Compile(context.Background(), testGraph, Truck, []string{height.ID, pref.ID}, controlNow, allowControl); !errors.Is(e, ErrControlLegality) {
		t.Fatal("Illegal cheap edge compiled", e)
	}
	// Reversing control order cannot bypass the complete constraint check.
	if _, e = r.Compile(context.Background(), testGraph, Truck, []string{pref.ID, height.ID}, controlNow, allowControl); !errors.Is(e, ErrControlLegality) {
		t.Fatal(e)
	}
	height.HeightMetres = 2
	height.Revision = "v2"
	_ = r.Install(height)
	if _, e = r.Compile(context.Background(), testGraph, Truck, []string{height.ID, pref.ID}, controlNow, allowControl); e != nil {
		t.Fatal("Legal combination rejected", e)
	}
	facts.edges["101"] = edgeRestrictions{Allowed: true, Unknown: true}
	_ = r.AttachRestrictions(facts)
	if _, e = r.Compile(context.Background(), testGraph, Truck, []string{height.ID, pref.ID}, controlNow, allowControl); !errors.Is(e, ErrUnsupportedControl) {
		t.Fatal("Unsupported restriction ignored", e)
	}
	facts.edges["101"] = edgeRestrictions{Allowed: false}
	_ = r.AttachRestrictions(facts)
	if _, e = r.Compile(context.Background(), testGraph, Truck, []string{height.ID, pref.ID}, controlNow, allowControl); !errors.Is(e, ErrControlLegality) {
		t.Fatal("Native access denial ignored", e)
	}
}

func TestNativeRestrictionFactsAreSelectedIDAndGraphBound(t *testing.T) {
	for _, variant := range []string{"valid", "missing", "other_way", "unsupported"} {
		t.Run(variant, func(t *testing.T) {
			c := clientFor(t, func(w http.ResponseWriter, r *http.Request) {
				if r.URL.Path != "/locate" {
					t.Error("Unexpected native endpoint")
				}
				id, way, kind := "101", "1", "max_height"
				switch variant {
				case "missing":
					id = "102"
				case "other_way":
					way = "2"
				case "unsupported":
					kind = "max_weight"
				}
				row := `{"edges":[{"edge_id":{"value":` + id + `},"edge_info":{"way_id":` + way + `},"edge":{"access":{"truck":true},"access_restriction":true},"access_restrictions":[{"type":"` + kind + `","value":2.5,"truck":true}]}]}`
				w.Write([]byte(`[` + row + `,` + row + `]`))
			})
			selected, _ := VerifySelection(sampleWalk(), testGraph, []DirectedIdentity{{"101", true}})
			facts, e := c.InspectRestrictions(context.Background(), selected, Truck, testPoints)
			switch variant {
			case "valid":
				if e != nil || facts.edges["101"].MaximumHeight != 2.5 || !facts.edges["101"].Allowed {
					t.Fatal(facts, e)
				}
			case "missing":
				if !errors.Is(e, ErrUnsupportedControl) {
					t.Fatal(e)
				}
			case "other_way":
				if !errors.Is(e, ErrResponse) {
					t.Fatal(e)
				}
			case "unsupported":
				if e != nil || !facts.edges["101"].Unknown {
					t.Fatal(facts, e)
				}
			}
		})
	}
}
func TestControlGeometryFactorAndBudgetAdmission(t *testing.T) {
	r := NewControlRegistry(allCapabilities())
	valid := []Point{{77, 12}, {78, 12}, {78, 13}, {77, 12}}
	v := sampleControl()
	v.Kind = PolygonExclusion
	v.Profile = Car
	v.HeightMetres = 0
	v.Polygon = valid
	if e := r.Install(v); e != nil {
		t.Fatal(e)
	}
	for _, ring := range [][]Point{nil, valid[:3], {{77, 12}, {78, 13}, {77, 13}, {78, 12}, {77, 12}}, {{77, 12}, {181, 12}, {78, 13}, {77, 12}}, {{77, 12}, {77, 12}, {78, 13}, {77, 12}}} {
		v.Polygon = ring
		v.Revision += "x"
		if e := r.Install(v); e == nil {
			t.Fatal("Invalid exclusion accepted")
		}
	}
	v = sampleControl()
	for _, height := range []float64{.099, 10.001, -1} {
		v.HeightMetres = height
		if e := r.Install(v); e == nil {
			t.Fatal("Invalid height accepted")
		}
	}
	w := sampleWalk()
	s, _ := VerifySelection(w, testGraph, []DirectedIdentity{{"101", true}})
	v = sampleControl()
	v.Kind = RoadPreference
	v.Profile = Car
	v.HeightMetres = 0
	v.Selected = s
	for _, factor := range []float64{.099, 100.001, 0, -1} {
		v.Factor = factor
		if e := r.Install(v); e == nil {
			t.Fatal("Invalid factor accepted")
		}
	}
	for _, factor := range []float64{.1, 100} {
		v.Factor = factor
		v.Revision += "x"
		if e := r.Install(v); e != nil {
			t.Fatal("Inclusive factor bound rejected", e)
		}
	}
}
func TestWithdrawalAcknowledgementSerialisesWithBoundedInflightWork(t *testing.T) {
	r := NewControlRegistry(allCapabilities())
	v := sampleControl()
	_ = r.Install(v)
	compiled, _ := r.Compile(context.Background(), testGraph, Truck, []string{v.ID}, controlNow, allowControl)
	entered := make(chan struct{})
	release := make(chan struct{})
	var calls atomic.Int32
	c := clientFor(t, func(w http.ResponseWriter, request *http.Request) {
		_, _ = io.Copy(io.Discard, request.Body)
		calls.Add(1)
		close(entered)
		select {
		case <-release:
		case <-time.After(time.Second):
		}
		w.Write(nativeDirections(t))
	})
	done := make(chan error, 1)
	go func() {
		_, e := r.Execute(context.Background(), c, compiled, testPoints, controlNow, allowControl)
		done <- e
	}()
	<-entered
	withdrawn := make(chan struct{})
	go func() { r.Withdraw(v.ID); close(withdrawn) }()
	select {
	case <-withdrawn:
		t.Fatal("Withdrawal acknowledged before pinned in-flight work completed")
	case <-time.After(10 * time.Millisecond):
	}
	close(release)
	if e := <-done; e != nil {
		t.Fatal(e)
	}
	<-withdrawn
	if _, e := r.Execute(context.Background(), c, compiled, testPoints, controlNow, allowControl); !errors.Is(e, ErrControlDenied) || calls.Load() != 1 {
		t.Fatal("Stale work started after withdrawal acknowledgement")
	}
}
