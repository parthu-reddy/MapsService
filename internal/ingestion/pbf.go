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
	table := block.Stringtable.S
	if len(table) == 0 || len(table) > maxStrings || len(table[0]) != 0 {
		return malformedPBF()
	}
	for _, s := range table {
		if !utf8.ValidString(s) || len(s) > 4096 {
			return issue(400, "INVALID_OSM_TAG", "pbf.string_table")
		}
	}
	for _, group := range block.Primitivegroup {
		if group == nil || len(group.Changesets) != 0 {
			return malformedPBF()
		}
		for _, node := range group.Nodes {
			lat, lon, err := pbfCoordinates(block, node.GetLat(), node.GetLon())
			if err != nil {
				return err
			}
			tags, err := pbfTags(table, node.Keys, node.Vals)
			if err != nil {
				return err
			}
			el := OSMElement{XMLName: xml.Name{Local: "node"}, ID: node.GetId(), Lat: &lat, Lon: &lon, Tags: tags, Visible: pbfVisible(node.Info)}
			if err = emit(el); err != nil {
				return err
			}
		}
		if d := group.Dense; d != nil {
			if len(d.Id) != len(d.Lat) || len(d.Id) != len(d.Lon) || len(d.Id) > maxElements {
				return malformedPBF()
			}
			if i := d.Denseinfo; i != nil {
				for _, n := range []int{len(i.Version), len(i.Timestamp), len(i.Changeset), len(i.Uid), len(i.UserSid), len(i.Visible)} {
					if n != 0 && n != len(d.Id) {
						return malformedPBF()
					}
				}
			}
			var id, lat, lon int64
			pos := 0
			for i := range d.Id {
				var ok bool
				if id, ok = pbfAdd(id, d.Id[i]); !ok {
					return malformedPBF()
				}
				if lat, ok = pbfAdd(lat, d.Lat[i]); !ok {
					return malformedPBF()
				}
				if lon, ok = pbfAdd(lon, d.Lon[i]); !ok {
					return malformedPBF()
				}
				a, b, err := pbfCoordinates(block, lat, lon)
				if err != nil {
					return err
				}
				tags := []OSMTag{}
				if len(d.KeysVals) > 0 {
					terminated := false
					for pos < len(d.KeysVals) {
						k := d.KeysVals[pos]
						pos++
						if k == 0 {
							terminated = true
							break
						}
						if pos >= len(d.KeysVals) || k < 0 || d.KeysVals[pos] < 0 {
							return malformedPBF()
						}
						pair, err := pbfTags(table, []uint32{uint32(k)}, []uint32{uint32(d.KeysVals[pos])})
						if err != nil {
							return err
						}
						pos++
						tags = append(tags, pair...)
					}
					if !terminated {
						return malformedPBF()
					}
				}
				visible := ""
				if d.Denseinfo != nil && len(d.Denseinfo.Visible) > 0 && !d.Denseinfo.Visible[i] {
					visible = "false"
				}
				if err = emit(OSMElement{XMLName: xml.Name{Local: "node"}, ID: id, Lat: &a, Lon: &b, Tags: tags, Visible: visible}); err != nil {
					return err
				}
			}
			if pos != len(d.KeysVals) {
				return malformedPBF()
			}
		}
		for _, way := range group.Ways {
			if len(way.ProtoReflect().GetUnknown()) != 0 {
				return issue(422, "PBF_FEATURE_DISABLED", "pbf.way_extensions")
			}
			tags, err := pbfTags(table, way.Keys, way.Vals)
			if err != nil {
				return err
			}
			el := OSMElement{XMLName: xml.Name{Local: "way"}, ID: way.GetId(), Tags: tags, Visible: pbfVisible(way.Info)}
			var ref int64
			if len(way.Refs) > OSMReferenceLimit {
				return issue(422, "TOO_COMPLEX", "pbf.references")
			}
			for _, delta := range way.Refs {
				var ok bool
				if ref, ok = pbfAdd(ref, delta); !ok {
					return malformedPBF()
				}
				el.Nodes = append(el.Nodes, OSMRef{Ref: ref})
			}
			if err = emit(el); err != nil {
				return err
			}
		}
		for _, rel := range group.Relations {
			if len(rel.Memids) != len(rel.RolesSid) || len(rel.Memids) != len(rel.Types) {
				return malformedPBF()
			}
			if len(rel.Memids) > OSMReferenceLimit {
				return issue(422, "TOO_COMPLEX", "pbf.references")
			}
			tags, err := pbfTags(table, rel.Keys, rel.Vals)
			if err != nil {
				return err
			}
			el := OSMElement{XMLName: xml.Name{Local: "relation"}, ID: rel.GetId(), Tags: tags, Visible: pbfVisible(rel.Info)}
			var ref int64
			for i, delta := range rel.Memids {
				var ok bool
				if ref, ok = pbfAdd(ref, delta); !ok {
					return malformedPBF()
				}
				role, typ := rel.RolesSid[i], int(rel.Types[i])
				if role < 0 || int64(role) >= int64(len(table)) || typ < 0 || typ > 2 {
					return malformedPBF()
				}
				el.Members = append(el.Members, OSMMember{Type: []string{"node", "way", "relation"}[typ], Ref: ref, Role: string(table[role])})
			}
			if err = emit(el); err != nil {
				return err
			}
		}
	}
	return nil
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
