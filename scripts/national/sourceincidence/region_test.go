package main

import (
	"bytes"
	"context"
	"testing"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
)

func regionFixture(t *testing.T, cartographicEscape bool) []byte {
	t.Helper()
	// Six source nodes inside the declared window, followed by an outside node.
	dense := &pb.DenseNodes{Id: []int64{100, 1, 1, 1, 1, 1, 1}, Lat: []int64{100000000, 0, 0, 0, 0, 0, 20000000}, Lon: []int64{930000000, 10000, 10000, 10000, 10000, 10000, -160050000}}
	denseRaw, err := proto.Marshal(dense)
	if err != nil {
		t.Fatal(err)
	}
	table, err := proto.Marshal(&pb.StringTable{S: []string{"", "highway", "residential"}})
	if err != nil {
		t.Fatal(err)
	}
	primitive := append(message(1, table), message(2, message(2, denseRaw))...)
	var group []byte
	add := func(id uint64, refs []int64, road bool) {
		w := authoredWay(id, refs, true)
		if road {
			w = append(w, message(2, []byte{1})...)
			w = append(w, message(3, []byte{2})...)
		}
		group = append(group, message(3, w)...)
	}
	add(1, []int64{100, 101}, true)
	add(2, []int64{101, 106}, false)
	for i := uint64(10); i < 15; i++ {
		add(i, []int64{102, 103, 104, 105}, true)
	}
	if cartographicEscape {
		add(99, []int64{104, 106}, false)
	}
	primitive = append(primitive, message(2, group)...)
	return append(frame(t, "OSMHeader", []byte("authored header")), frame(t, "OSMData", primitive)...)
}

func TestRegionDenseCoordinatesCompleteIncidenceAndConservativeOutsideFence(t *testing.T) {
	for _, escape := range []bool{false, true} {
		r := newRegion()
		out, err := scan(context.Background(), bytes.NewReader(regionFixture(t, escape)), nil, r.block)
		if err != nil {
			t.Fatal(err)
		}
		if r.nodesSeen != 7 || len(r.index) != 6 || r.points[0] != ([2]float64{93, 10}) {
			t.Fatal("source coordinates changed", r.nodesSeen, r.points)
		}
		if out.Ways != 7+map[bool]int64{true: 1, false: 0}[escape] {
			t.Fatal("source way omitted", out.Ways)
		}
		rows := r.closedRoads()
		if escape && len(rows) != 0 {
			t.Fatal("cut-window component treated as closed")
		}
		if !escape && (len(rows) != 1 || rows[0]["road_count"] != 5) {
			t.Fatal("independent closed component missing", rows)
		}
	}
}

func TestRegionMalformedOffsetsOverflowAndPostWayNodesRefuse(t *testing.T) {
	for _, values := range [][6]int64{{1, 0, 0, 0, 0, 0}, {1, 0, 0, 100, 1 << 62, 0}, {1, 1 << 62, 0, 100, 0, 0}} {
		if err := newRegion().node(values[0], values[1], values[2], values[3], values[4], values[5]); err == nil {
			t.Fatal("invalid coordinate accepted")
		}
	}
	if _, err := checkedAdd(1<<63-1, 1); err == nil {
		t.Fatal("positive overflow accepted")
	}
	if _, err := checkedAdd(-1<<63, -1); err == nil {
		t.Fatal("negative overflow accepted")
	}
	r := newRegion()
	r.waysStarted = true
	if err := r.node(1, 100000000, 930000000, 100, 0, 0); err == nil || err.Error() != "SOURCE_ENTITY_ORDER" {
		t.Fatal("late node accepted", err)
	}
}
