package ingestion

import (
	"bytes"
	"compress/zlib"
	"context"
	"encoding/binary"
	"encoding/json"
	"encoding/xml"
	"io"
	"math"
	"os"
	"unicode/utf8"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

const PBFConversionVersion = "osm-pbf-preserve-v1"

// ValidateOSMPBF snapshots and hashes before decoding. The existing small
// acquired/expanded/entity/reference budgets also apply to this adapter. Original
// PBF bytes are retained; decoded XML is a derivative, never the original object.
// This prepares inactive development candidates, not source/production admission.
func ValidateOSMPBF(ctx context.Context, root *os.Root, manifest, config []byte) (*OSM, error) {
	m, raw, err := acquiredPBF(ctx, root, manifest)
	if err != nil {
		return nil, err
	}
	decoded, err := decodePBF(ctx, raw)
	if err != nil {
		return nil, err
	}
	input, err := validateOSM(ctx, m, decoded, manifest, config)
	if err != nil {
		return nil, err
	}
	input.PBF = raw
	return input, nil
}

// Converted/extracted PBFs retain their derived identity and a checked immediate
// parent object. The existing XML-only acquired contract remains original-only.
func acquiredPBF(ctx context.Context, root *os.Root, manifest []byte) (Manifest, []byte, error) {
	if len(manifest) > ManifestLimit {
		return Manifest{}, nil, issue(413, "PAYLOAD_TOO_LARGE", "manifest")
	}
	if err := strict(manifest); err != nil {
		return Manifest{}, nil, err
	}
	var fields map[string]json.RawMessage
	if json.Unmarshal(manifest, &fields) != nil {
		return Manifest{}, nil, issue(400, "INVALID_MANIFEST", "manifest")
	}
	var kind, parent string
	_ = json.Unmarshal(fields["record_kind"], &kind)
	if kind != "derived" {
		return acquired(ctx, root, manifest, &Observation{})
	}
	if json.Unmarshal(fields["parent_sha256"], &parent) != nil || !checksum.MatchString(parent) {
		return Manifest{}, nil, issue(400, "INVALID_MANIFEST", "parent_sha256")
	}
	// Reuse the exact acquired-object checks without relabelling the stored
	// source manifest or bytes. Only the internal envelope check is normalized.
	if !bytes.Equal(fields["original_object_uri"], []byte("null")) {
		return Manifest{}, nil, issue(400, "INVALID_MANIFEST", "original_object_uri")
	}
	fields["record_kind"] = json.RawMessage(`"original"`)
	fields["original_object_uri"] = fields["derived_object_uri"]
	normalized, _ := json.Marshal(fields)
	m, raw, err := acquired(ctx, root, normalized, &Observation{})
	if err != nil {
		return m, nil, err
	}
	if parent == m.SHA256 {
		return m, nil, issue(400, "INVALID_MANIFEST", "parent_sha256")
	}
	path := "data/originals/sha256/" + parent[:2] + "/" + parent + "/original"
	f, err := root.Open(path)
	if err != nil {
		return m, nil, issue(400, "PBF_PARENT_UNAVAILABLE", "parent_sha256")
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() {
		return m, nil, issue(400, "PBF_PARENT_UNAVAILABLE", "parent_sha256")
	}
	b, err := bounded(f, AcquiredLimit)
	if err != nil {
		return m, nil, err
	}
	if digest.Hex(b) != parent {
		return m, nil, issue(400, "HASH_MISMATCH", "parent_sha256")
	}
	if ctx.Err() != nil {
		return m, nil, issue(408, "CANCELLED", "worker")
	}
	m.RecordKind = "derived"
	m.OriginalURI = ""
	return m, raw, nil
}

func malformedPBF() error { return issue(400, "MALFORMED_OSM_PBF", "pbf") }

func decodePBF(ctx context.Context, raw []byte) ([]byte, error) {
	r := bytes.NewReader(raw)
	var output bytes.Buffer
	output.WriteString(`<osm version="0.6">`)
	enc := xml.NewEncoder(&output)
	header, expanded, count, refs := false, 0, 0, 0
	for r.Len() > 0 {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		var size uint32
		if binary.Read(r, binary.BigEndian, &size) != nil || size == 0 || size >= 65536 || uint64(size) > uint64(r.Len()) {
			return nil, malformedPBF()
		}
		hraw := make([]byte, int(size))
		_, _ = io.ReadFull(r, hraw)
		h := &pb.BlobHeader{}
		if proto.Unmarshal(hraw, h) != nil || h.GetDatasize() <= 0 || h.GetDatasize() > AcquiredLimit || int64(h.GetDatasize()) > int64(r.Len()) {
			return nil, malformedPBF()
		}
		braw := make([]byte, int(h.GetDatasize()))
		_, _ = io.ReadFull(r, braw)
		blob := &pb.Blob{}
		if proto.Unmarshal(braw, blob) != nil {
			return nil, malformedPBF()
		}
		data, err := pbfData(blob, ExpandedLimit-expanded)
		if err != nil {
			return nil, err
		}
		expanded += len(data)
		if h.GetType() == "OSMHeader" && !header {
			block := &pb.HeaderBlock{}
			if proto.Unmarshal(data, block) != nil {
				return nil, malformedPBF()
			}
			schema := false
			for _, feature := range block.RequiredFeatures {
				switch feature {
				case "OsmSchema-V0.6":
					schema = true
				case "DenseNodes":
				default:
					return nil, issue(422, "PBF_FEATURE_DISABLED", "pbf.required_features")
				}
			}
			if !schema {
				return nil, malformedPBF()
			}
			header = true
			continue
		}
		if !header || h.GetType() != "OSMData" {
			return nil, malformedPBF()
		}
		emit := func(el OSMElement) error {
			if ctx.Err() != nil {
				return issue(408, "CANCELLED", "worker")
			}
			count++
			refs += len(el.Nodes) + len(el.Members)
			if count > OSMElementLimit || refs > OSMReferenceLimit {
				return issue(422, "TOO_COMPLEX", "pbf.elements_references")
			}
			if err := enc.Encode(el); err != nil {
				return malformedPBF()
			}
			if output.Len() > ExpandedLimit {
				return issue(413, "PAYLOAD_TOO_LARGE", "pbf.decoded_xml")
			}
			return nil
		}
		if err := decodePBFPrimitive(ctx, data, OSMElementLimit, OSMReferenceLimit, emit); err != nil {
			return nil, err
		}
	}
	if !header {
		return nil, malformedPBF()
	}
	if enc.Flush() != nil {
		return nil, malformedPBF()
	}
	output.WriteString(`</osm>`)
	if output.Len() > ExpandedLimit {
		return nil, issue(413, "PAYLOAD_TOO_LARGE", "pbf.decoded_xml")
	}
	return output.Bytes(), nil
}

// Shared block decoder keeps bounded and disk-backed preparation on the same wire rules.
func decodePBFPrimitive(ctx context.Context, data []byte, maxElements, maxStrings int, emit func(OSMElement) error) error {
	block := &pb.PrimitiveBlock{}
	if (proto.UnmarshalOptions{RecursionLimit: DepthLimit}).Unmarshal(data, block) != nil || block.Stringtable == nil || block.GetGranularity() <= 0 {
		return malformedPBF()
	}
	b := pbfBlock{PrimitiveBlock: block, table: block.Stringtable.S, maxElements: maxElements, emit: emit}
	if len(b.table) == 0 || len(b.table) > maxStrings || len(b.table[0]) != 0 {
		return malformedPBF()
	}
	for _, s := range b.table {
		if !utf8.ValidString(s) || len(s) > 4096 {
			return issue(400, "INVALID_OSM_TAG", "pbf.string_table")
		}
	}
	for _, group := range block.Primitivegroup {
		if err := b.group(group); err != nil {
			return err
		}
	}
	return nil
}

// pbfBlock is one block with what its elements refer to.
type pbfBlock struct {
	*pb.PrimitiveBlock
	table       []string
	maxElements int
	emit        func(OSMElement) error
}

func (b pbfBlock) group(group *pb.PrimitiveGroup) error {
	if group == nil || len(group.Changesets) != 0 {
		return malformedPBF()
	}
	for _, node := range group.Nodes {
		if err := b.node(node); err != nil {
			return err
		}
	}
	if group.Dense != nil {
		if err := b.dense(group.Dense); err != nil {
			return err
		}
	}
	for _, way := range group.Ways {
		if err := b.way(way); err != nil {
			return err
		}
	}
	for _, relation := range group.Relations {
		if err := b.relation(relation); err != nil {
			return err
		}
	}
	return nil
}

func (b pbfBlock) node(node *pb.Node) error {
	lat, lon, err := pbfCoordinates(b.PrimitiveBlock, node.GetLat(), node.GetLon())
	if err != nil {
		return err
	}
	tags, err := pbfTags(b.table, node.Keys, node.Vals)
	if err != nil {
		return err
	}
	return b.emit(OSMElement{XMLName: xml.Name{Local: "node"}, ID: node.GetId(), Lat: &lat, Lon: &lon, Tags: tags, Visible: pbfVisible(node.Info)})
}

// dense nodes hold the differences of their IDs and positions, and the tags of all nodes in one list.
func (b pbfBlock) dense(d *pb.DenseNodes) error {
	if !denseLengths(d) || len(d.Id) > b.maxElements {
		return malformedPBF()
	}
	var id, lat, lon int64
	rest := d.KeysVals
	for i := range d.Id {
		if !advance(&id, d.Id[i]) || !advance(&lat, d.Lat[i]) || !advance(&lon, d.Lon[i]) {
			return malformedPBF()
		}
		y, x, err := pbfCoordinates(b.PrimitiveBlock, lat, lon)
		if err != nil {
			return err
		}
		tags := []OSMTag{}
		if len(d.KeysVals) > 0 {
			if tags, rest, err = denseTags(b.table, rest); err != nil {
				return err
			}
		}
		visible := ""
		if d.Denseinfo != nil && len(d.Denseinfo.Visible) > 0 && !d.Denseinfo.Visible[i] {
			visible = "false"
		}
		if err = b.emit(OSMElement{XMLName: xml.Name{Local: "node"}, ID: id, Lat: &y, Lon: &x, Tags: tags, Visible: visible}); err != nil {
			return err
		}
	}
	if len(rest) != 0 {
		return malformedPBF()
	}
	return nil
}

// denseLengths wants one value for every node in each list, or an empty list where it is optional.
func denseLengths(d *pb.DenseNodes) bool {
	if len(d.Id) != len(d.Lat) || len(d.Id) != len(d.Lon) {
		return false
	}
	if i := d.Denseinfo; i != nil {
		for _, n := range []int{len(i.Version), len(i.Timestamp), len(i.Changeset), len(i.Uid), len(i.UserSid), len(i.Visible)} {
			if n != 0 && n != len(d.Id) {
				return false
			}
		}
	}
	return true
}

// denseTags reads the key and value pairs of one node up to its 0, and gives the rest of the list.
func denseTags(table []string, list []int32) ([]OSMTag, []int32, error) {
	tags := []OSMTag{}
	for len(list) > 0 && list[0] != 0 {
		if len(list) < 2 || list[0] < 0 || list[1] < 0 {
			return nil, nil, malformedPBF()
		}
		pair, err := pbfTags(table, []uint32{uint32(list[0])}, []uint32{uint32(list[1])})
		if err != nil {
			return nil, nil, err
		}
		tags, list = append(tags, pair...), list[2:]
	}
	if len(list) == 0 {
		return nil, nil, malformedPBF()
	}
	return tags, list[1:], nil
}

func (b pbfBlock) way(way *pb.Way) error {
	if len(way.ProtoReflect().GetUnknown()) != 0 {
		return issue(422, "PBF_FEATURE_DISABLED", "pbf.way_extensions")
	}
	tags, err := pbfTags(b.table, way.Keys, way.Vals)
	if err != nil {
		return err
	}
	if len(way.Refs) > OSMReferenceLimit {
		return issue(422, "TOO_COMPLEX", "pbf.references")
	}
	el := OSMElement{XMLName: xml.Name{Local: "way"}, ID: way.GetId(), Tags: tags, Visible: pbfVisible(way.Info)}
	var ref int64
	for _, delta := range way.Refs {
		if !advance(&ref, delta) {
			return malformedPBF()
		}
		el.Nodes = append(el.Nodes, OSMRef{Ref: ref})
	}
	return b.emit(el)
}

func (b pbfBlock) relation(rel *pb.Relation) error {
	if len(rel.Memids) != len(rel.RolesSid) || len(rel.Memids) != len(rel.Types) {
		return malformedPBF()
	}
	if len(rel.Memids) > OSMReferenceLimit {
		return issue(422, "TOO_COMPLEX", "pbf.references")
	}
	tags, err := pbfTags(b.table, rel.Keys, rel.Vals)
	if err != nil {
		return err
	}
	el := OSMElement{XMLName: xml.Name{Local: "relation"}, ID: rel.GetId(), Tags: tags, Visible: pbfVisible(rel.Info)}
	kinds := [...]string{"node", "way", "relation"}
	var ref int64
	for i, delta := range rel.Memids {
		role, kind := rel.RolesSid[i], int(rel.Types[i])
		if !advance(&ref, delta) || role < 0 || int64(role) >= int64(len(b.table)) || kind < 0 || kind >= len(kinds) {
			return malformedPBF()
		}
		el.Members = append(el.Members, OSMMember{Type: kinds[kind], Ref: ref, Role: b.table[role]})
	}
	return b.emit(el)
}

// advance adds the difference to the value, unless the sum does not fit.
func advance(value *int64, delta int64) (ok bool) {
	*value, ok = pbfAdd(*value, delta)
	return ok
}

func pbfData(blob *pb.Blob, remaining int) ([]byte, error) {
	if remaining < 0 {
		return nil, issue(413, "PAYLOAD_TOO_LARGE", "pbf.expanded_bytes")
	}
	var data []byte
	switch v := blob.Data.(type) {
	case *pb.Blob_Raw:
		data = v.Raw
		if len(data) > remaining {
			return nil, issue(413, "PAYLOAD_TOO_LARGE", "pbf.expanded_bytes")
		}
		if blob.RawSize != nil && int64(blob.GetRawSize()) != int64(len(data)) {
			return nil, malformedPBF()
		}
	case *pb.Blob_ZlibData:
		if blob.RawSize == nil || blob.GetRawSize() < 0 {
			return nil, malformedPBF()
		}
		if int64(blob.GetRawSize()) > int64(remaining) {
			return nil, issue(413, "PAYLOAD_TOO_LARGE", "pbf.expanded_bytes")
		}
		r := bytes.NewReader(v.ZlibData)
		z, err := zlib.NewReader(r)
		if err != nil {
			return nil, malformedPBF()
		}
		data, err = bounded(z, remaining)
		_ = z.Close()
		if err != nil {
			return nil, err
		}
		if len(data) != int(blob.GetRawSize()) || r.Len() != 0 {
			return nil, malformedPBF()
		}
	default:
		return nil, issue(422, "PBF_COMPRESSION_DISABLED", "pbf.compression")
	}
	return data, nil
}

func pbfTags(table []string, keys, vals []uint32) ([]OSMTag, error) {
	if len(keys) != len(vals) {
		return nil, malformedPBF()
	}
	tags := make([]OSMTag, 0, len(keys))
	for i, k := range keys {
		if uint64(k) >= uint64(len(table)) || uint64(vals[i]) >= uint64(len(table)) {
			return nil, malformedPBF()
		}
		tags = append(tags, OSMTag{Key: string(table[k]), Value: string(table[vals[i]])})
	}
	return tags, nil
}
func pbfVisible(i *pb.Info) string {
	if i != nil && i.Visible != nil && !*i.Visible {
		return "false"
	}
	return ""
}
func pbfAdd(a, b int64) (int64, bool) {
	if b > 0 && a > math.MaxInt64-b || b < 0 && a < math.MinInt64-b {
		return 0, false
	}
	return a + b, true
}
func pbfCoordinates(block *pb.PrimitiveBlock, lat, lon int64) (float64, float64, error) {
	g := int64(block.GetGranularity())
	coord := func(v, offset int64) (float64, error) {
		if g <= 0 || v > math.MaxInt64/g || v < math.MinInt64/g {
			return 0, malformedPBF()
		}
		n, ok := pbfAdd(v*g, offset)
		if !ok {
			return 0, malformedPBF()
		}
		// Valid WGS84 nanodegrees fit exactly in float64. Divide once by the
		// exact integer scale, avoiding a second rounding through literal 1e-9.
		return float64(n) / 1_000_000_000, nil
	}
	a, err := coord(lat, block.GetLatOffset())
	if err != nil {
		return 0, 0, err
	}
	b, err := coord(lon, block.GetLonOffset())
	return a, b, err
}
