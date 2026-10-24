// Package ingestion validates bounded acquired objects for inactive staging.
// It never fetches URLs, extracts archives, repairs geometry or activates data.
package ingestion

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"math"
	"os"
	"regexp"
	"strconv"
)

// These engineering limits are deliberately tiny, not national import budgets.
const AcquiredLimit = 1048576
const ExpandedLimit = 2097152
const ManifestLimit = 65536
const FeatureLimit = 1000
const VertexLimit = 10000
const DepthLimit = 64

type Issue struct {
	Status int    `json:"status"`
	Code   string `json:"code"`
	Field  string `json:"field"`
}

func (i *Issue) Error() string                   { return i.Code + ":" + i.Field }
func issue(status int, code, field string) error { return &Issue{status, code, field} }
func Digest(raw []byte) string                   { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }

type Manifest struct {
	SchemaVersion int    `json:"schema_version"`
	SourceID      string `json:"source_id"`
	RecordKind    string `json:"record_kind"`
	SHA256        string `json:"sha256"`
	Bytes         int64  `json:"bytes"`
	OriginalURI   string `json:"original_object_uri"`
	CRS           string `json:"crs_declared"`
	Synthetic     bool   `json:"synthetic"`
	Acquisition   string `json:"acquisition_status"`
	Availability  string `json:"availability_gate"`
}
type Feature struct {
	Geometry   json.RawMessage
	Properties json.RawMessage
}
type Object struct {
	Manifest                     Manifest
	ManifestSHA                  string
	SRID                         int
	Features                     []Feature
	AcquiredBytes, ExpandedBytes int
}
type Observation struct {
	Stages        []string `json:"stages"`
	AcquiredBytes int      `json:"acquired_bytes"`
	ExpandedBytes int      `json:"expanded_bytes"`
}

var sourceID = regexp.MustCompile(`^[a-z0-9][a-z0-9_-]{0,79}$`)
var checksum = regexp.MustCompile(`^[a-f0-9]{64}$`)
var ReleaseID = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

// strict rejects duplicate keys, excess nesting, external JSON references and
// trailing documents before any decoding into an application representation.
func strict(raw []byte) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var walk func(int) error
	walk = func(depth int) error {
		if depth > DepthLimit {
			return issue(422, "TOO_COMPLEX", "json.depth")
		}
		t, err := d.Token()
		if err != nil {
			return issue(400, "MALFORMED_JSON", "json")
		}
		if delim, ok := t.(json.Delim); ok {
			switch delim {
			case '{':
				seen := map[string]bool{}
				for d.More() {
					k, e := d.Token()
					if e != nil {
						return issue(400, "MALFORMED_JSON", "json")
					}
					key, ok := k.(string)
					if !ok || seen[key] {
						return issue(400, "DUPLICATE_KEY", "json")
					}
					seen[key] = true
					if key == "$ref" || key == "href" {
						return issue(400, "EXTERNAL_REFERENCE_DISABLED", "json")
					}
					if err := walk(depth + 1); err != nil {
						return err
					}
				}
			case '[':
				for d.More() {
					if err := walk(depth + 1); err != nil {
						return err
					}
				}
			default:
				return issue(400, "MALFORMED_JSON", "json")
			}
			if _, err := d.Token(); err != nil {
				return issue(400, "MALFORMED_JSON", "json")
			}
		}
		return nil
	}
	if err := walk(0); err != nil {
		return err
	}
	if _, err := d.Token(); err != io.EOF {
		return issue(400, "MALFORMED_JSON", "json.trailing")
	}
	return nil
}
func bounded(r io.Reader, limit int) ([]byte, error) {
	raw, err := io.ReadAll(io.LimitReader(r, int64(limit)+1))
	if len(raw) > limit {
		return nil, issue(413, "PAYLOAD_TOO_LARGE", "bytes")
	}
	if err != nil {
		return nil, issue(400, "MALFORMED_INPUT", "bytes")
	}
	return raw, nil
}
func LoadManifest(raw []byte) (Manifest, error) {
	var m Manifest
	if len(raw) > ManifestLimit {
		return m, issue(413, "PAYLOAD_TOO_LARGE", "manifest")
	}
	if err := strict(raw); err != nil {
		return m, err
	}
	if err := json.Unmarshal(raw, &m); err != nil {
		return m, issue(400, "INVALID_MANIFEST", "manifest")
	}
	var fields map[string]json.RawMessage
	_ = json.Unmarshal(raw, &fields)
	for _, key := range []string{"schema_version", "source_id", "record_kind", "sha256", "bytes", "original_object_uri", "crs_declared", "synthetic", "acquisition_status", "availability_gate"} {
		if len(fields[key]) == 0 || bytes.Equal(fields[key], []byte("null")) {
			return m, issue(400, "INVALID_MANIFEST", key)
		}
	}
	if m.SchemaVersion != 1 || !sourceID.MatchString(m.SourceID) || !checksum.MatchString(m.SHA256) || m.RecordKind != "original" || m.Bytes < 1 || m.Acquisition != "acquired" || m.Availability != "passed" {
		return m, issue(400, "INVALID_MANIFEST", "acquisition")
	}
	want := "data/originals/sha256/" + m.SHA256[:2] + "/" + m.SHA256 + "/original"
	if m.OriginalURI != want {
		return m, issue(400, "INVALID_OBJECT_PATH", "original_object_uri")
	}
	return m, nil
}

func acquired(ctx context.Context, root *os.Root, manifest []byte, observed *Observation) (Manifest, []byte, error) {
	m, err := LoadManifest(manifest)
	if err != nil {
		return m, nil, err
	}
	if m.Bytes > AcquiredLimit {
		return m, nil, issue(413, "PAYLOAD_TOO_LARGE", "acquired_bytes")
	}
	f, err := root.Open(m.OriginalURI)
	if err != nil {
		return m, nil, issue(400, "OBJECT_UNAVAILABLE", "original_object_uri")
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() {
		return m, nil, issue(400, "INVALID_OBJECT", "original_object_uri")
	}
	raw, err := bounded(f, AcquiredLimit)
	observed.AcquiredBytes = len(raw)
	if err != nil {
		return m, nil, err
	}
	if int64(len(raw)) != m.Bytes || Digest(raw) != m.SHA256 {
		return m, nil, issue(400, "HASH_MISMATCH", "sha256")
	}
	observed.Stages = append(observed.Stages, "hash_verified")
	if err := ctx.Err(); err != nil {
		return m, nil, issue(408, "CANCELLED", "worker")
	}
	return m, raw, nil
}

// Validate takes an already acquired immutable P01 manifest. A bounded snapshot
// is hashed before decompression/parsing, closing a hash/reopen mutation window.
func Validate(ctx context.Context, root *os.Root, manifest []byte, format, compression string, observed *Observation) (*Object, error) {
	observed.Stages = []string{}
	m, raw, err := acquired(ctx, root, manifest, observed)
	if err != nil {
		return nil, err
	}
	if format != "geojson" {
		return nil, issue(400, "FORMAT_DISABLED", "format")
	}
	switch compression {
	case "none":
	case "gzip":
		z, err := gzip.NewReader(bytes.NewReader(raw))
		if err != nil {
			return nil, issue(400, "MALFORMED_COMPRESSION", "gzip")
		}
		raw, err = bounded(z, ExpandedLimit)
		_ = z.Close()
		if err != nil {
			return nil, err
		}
	default:
		return nil, issue(400, "COMPRESSION_DISABLED", "compression")
	}
	observed.ExpandedBytes = len(raw)
	observed.Stages = append(observed.Stages, "decoded")
	if err := strict(raw); err != nil {
		return nil, err
	}
	srid := 0
	switch m.CRS {
	case "EPSG:4326":
		srid = 4326
	case "EPSG:3857":
		srid = 3857
	default:
		return nil, issue(422, "CRS_UNRESOLVED", "crs_declared")
	}
	features, err := parseFeatures(ctx, raw, srid)
	if err != nil {
		return nil, err
	}
	observed.Stages = append(observed.Stages, "parsed")
	return &Object{m, Digest(manifest), srid, features, observed.AcquiredBytes, len(raw)}, nil
}

func parseFeatures(ctx context.Context, raw []byte, srid int) ([]Feature, error) {
	var collection struct {
		Type     string            `json:"type"`
		Features []json.RawMessage `json:"features"`
		CRS      json.RawMessage   `json:"crs"`
	}
	if json.Unmarshal(raw, &collection) != nil || collection.Type != "FeatureCollection" || len(collection.Features) == 0 {
		return nil, issue(400, "MALFORMED_GEOJSON", "collection")
	}
	if len(collection.CRS) > 0 {
		return nil, issue(422, "CRS_UNRESOLVED", "collection.crs")
	}
	if len(collection.Features) > FeatureLimit {
		return nil, issue(422, "TOO_COMPLEX", "features")
	}
	result := make([]Feature, 0, len(collection.Features))
	vertices := 0
	for i, rawFeature := range collection.Features {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		field := "features[" + strconv.Itoa(i) + "]"
		var f struct {
			Type       string          `json:"type"`
			Geometry   json.RawMessage `json:"geometry"`
			Properties json.RawMessage `json:"properties"`
			CRS        json.RawMessage `json:"crs"`
		}
		if json.Unmarshal(rawFeature, &f) != nil || f.Type != "Feature" {
			return nil, issue(400, "MALFORMED_GEOJSON", field)
		}
		if len(f.CRS) > 0 {
			return nil, issue(422, "CRS_UNRESOLVED", field+".crs")
		}
		var g struct {
			Type        string          `json:"type"`
			Coordinates json.RawMessage `json:"coordinates"`
			CRS         json.RawMessage `json:"crs"`
		}
		if json.Unmarshal(f.Geometry, &g) != nil || len(g.Coordinates) == 0 {
			return nil, issue(400, "MALFORMED_GEOJSON", field+".geometry")
		}
		if len(g.CRS) > 0 {
			return nil, issue(422, "CRS_UNRESOLVED", field+".geometry.crs")
		}
		depth := 0
		switch g.Type {
		case "Point":
			depth = 0
		case "LineString", "MultiPoint":
			depth = 1
		case "Polygon", "MultiLineString":
			depth = 2
		case "MultiPolygon":
			depth = 3
		default:
			return nil, issue(400, "GEOMETRY_TYPE_DISABLED", field+".geometry.type")
		}
		var coordinates any
		d := json.NewDecoder(bytes.NewReader(g.Coordinates))
		d.UseNumber()
		if d.Decode(&coordinates) != nil {
			return nil, issue(400, "MALFORMED_GEOJSON", field+".geometry.coordinates")
		}
		var check func(any, int) error
		check = func(value any, level int) error {
			a, ok := value.([]any)
			if !ok || len(a) == 0 {
				return issue(422, "INVALID_COORDINATE", field+".geometry.coordinates")
			}
			if level > 0 {
				for _, child := range a {
					if err := check(child, level-1); err != nil {
						return err
					}
				}
				return nil
			}
			if len(a) != 2 {
				return issue(422, "INVALID_COORDINATE", field+".geometry.coordinates")
			}
			for axis, n := range a {
				v, ok := n.(json.Number)
				if !ok {
					return issue(422, "INVALID_COORDINATE", field+".geometry.coordinates")
				}
				x, err := v.Float64()
				limit := 20037508.342789244
				if srid == 4326 {
					limit = 180
					if axis == 1 {
						limit = 90
					}
				}
				if err != nil || math.IsNaN(x) || math.IsInf(x, 0) || math.Abs(x) > limit {
					return issue(422, "INVALID_COORDINATE", field+".geometry.coordinates")
				}
			}
			vertices++
			if vertices > VertexLimit {
				return issue(422, "TOO_COMPLEX", "vertices")
			}
			return nil
		}
		if err := check(coordinates, depth); err != nil {
			return nil, err
		}
		if len(f.Properties) == 0 || string(f.Properties) == "null" {
			f.Properties = json.RawMessage(`{}`)
		}
		var properties map[string]json.RawMessage
		if json.Unmarshal(f.Properties, &properties) != nil {
			return nil, issue(400, "MALFORMED_GEOJSON", field+".properties")
		}
		result = append(result, Feature{f.Geometry, f.Properties})
	}
	return result, nil
}
