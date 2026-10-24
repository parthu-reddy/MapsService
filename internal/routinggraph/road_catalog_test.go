package routinggraph

import (
	"google.golang.org/protobuf/proto"
	"mapsservice.local/maps/internal/nativevalhalla/enginepb"
	"math"
	"testing"
)

func TestNativeRoadProtobufExactIDsFractionsAndRefusals(t *testing.T) {
	expected := []ProfileEdge{{"9007199254740993", "18446744073709551615", true, 0, 2}}
	leg := Leg{Geometry: [][2]float64{{77.592, 12.97}, {77.6, 12.97}, {77.608, 12.97}}}
	for _, kind := range []string{"valid", "duplicate-input-vertex", "id", "way", "direction", "fraction", "nan", "shape", "indices", "truncated"} {
		candidate := leg
		if kind == "duplicate-input-vertex" {
			candidate.Geometry = append([][2]float64{leg.Geometry[0]}, leg.Geometry...)
		}
		edge := &enginepb.TripLeg_Edge{Id: 9007199254740993, WayId: 18446744073709551615, Forward: true, SourceAlongEdge: .1234567, TargetAlongEdge: .8765432, LengthKm: 1, BeginShapeIndex: 0, EndShapeIndex: 2}
		shape := "_`svW_{y~rC?_sN?_sN"
		switch kind {
		case "id":
			edge.Id = 2
		case "way":
			edge.WayId = 1
		case "direction":
			edge.Forward = false
		case "fraction":
			edge.TargetAlongEdge = .1
		case "nan":
			edge.SourceAlongEdge = float32(math.NaN())
		case "shape":
			shape = "??"
		case "indices":
			edge.EndShapeIndex = 3
		}
		api := &enginepb.Api{Trip: &enginepb.Trip{Routes: []*enginepb.TripRoute{{Legs: []*enginepb.TripLeg{{Shape: shape, Node: []*enginepb.TripLeg_Node{{Edge: edge}}}}}}}}
		raw, _ := proto.Marshal(api)
		if kind == "truncated" {
			raw = raw[:len(raw)-1]
		}
		got, e := parseRoadPath(raw, expected, candidate, "G", ProfileOptions{Profile: "car"})
		if (e == nil) != (kind == "valid" || kind == "duplicate-input-vertex") {
			t.Fatal(kind, e)
		}
		if e == nil {
			_, _, spans, geometry := got.Values()
			if len(geometry) != 3 {
				t.Fatal("indices not aligned with compact geometry")
			}
			if spans[0].From != float64(float32(.1234567)) || spans[0].ID != "9007199254740993" {
				t.Fatal(spans)
			}
		}
	}
}
