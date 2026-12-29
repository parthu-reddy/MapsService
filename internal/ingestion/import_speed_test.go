package ingestion

import (
	"context"
	"os"
	"testing"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
)

// importFixture holds 40,000 nodes with a tag on every tenth, and 4,000 named ways of ten of them.
func importFixture(t testing.TB) []byte {
	t.Helper()
	raw := pbfHeader(t)
	texts := &pb.StringTable{S: []string{"", "amenity", "cafe", "highway", "residential", "name", "Road"}}
	for block := range 5 {
		group := &pb.PrimitiveGroup{}
		for i := range 8000 {
			id := int64(block*8000 + i + 1)
			node := &pb.Node{Id: proto.Int64(id), Lat: proto.Int64(120000000 + id*7), Lon: proto.Int64(770000000 + id*11)}
			if i%10 == 0 {
				node.Keys, node.Vals = []uint32{1}, []uint32{2}
			}
			group.Nodes = append(group.Nodes, node)
		}
		raw = append(raw, pbfFrame(t, "OSMData", &pb.PrimitiveBlock{Stringtable: texts, Primitivegroup: []*pb.PrimitiveGroup{group}}, true)...)
	}
	group := &pb.PrimitiveGroup{}
	for i := range 4000 {
		way := &pb.Way{Id: proto.Int64(int64(i + 1)), Keys: []uint32{3, 5}, Vals: []uint32{4, 6}, Refs: []int64{int64(i*7919%39000 + 1)}}
		for range 9 {
			way.Refs = append(way.Refs, 3) // stored as steps
		}
		group.Ways = append(group.Ways, way)
	}
	return append(raw, pbfFrame(t, "OSMData", &pb.PrimitiveBlock{Stringtable: texts, Primitivegroup: []*pb.PrimitiveGroup{group}}, true)...)
}

// BenchmarkImport prepares and projects one small region from its file to the last document.
func BenchmarkImport(b *testing.B) {
	raw := importFixture(b)
	acquisition, manifest, config := osmFixture(b, string(raw))
	b.ReportAllocs()
	for b.Loop() {
		out, err := os.OpenRoot(b.TempDir())
		if err != nil {
			b.Fatal(err)
		}
		if _, err = PreparePBFStream(context.Background(), acquisition, out, manifest, budgetBytes(streamBudget(b)), streamRelease, false, 0, nil); err != nil {
			b.Fatal(err)
		}
		prepared, err := out.OpenRoot(streamRelease)
		if err != nil {
			b.Fatal(err)
		}
		target, err := os.OpenRoot(b.TempDir())
		if err != nil {
			b.Fatal(err)
		}
		got, err := ProjectPBFStream(context.Background(), prepared, target, config, streamRelease, false, 0, nil)
		if err != nil || got.Nodes != 40000 || got.Features != 8000 {
			b.Fatal(got, err)
		}
		for _, root := range []*os.Root{out, prepared, target} {
			root.Close()
		}
	}
}
