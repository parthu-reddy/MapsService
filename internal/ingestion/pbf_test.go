package ingestion

import (
	"bytes"
	"compress/zlib"
	"context"
	"encoding/binary"
	"encoding/json"
	"math"
	"os"
	"strings"
	"testing"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

func pbfFrame(t *testing.T, kind string, m proto.Message, compressed bool) []byte {
	t.Helper()
	raw, err := proto.Marshal(m)
	if err != nil {
		t.Fatal(err)
	}
	b := &pb.Blob{Data: &pb.Blob_Raw{Raw: raw}}
	if compressed {
		var z bytes.Buffer
		w := zlib.NewWriter(&z)
		_, _ = w.Write(raw)
		_ = w.Close()
		b = &pb.Blob{RawSize: proto.Int32(int32(len(raw))), Data: &pb.Blob_ZlibData{ZlibData: z.Bytes()}}
	}
	return pbfBlobFrame(t, kind, b)
}
func pbfBlobFrame(t *testing.T, kind string, b *pb.Blob) []byte {
	t.Helper()
	raw, err := proto.Marshal(b)
	if err != nil {
		t.Fatal(err)
	}
	h, err := proto.Marshal(&pb.BlobHeader{Type: proto.String(kind), Datasize: proto.Int32(int32(len(raw)))})
	if err != nil {
		t.Fatal(err)
	}
	var out bytes.Buffer
	_ = binary.Write(&out, binary.BigEndian, uint32(len(h)))
	out.Write(h)
	out.Write(raw)
	return out.Bytes()
}
func pbfHeader(t *testing.T) []byte {
	return pbfFrame(t, "OSMHeader", &pb.HeaderBlock{RequiredFeatures: []string{"OsmSchema-V0.6", "DenseNodes"}}, false)
}
func pbfPrimitive() *pb.PrimitiveBlock {
	return &pb.PrimitiveBlock{Stringtable: &pb.StringTable{S: []string{"", "highway", "service", "name", "ಪರೀಕ್ಷೆ"}}, Primitivegroup: []*pb.PrimitiveGroup{{
		Nodes: []*pb.Node{{Id: proto.Int64(1), Lat: proto.Int64(120000000), Lon: proto.Int64(770000000)}, {Id: proto.Int64(2), Lat: proto.Int64(120000090), Lon: proto.Int64(770001000)}},
		Ways:  []*pb.Way{{Id: proto.Int64(1), Keys: []uint32{1, 3}, Vals: []uint32{2, 4}, Refs: []int64{1, 1}}},
	}}}
}
func TestPBFEnvelopeAndSemanticValidation(t *testing.T) {
	for _, compressed := range []bool{false, true} {
		b := pbfPrimitive()
		raw := append(pbfHeader(t), pbfFrame(t, "OSMData", b, compressed)...)
		r, m, c := osmFixture(t, string(raw))
		got, err := ValidateOSMPBF(context.Background(), r, m, c)
		if err != nil {
			t.Fatal(err)
		}
		// Authored independently of the PBF conversion; shares the XML contract oracle.
		x := `<osm version="0.6"><node id="1" lat="12" lon="77"/><node id="2" lat="12.000009" lon="77.0001"/><way id="1"><nd ref="1"/><nd ref="2"/><tag k="highway" v="service"/><tag k="name" v="ಪರೀಕ್ಷೆ"/></way></osm>`
		xr, xm, xc := osmFixture(t, x)
		want, err := ValidateOSM(context.Background(), xr, xm, xc)
		if err != nil || got.PreparedSHA != want.PreparedSHA || got.Elements != 3 || got.References != 2 {
			t.Fatalf("semantic mismatch: %v got=%+v want=%+v", err, got.Public, want.Public)
		}
	}
	for _, test := range []struct {
		name, code string
		mutate     func(*pb.PrimitiveBlock)
	}{
		{"string-index", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Ways[0].Keys[0] = 99 }},
		{"tag-length", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Ways[0].Vals = nil }},
		{"duplicate-tag", "INVALID_OSM_TAG", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Ways[0].Keys = []uint32{1, 1} }},
		{"missing-node", "OSM_MISSING_REFERENCE", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Ways[0].Refs = []int64{1, 99} }},
		{"delta-overflow", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Ways[0].Refs = []int64{math.MaxInt64, 1} }},
		{"coordinate-overflow", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) { b.LatOffset = proto.Int64(math.MaxInt64) }},
		{"coordinate-range", "INVALID_COORDINATE", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Nodes[0].Lat = proto.Int64(910000000) }},
		{"invisible", "INVALID_OSM_ELEMENT", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Nodes[0].Info = &pb.Info{Visible: proto.Bool(false)} }},
		{"duplicate-node", "DUPLICATE_SOURCE_ID", func(b *pb.PrimitiveBlock) { b.Primitivegroup[0].Nodes[1].Id = proto.Int64(1) }},
		{"dense-arrays", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Dense = &pb.DenseNodes{Id: []int64{3}, Lat: []int64{1}}
		}},
		{"dense-tags", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Dense = &pb.DenseNodes{Id: []int64{3}, Lat: []int64{1}, Lon: []int64{1}, KeysVals: []int32{1, 2}}
		}},
		{"dense-tags-left-over", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Dense = &pb.DenseNodes{Id: []int64{3}, Lat: []int64{1}, Lon: []int64{1}, KeysVals: []int32{1, 2, 0, 0}}
		}},
		{"dense-visible-length", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Dense = &pb.DenseNodes{Id: []int64{3, 1}, Lat: []int64{1, 1}, Lon: []int64{1, 1}, Denseinfo: &pb.DenseInfo{Timestamp: []int64{1}}}
		}},
		{"dense-invisible", "INVALID_OSM_ELEMENT", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Dense = &pb.DenseNodes{Id: []int64{3}, Lat: []int64{1}, Lon: []int64{1}, Denseinfo: &pb.DenseInfo{Visible: []bool{false}}}
		}},
		{"relation-role", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Relations = []*pb.Relation{{Id: proto.Int64(1), Memids: []int64{1}, RolesSid: []int32{5}, Types: []pb.Relation_MemberType{0}}}
		}},
		{"relation-arrays", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Relations = []*pb.Relation{{Id: proto.Int64(1), Memids: []int64{1}}}
		}},
		{"relation-type", "MALFORMED_OSM_PBF", func(b *pb.PrimitiveBlock) {
			b.Primitivegroup[0].Relations = []*pb.Relation{{Id: proto.Int64(1), Memids: []int64{1}, RolesSid: []int32{0}, Types: []pb.Relation_MemberType{99}}}
		}},
		{"invalid-utf8", "INVALID_OSM_TAG", func(b *pb.PrimitiveBlock) { b.Stringtable.S[1] = string([]byte{0xff}) }},
	} {
		t.Run(test.name, func(t *testing.T) {
			b := pbfPrimitive()
			test.mutate(b)
			raw := append(pbfHeader(t), pbfFrame(t, "OSMData", b, true)...)
			r, m, c := osmFixture(t, string(raw))
			_, err := ValidateOSMPBF(context.Background(), r, m, c)
			if i, ok := err.(*Issue); !ok || i.Code != test.code {
				t.Fatalf("want %s got %v", test.code, err)
			}
		})
	}
	valid := append(pbfHeader(t), pbfFrame(t, "OSMData", pbfPrimitive(), true)...)
	for _, test := range []struct {
		name string
		raw  []byte
		code string
	}{
		{"truncated-length", valid[:2], "MALFORMED_OSM_PBF"},
		{"truncated-data", valid[:len(valid)-1], "MALFORMED_OSM_PBF"},
		{"no-header", pbfFrame(t, "OSMData", pbfPrimitive(), false), "MALFORMED_OSM_PBF"},
		{"repeated-header", append(pbfHeader(t), pbfHeader(t)...), "MALFORMED_OSM_PBF"},
		{"required-feature", pbfFrame(t, "OSMHeader", &pb.HeaderBlock{RequiredFeatures: []string{"OsmSchema-V0.6", "HistoricalInformation"}}, false), "PBF_FEATURE_DISABLED"},
		{"unsupported-compression", pbfBlobFrame(t, "OSMHeader", &pb.Blob{Data: &pb.Blob_LzmaData{LzmaData: []byte("canary")}}), "PBF_COMPRESSION_DISABLED"},
		{"expanded-declaration", pbfBlobFrame(t, "OSMHeader", &pb.Blob{RawSize: proto.Int32(ExpandedLimit + 1), Data: &pb.Blob_ZlibData{ZlibData: []byte{1}}}), "PAYLOAD_TOO_LARGE"},
		{"raw-size", pbfBlobFrame(t, "OSMHeader", &pb.Blob{RawSize: proto.Int32(99), Data: &pb.Blob_Raw{Raw: []byte{1}}}), "MALFORMED_OSM_PBF"},
	} {
		t.Run(test.name, func(t *testing.T) {
			r, m, c := osmFixture(t, string(test.raw))
			_, err := ValidateOSMPBF(context.Background(), r, m, c)
			if i, ok := err.(*Issue); !ok || i.Code != test.code {
				t.Fatalf("want %s got %v", test.code, err)
			}
		})
	}
}

// Dense nodes and relation members hold differences, and dense tags are one list for all nodes.
func TestPBFDenseNodesAndRelationsReadAsXML(t *testing.T) {
	b := pbfPrimitive()
	b.Primitivegroup[0].Nodes = nil
	b.Primitivegroup[0].Dense = &pb.DenseNodes{Id: []int64{1, 1, 5}, Lat: []int64{120000000, 90, 10}, Lon: []int64{770000000, 1000, -500},
		KeysVals: []int32{3, 4, 0, 0, 1, 2, 3, 4, 0}, Denseinfo: &pb.DenseInfo{Visible: []bool{true, true, true}}}
	b.Primitivegroup[0].Relations = []*pb.Relation{{Id: proto.Int64(4), Keys: []uint32{3}, Vals: []uint32{4}, Memids: []int64{1, 6, -6}, RolesSid: []int32{0, 2, 1}, Types: []pb.Relation_MemberType{0, 0, 1}}}
	r, m, c := osmFixture(t, string(append(pbfHeader(t), pbfFrame(t, "OSMData", b, true)...)))
	got, err := ValidateOSMPBF(context.Background(), r, m, c)
	if err != nil {
		t.Fatal(err)
	}
	r, m, c = osmFixture(t, `<osm version="0.6"><node id="1" lat="12" lon="77"><tag k="name" v="ಪರೀಕ್ಷೆ"/></node><node id="2" lat="12.000009" lon="77.0001"/>
<node id="7" lat="12.00001" lon="77.00005"><tag k="highway" v="service"/><tag k="name" v="ಪರೀಕ್ಷೆ"/></node>
<way id="1"><nd ref="1"/><nd ref="2"/><tag k="highway" v="service"/><tag k="name" v="ಪರೀಕ್ಷೆ"/></way>
<relation id="4"><member type="node" ref="1" role=""/><member type="node" ref="7" role="service"/><member type="way" ref="1" role="highway"/><tag k="name" v="ಪರೀಕ್ಷೆ"/></relation></osm>`)
	want, err := ValidateOSM(context.Background(), r, m, c)
	if err != nil || got.PreparedSHA != want.PreparedSHA || got.Elements != 5 || got.References != 5 || len(want.Public) != 4 {
		t.Fatalf("%v got=%+v want=%+v", err, got.Public, want.Public)
	}
}

func TestPBFSourceBudgetsCancellationAndBundle(t *testing.T) {
	raw := append(pbfHeader(t), pbfFrame(t, "OSMData", pbfPrimitive(), true)...)
	r, m, c := osmFixture(t, string(raw))
	var manifest Manifest
	_ = json.Unmarshal(m, &manifest)
	manifest.Synthetic = false
	m, _ = json.Marshal(manifest)
	input, err := ValidateOSMPBF(context.Background(), r, m, c)
	if err != nil {
		t.Fatal(err)
	}
	if input.Source.Synthetic || input.Source.SHA256 != digest.Hex(raw) || !bytes.Equal(input.PBF, raw) || !bytes.Equal(input.Manifest, m) {
		t.Fatal("source identity changed")
	}
	output, _ := os.OpenRoot(t.TempDir())
	defer output.Close()
	id := "00000000-0000-4000-8000-000000000405"
	if _, err = WriteOSMBundle(output, id, input); err != nil {
		t.Fatal(err)
	}
	stored, _ := output.ReadFile(id + "/source.osm.pbf")
	if !bytes.Equal(stored, raw) {
		t.Fatal("PBF changed")
	}
	var bundle struct {
		SourceFormat string            `json:"source_format"`
		DecodedSHA   string            `json:"decoded_sha256"`
		Admitted     bool              `json:"production_admitted"`
		Artifacts    map[string]string `json:"artifacts_sha256"`
		Roles        map[string]string `json:"input_roles"`
	}
	value, _ := output.ReadFile(id + "/build-inputs.json")
	if json.Unmarshal(value, &bundle) != nil || bundle.SourceFormat != "osm-pbf" || bundle.Admitted || bundle.DecodedSHA != digest.Hex(input.XML) || bundle.Roles["basemap"] != "source.osm.pbf" {
		t.Fatal("lineage/admission lost")
	}
	for name, hash := range bundle.Artifacts {
		b, e := output.ReadFile(id + "/" + name)
		if e != nil || digest.Hex(b) != hash {
			t.Fatal("artifact hash", name)
		}
	}
	if _, err = WriteOSMBundle(output, id, input); err == nil {
		t.Fatal("bundle overwritten")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err = ValidateOSMPBF(ctx, r, m, c); err == nil {
		t.Fatal("cancellation accepted")
	}
	// Extracted/converted actual inputs retain derived identity and a verified
	// immediate parent; they cannot silently become publisher-original data.
	var fields map[string]any
	_ = json.Unmarshal(m, &fields)
	fields["record_kind"] = "derived"
	fields["derived_object_uri"] = fields["original_object_uri"]
	fields["original_object_uri"] = nil
	derived, _ := json.Marshal(fields)
	if _, err = ValidateOSMPBF(context.Background(), r, derived, c); err == nil || err.(*Issue).Code != "INVALID_MANIFEST" {
		t.Fatal("unbound derivative accepted", err)
	}
	parent := []byte("retained parent source, never admission")
	parentSHA := digest.Hex(parent)
	fields["parent_sha256"] = parentSHA
	derived, _ = json.Marshal(fields)
	if _, err = ValidateOSMPBF(context.Background(), r, derived, c); err == nil || err.(*Issue).Code != "PBF_PARENT_UNAVAILABLE" {
		t.Fatal("missing parent accepted", err)
	}
	parentDir := "data/originals/sha256/" + parentSHA[:2] + "/" + parentSHA
	if err = r.MkdirAll(parentDir, 0700); err != nil {
		t.Fatal(err)
	}
	if err = r.WriteFile(parentDir+"/original", parent, 0600); err != nil {
		t.Fatal(err)
	}
	derivedInput, err := ValidateOSMPBF(context.Background(), r, derived, c)
	if err != nil || derivedInput.Source.RecordKind != "derived" || !bytes.Equal(derivedInput.Manifest, derived) {
		t.Fatal("derivative relabelled", err)
	}
	if err = r.WriteFile(parentDir+"/original", []byte("corrupt parent"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err = ValidateOSMPBF(context.Background(), r, derived, c); err == nil || err.(*Issue).Code != "HASH_MISMATCH" {
		t.Fatal("corrupt parent accepted", err)
	}
	for _, n := range []int{999, 1000, 1001} {
		b := pbfPrimitive()
		b.Primitivegroup[0].Nodes = nil
		b.Primitivegroup[0].Ways = nil
		for i := 1; i <= n; i++ {
			b.Primitivegroup[0].Nodes = append(b.Primitivegroup[0].Nodes, &pb.Node{Id: proto.Int64(int64(i)), Lat: proto.Int64(0), Lon: proto.Int64(0)})
		}
		v := append(pbfHeader(t), pbfFrame(t, "OSMData", b, true)...)
		r, m, c := osmFixture(t, string(v))
		_, err := ValidateOSMPBF(context.Background(), r, m, c)
		if (err == nil) != (n <= 1000) {
			t.Fatalf("element boundary %d: %v", n, err)
		}
	}
	for _, n := range []int{ExpandedLimit - 1, ExpandedLimit, ExpandedLimit + 1} {
		blob := &pb.Blob{Data: &pb.Blob_Raw{Raw: bytes.Repeat([]byte{0}, n)}}
		_, err := pbfData(blob, ExpandedLimit)
		if (err == nil) != (n <= ExpandedLimit) {
			t.Fatal("expanded boundary", n, err)
		}
	}
	// Exercise actual bounded decompression rather than trusting declared raw_size.
	var bomb bytes.Buffer
	z := zlib.NewWriter(&bomb)
	_, _ = z.Write(bytes.Repeat([]byte{'x'}, ExpandedLimit+1))
	_ = z.Close()
	if _, err = pbfData(&pb.Blob{RawSize: proto.Int32(1), Data: &pb.Blob_ZlibData{ZlibData: bomb.Bytes()}}, ExpandedLimit); err == nil || err.(*Issue).Code != "PAYLOAD_TOO_LARGE" {
		t.Fatal("compressed expansion escaped budget", err)
	}
	var small bytes.Buffer
	z = zlib.NewWriter(&small)
	_, _ = z.Write([]byte("abc"))
	_ = z.Close()
	for _, test := range []struct {
		size int32
		data []byte
	}{{4, small.Bytes()}, {3, append(append([]byte{}, small.Bytes()...), 1)}} {
		if _, err = pbfData(&pb.Blob{RawSize: proto.Int32(test.size), Data: &pb.Blob_ZlibData{ZlibData: test.data}}, ExpandedLimit); err == nil {
			t.Fatal("zlib size/trailing data accepted")
		}
	}
	large := pbfPrimitive()
	for i := 0; i < 300; i++ {
		large.Stringtable.S = append(large.Stringtable.S, strings.Repeat("x", 4096))
	}
	combined := append(pbfHeader(t), pbfFrame(t, "OSMData", large, true)...)
	combined = append(combined, pbfFrame(t, "OSMData", large, true)...)
	if _, err = decodePBF(context.Background(), combined); err == nil || err.(*Issue).Code != "PAYLOAD_TOO_LARGE" {
		t.Fatal("cumulative expansion escaped budget", err)
	}
	// Hash mismatch must win over a malformed PBF, without exposing its contents.
	manifest.SHA256 = strings.Repeat("a", 64)
	manifest.OriginalURI = "data/originals/sha256/aa/" + manifest.SHA256 + "/original"
	_ = r.MkdirAll("data/originals/sha256/aa/"+manifest.SHA256, 0700)
	_ = r.WriteFile(manifest.OriginalURI, raw, 0400)
	m, _ = json.Marshal(manifest)
	if _, err = ValidateOSMPBF(context.Background(), r, m, c); err == nil || err.(*Issue).Code != "HASH_MISMATCH" {
		t.Fatal("hash precedence", err)
	}
}
