package routing

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"math"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"google.golang.org/protobuf/proto"
	"mapsservice.local/p02-routing/enginepb"
)

var testGraph = "sha256:" + strings.Repeat("a", 64)
var testPoints = []Point{{77.592, 12.97}, {77.608, 12.97}}

func clientFor(t *testing.T, h http.HandlerFunc) *Client {
	t.Helper()
	srv := httptest.NewServer(h)
	t.Cleanup(srv.Close)
	c, e := New(srv.URL, testGraph, true, nil)
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(c.Close)
	return c
}
func nativeWalk(t *testing.T, edges ...*enginepb.TripLeg_Edge) []byte {
	t.Helper()
	nodes := []*enginepb.TripLeg_Node{}
	for _, e := range edges {
		nodes = append(nodes, &enginepb.TripLeg_Node{Edge: e})
	}
	b, e := proto.Marshal(&enginepb.Api{Trip: &enginepb.Trip{Routes: []*enginepb.TripRoute{{Legs: []*enginepb.TripLeg{{Node: nodes}}, ConfidenceScore: 1}}}})
	if e != nil {
		t.Fatal(e)
	}
	return b
}

func TestProtobufPreservesDirectedRepeatedEdgesAndPrecision(t *testing.T) {
	b := nativeWalk(t, &enginepb.TripLeg_Edge{Id: 9007199254740993, WayId: 101, Forward: true, SourceAlongEdge: .1234567, TargetAlongEdge: 1, LengthKm: .3}, &enginepb.TripLeg_Edge{Id: 9007199254740995, WayId: 101, Forward: false, SourceAlongEdge: 0, TargetAlongEdge: 1, LengthKm: .5}, &enginepb.TripLeg_Edge{Id: 9007199254740993, WayId: 101, Forward: true, SourceAlongEdge: 0, TargetAlongEdge: .8765432, LengthKm: .4})
	c := clientFor(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/trace_attributes" {
			t.Error("Unexpected endpoint")
		}
		var p map[string]any
		_ = json.NewDecoder(r.Body).Decode(&p)
		if p["format"] != "pbf" || p["shape_match"] != "edge_walk" {
			t.Error("Unsupported action mapping")
		}
		w.Write(b)
	})
	walk, e := c.Trace(context.Background(), Car, testPoints, true)
	if e != nil {
		t.Fatal(e)
	}
	if len(walk.Edges) != 3 || walk.Edges[0].ID != walk.Edges[2].ID || walk.Edges[1].Forward || walk.Edges[2].Sequence != 2 || walk.Graph != testGraph {
		t.Fatalf("Lost ordered identity: %+v", walk)
	}
	if walk.Edges[0].From != float64(float32(.1234567)) || walk.Edges[2].To != float64(float32(.8765432)) {
		t.Fatal("Native fractions rounded")
	}
	raw, _ := json.Marshal(walk)
	if !strings.Contains(string(raw), `"edge_id":"9007199254740993"`) {
		t.Fatal("Lossy identifier transport")
	}
}
func TestInvalidNativeFractionsAndMissingIdentityReject(t *testing.T) {
	for _, edge := range []*enginepb.TripLeg_Edge{{Id: 0, WayId: 101, TargetAlongEdge: 1, LengthKm: 1}, {Id: 1, WayId: 0, TargetAlongEdge: 1, LengthKm: 1}, {Id: 1, WayId: 101, SourceAlongEdge: .8, TargetAlongEdge: .2, LengthKm: 1}, {Id: 1, WayId: 101, TargetAlongEdge: 1.001, LengthKm: 1}, {Id: 1, WayId: 101, SourceAlongEdge: float32(math.NaN()), TargetAlongEdge: 1, LengthKm: 1}} {
		t.Run("invalid", func(t *testing.T) {
			raw := nativeWalk(t, edge)
			c := clientFor(t, func(w http.ResponseWriter, r *http.Request) { w.Write(raw) })
			if _, e := c.Trace(context.Background(), Car, testPoints, true); !errors.Is(e, ErrResponse) {
				t.Fatal(e)
			}
		})
	}
}
func TestAmbiguityNotNativeConfidence(t *testing.T) {
	for _, distinct := range []bool{false, true} {
		t.Run(map[bool]string{false: "opposite_directions_one_way", true: "coincident_different_ways"}[distinct], func(t *testing.T) {
			c := clientFor(t, func(w http.ResponseWriter, r *http.Request) {
				switch r.URL.Path {
				case "/trace_attributes":
					w.Write(nativeWalk(t, &enginepb.TripLeg_Edge{Id: 1, WayId: 101, Forward: true, TargetAlongEdge: 1, LengthKm: 1}))
				case "/locate":
					second := "101"
					if distinct {
						second = "104"
					}
					w.Write([]byte(`[{"edges":[{"distance":0,"edge_info":{"way_id":101}},{"distance":0,"edge_info":{"way_id":` + second + `}}]},{"edges":[{"distance":0,"edge_info":{"way_id":101}}]}]`))
				default:
					t.Error("Native alias used")
				}
			})
			v, e := c.Trace(context.Background(), Car, testPoints, false)
			if e != nil {
				t.Fatal(e)
			}
			if (v.BindingStatus == "ambiguous") != distinct || v.Confidence != 1 {
				t.Fatal(v)
			}
		})
	}
}
func TestEndpointUnitsAndRequestWhitelist(t *testing.T) {
	c := clientFor(t, func(w http.ResponseWriter, r *http.Request) {
		var p map[string]any
		_ = json.NewDecoder(r.Body).Decode(&p)
		if p["units"] != "kilometers" || p["costing"] != "bicycle" {
			t.Error("Incorrect units/profile")
		}
		if len(p) != 4 {
			t.Error("Unexpected request fields")
		}
		if r.URL.Path != "/sources_to_targets" {
			t.Error("Undocumented endpoint")
		}
		w.Write([]byte(`{"units":"kilometers","sources_to_targets":[[{"from_index":0,"to_index":0,"distance":0,"time":0},{"from_index":0,"to_index":1,"distance":null,"time":null}]]}`))
	})
	v, e := c.Matrix(context.Background(), Bicycle, testPoints[:1], testPoints)
	if e != nil {
		t.Fatal(e)
	}
	if !v[0][0].Reachable || *v[0][0].Metres != 0 || v[0][1].Reachable || v[0][1].Metres != nil {
		t.Fatal(v)
	}
}

func TestMalformedMatrixIsNotZeroOrUnreachable(t *testing.T) {
	for _, cell := range []string{
		`{"distance":0,"time":0}`, `{"from_index":0,"to_index":0}`,
		`{"from_index":0,"to_index":0,"distance":null,"time":0}`,
		`{"from_index":0,"to_index":0,"distance":-1,"time":0}`,
		`{"from_index":0,"to_index":0,"distance":1e308,"time":0}`,
		`{"from_index":0,"to_index":1,"distance":0,"time":0}`,
	} {
		t.Run("invalid_cell", func(t *testing.T) {
			c := clientFor(t, func(w http.ResponseWriter, r *http.Request) {
				w.Write([]byte(`{"units":"kilometers","sources_to_targets":[[` + cell + `]]}`))
			})
			if _, e := c.Matrix(context.Background(), Car, testPoints[:1], testPoints[:1]); !errors.Is(e, ErrResponse) {
				t.Fatal(e)
			}
		})
	}
}
func TestInputBudgetsAndUnsafeInputsDoNotCallEngine(t *testing.T) {
	calls := 0
	c := clientFor(t, func(http.ResponseWriter, *http.Request) { calls++ })
	for _, points := range [][]Point{nil, testPoints[:1], make([]Point, 17), {{math.NaN(), 12}, {77, 12}}, {{77, 91}, {77, 12}}} {
		if _, e := c.Calculate(context.Background(), Car, points); !errors.Is(e, ErrInput) {
			t.Fatal(e)
		}
	}
	if _, e := c.Calculate(context.Background(), Profile("role"), testPoints); !errors.Is(e, ErrInput) {
		t.Fatal(e)
	}
	if calls != 0 {
		t.Fatal("Invalid input reached engine")
	}
	for _, origin := range []string{"http://user:secret@localhost", "http://localhost/?token=x", "http://localhost/#x", "file:///tmp/engine", "http://localhost/path"} {
		if _, e := New(origin, testGraph, true, nil); e == nil {
			t.Fatal("Unsafe origin accepted")
		}
	}
}
func TestNativeFailureTimeoutOversizeAndRedirect(t *testing.T) {
	for _, kind := range []string{"unavailable", "no_route", "oversize", "redirect", "malformed"} {
		t.Run(kind, func(t *testing.T) {
			c := clientFor(t, func(w http.ResponseWriter, r *http.Request) {
				switch kind {
				case "unavailable":
					w.WriteHeader(500)
					w.Write([]byte("private upstream address"))
				case "no_route":
					w.WriteHeader(400)
					w.Write([]byte(`{"error_code":442}`))
				case "oversize":
					w.Write([]byte(strings.Repeat("a", 2*1024*1024+1)))
				case "redirect":
					w.Header().Set("Location", "http://forbidden.invalid/")
					w.WriteHeader(302)
				case "malformed":
					w.Write([]byte(`{"trip":`))
				}
			})
			_, e := c.Calculate(context.Background(), Car, testPoints)
			if e == nil || strings.Contains(e.Error(), "private") || strings.Contains(e.Error(), "forbidden") {
				t.Fatal(e)
			}
			if kind == "no_route" && !errors.Is(e, ErrNoRoute) {
				t.Fatal(e)
			}
		})
	}
	c := clientFor(t, func(w http.ResponseWriter, r *http.Request) {
		_, _ = io.Copy(io.Discard, r.Body)
		select {
		case <-r.Context().Done():
		case <-time.After(time.Second):
		}
	})
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
	defer cancel()
	start := time.Now()
	if _, e := c.Calculate(ctx, Car, testPoints); e == nil || time.Since(start) > time.Second {
		t.Fatal("Cancellation did not bound work")
	}
}
func TestPolylinePrecisionAndMalformedReject(t *testing.T) {
	v, e := DecodePolyline6("_`svWo|w~rC?oqP?oqP")
	if e != nil || len(v) != 3 || v[0].Lon != 77.591 || v[0].Lat != 12.97 || v[2].Lon != 77.609 {
		t.Fatal(v, e)
	}
	for _, s := range []string{"", "a", "\x00", "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", "?????????????????????????????????????????????????"} {
		if _, e := DecodePolyline6(s); !errors.Is(e, ErrResponse) {
			t.Fatal("Malformed accepted", s)
		}
	}
}
