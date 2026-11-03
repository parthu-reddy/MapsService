package main

import (
	"bytes"
	"compress/zlib"
	"context"
	"encoding/binary"
	"testing"

	"google.golang.org/protobuf/encoding/protowire"
	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
)

func message(number protowire.Number, raw []byte) []byte {
	out := protowire.AppendTag(nil, number, protowire.BytesType)
	return protowire.AppendBytes(out, raw)
}

func authoredWay(id uint64, refs []int64, packed bool) []byte {
	out := protowire.AppendTag(nil, 1, protowire.VarintType)
	out = protowire.AppendVarint(out, id)
	var last int64
	var data []byte
	for _, ref := range refs {
		delta := protowire.EncodeZigZag(ref - last)
		last = ref
		if packed {
			data = protowire.AppendVarint(data, delta)
		} else {
			out = protowire.AppendTag(out, 8, protowire.VarintType)
			out = protowire.AppendVarint(out, delta)
		}
	}
	if packed {
		out = append(out, message(8, data)...)
	}
	return out
}

func frame(t *testing.T, kind string, raw []byte) []byte {
	t.Helper()
	return blobFrame(t, kind, &pb.Blob{Data: &pb.Blob_Raw{Raw: raw}})
}

func blobFrame(t *testing.T, kind string, value *pb.Blob) []byte {
	t.Helper()
	blob, err := proto.Marshal(value)
	if err != nil {
		t.Fatal(err)
	}
	header, err := proto.Marshal(&pb.BlobHeader{Type: proto.String(kind), Datasize: proto.Int32(int32(len(blob)))})
	if err != nil {
		t.Fatal(err)
	}
	var size [4]byte
	binary.BigEndian.PutUint32(size[:], uint32(len(header)))
	return append(append(size[:], header...), blob...)
}

func TestCompressedSourceEnvelopeAndDeclaredExpansionBound(t *testing.T) {
	primitive := message(2, message(3, authoredWay(10, []int64{100, 200}, true)))
	var encoded bytes.Buffer
	writer := zlib.NewWriter(&encoded)
	if _, err := writer.Write(primitive); err != nil {
		t.Fatal(err)
	}
	if err := writer.Close(); err != nil {
		t.Fatal(err)
	}
	for _, delta := range []int32{0, -1, 1} {
		frameData := blobFrame(t, "OSMData", &pb.Blob{RawSize: proto.Int32(int32(len(primitive)) + delta), Data: &pb.Blob_ZlibData{ZlibData: encoded.Bytes()}})
		raw := append(frame(t, "OSMHeader", []byte("header")), frameData...)
		out, err := scan(context.Background(), bytes.NewReader(raw), map[int64][]string{100: {"10"}})
		if delta == 0 {
			if err != nil || out.Ways != 1 || !out.Incidence["10"]["10"] {
				t.Fatal("valid compressed source refused", err)
			}
		} else if err == nil {
			t.Fatal("declared expansion mismatch accepted")
		}
	}
}

func TestCompleteWayIncidencePackedUnpackedAndSourceIsolation(t *testing.T) {
	for _, packed := range []bool{true, false} {
		t.Run(map[bool]string{true: "packed", false: "unpacked"}[packed], func(t *testing.T) {
			group := append(message(3, authoredWay(10, []int64{100, 200}, packed)), message(3, authoredWay(11, []int64{200, 300}, packed))...)
			group = append(group, message(3, authoredWay(20, []int64{400, 401}, packed))...)
			raw := append(frame(t, "OSMHeader", []byte("pinned test header")), frame(t, "OSMData", message(2, group))...)
			out, err := scan(context.Background(), bytes.NewReader(raw), map[int64][]string{100: {"10"}, 200: {"10"}, 400: {"20"}})
			if err != nil {
				t.Fatal(err)
			}
			if out.Ways != 3 || len(out.Incidence["10"]) != 2 || !out.Incidence["10"]["10"] || !out.Incidence["10"]["11"] || len(out.Incidence["20"]) != 1 || !out.Incidence["20"]["20"] {
				t.Fatal("incomplete incidence", out)
			}
			if len(out.SHA) != 64 {
				t.Fatal("source hash missing")
			}
		})
	}
}

func TestMalformedTruncatedOversizedAndCancelledSourceRefuse(t *testing.T) {
	header := frame(t, "OSMHeader", []byte("header"))
	good := append(append([]byte{}, header...), frame(t, "OSMData", message(2, message(3, authoredWay(1, []int64{1, 2}, true))))...)
	for _, raw := range [][]byte{nil, {0, 0, 0, 0}, {0, 2, 0, 0}, good[:len(good)-1], frame(t, "OSMData", []byte("no header")), append(append([]byte{}, header...), header...)} {
		if _, err := scan(context.Background(), bytes.NewReader(raw), map[int64][]string{1: {"1"}}); err == nil {
			t.Fatal("malformed source accepted")
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := scan(ctx, bytes.NewReader(good), map[int64][]string{1: {"1"}}); err == nil || err.Error() != "CANCELLED_OR_TIME_BUDGET" {
		t.Fatal("cancellation lost", err)
	}
	for _, raw := range [][]byte{authoredWay(0, []int64{1}, true), authoredWay(1, []int64{1, 0}, true), {0xff}} {
		out := &result{Incidence: map[string]map[string]bool{"1": {}}}
		if err := way(raw, map[int64][]string{1: {"1"}}, out); err == nil {
			t.Fatal("invalid way accepted")
		}
	}
}
