package ingestion

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/csv"
	"encoding/json"
	"fmt"
	"io"
	"mapsservice.local/maps/internal/platform/digest"
	"math"
	"os"
	"strconv"
	"strings"
	"unicode/utf8"
)

// PostalSource is an engineering derivative, not an admitted dataset. Row IDs
// are scoped to the exact parent hashes in the caller's acquisition manifest.
type PostalSource struct {
	Directory  json.RawMessage `json:"directory"`
	Boundaries json.RawMessage `json:"boundaries"`
	Rows       []PostalRow     `json:"office_source_rows"`
	Features   []PostalFeature `json:"boundary_source_features"`
	Scanned    int             `json:"directory_rows_scanned"`
}
type PostalRow struct {
	Ordinal int      `json:"ordinal"`
	ID      string   `json:"source_office_id"`
	Values  []string `json:"values"`
}
type PostalFeature struct {
	Ordinal int    `json:"sample_ordinal"`
	ID      string `json:"source_feature_id"`
	SHA256  string `json:"sample_feature_sha256"`
}

// AdaptPostalSource maps one explicit acquired CSV layout and an already
// verified selected-source sample. No alternate source discovery, coordinate
// swapping, status inference, deduplication, geometry repair or coverage exists.
func AdaptPostalSource(ctx context.Context, directory io.Reader, sample []byte) (*PostalSource, error) {
	if len(sample) > AcquiredLimit {
		return nil, issue(413, "PAYLOAD_TOO_LARGE", "boundaries")
	}
	if err := strict(sample); err != nil {
		return nil, err
	}
	var collection struct {
		Type     string            `json:"type"`
		Features []json.RawMessage `json:"features"`
	}
	decoder := json.NewDecoder(bytes.NewReader(sample))
	decoder.DisallowUnknownFields()
	if decoder.Decode(&collection) != nil || collection.Type != "FeatureCollection" || len(collection.Features) < 1 || len(collection.Features) > FeatureLimit {
		return nil, issue(400, "INVALID_POSTAL_SAMPLE", "boundaries")
	}
	out := &PostalSource{Rows: []PostalRow{}, Features: []PostalFeature{}}
	pins := map[string]bool{}
	features := []json.RawMessage{}
	for n, raw := range collection.Features {
		if ctx.Err() != nil {
			return nil, issue(408, "SOURCE_CANCELED", "boundaries")
		}
		var f struct {
			Type       string                     `json:"type"`
			Properties map[string]json.RawMessage `json:"properties"`
			Geometry   json.RawMessage            `json:"geometry"`
		}
		var pin string
		if json.Unmarshal(raw, &f) != nil || f.Type != "Feature" || json.Unmarshal(f.Properties["Pincode"], &pin) != nil || !validPIN(pin) {
			return nil, issue(422, "INVALID_POSTAL_SAMPLE", "boundaries")
		}
		var geometry struct{ Type string }
		if json.Unmarshal(f.Geometry, &geometry) != nil || geometry.Type != "Polygon" && geometry.Type != "MultiPolygon" {
			return nil, issue(422, "INVALID_POSTAL_SAMPLE", "geometry")
		}
		id := fmt.Sprintf("sample-feature-%06d", n+1)
		props, _ := json.Marshal(map[string]any{"source_feature_id": id, "country_iso": "IN", "postal_code": pin, "source_properties": f.Properties})
		mapped, _ := json.Marshal(struct {
			Type       string          `json:"type"`
			Properties json.RawMessage `json:"properties"`
			Geometry   json.RawMessage `json:"geometry"`
		}{"Feature", props, f.Geometry})
		features = append(features, mapped)
		out.Features = append(out.Features, PostalFeature{n + 1, id, digest.Hex(raw)})
		pins[pin] = true
	}
	out.Boundaries, _ = json.Marshal(map[string]any{"type": "FeatureCollection", "features": features})
	if len(out.Boundaries) > AcquiredLimit {
		return nil, issue(413, "PAYLOAD_TOO_LARGE", "boundaries")
	}
	// Reuse the application geometry parser and its unchanged vertex/depth caps.
	if _, err := parseFeatures(ctx, out.Boundaries, 4326); err != nil {
		return nil, err
	}
	offices := []Office{}
	provenanceBytes := 0
	var err error
	out.Scanned, err = VisitPostalDirectory(ctx, directory, func(ordinal int, row []string) error {
		if !pins[row[4]] {
			return nil
		}
		if len(offices) >= FeatureLimit {
			return issue(422, "INVALID_OFFICE", "directory")
		}
		for _, value := range row {
			provenanceBytes += len(value)
		}
		if provenanceBytes > AcquiredLimit {
			return issue(413, "PAYLOAD_TOO_LARGE", "directory.provenance")
		}
		o, e := PostalOfficeFromRow(ordinal, row)
		if e != nil {
			return e
		}
		offices = append(offices, o)
		out.Rows = append(out.Rows, PostalRow{ordinal, o.SourceOfficeID, append([]string(nil), row...)})
		return nil
	})
	if err != nil {
		return nil, err
	}
	if len(offices) == 0 {
		return nil, issue(422, "NO_SELECTED_OFFICES", "directory")
	}
	out.Directory, _ = json.Marshal(map[string]any{"schema_version": 1, "country_iso": "IN", "offices": offices})
	if len(out.Directory) > AcquiredLimit {
		return nil, issue(413, "PAYLOAD_TOO_LARGE", "directory")
	}
	return out, nil
}

// VisitPostalDirectory shares the selected acquired CSV layout and unchanged
// byte/row/record limits. The caller chooses its role; visiting rows admits no
// source, infers no geometry or status, and never merges distinct offices.
func VisitPostalDirectory(ctx context.Context, directory io.Reader, visit func(int, []string) error) (int, error) {
	limited := &io.LimitedReader{R: directory, N: (32 << 20) + 1}
	r := csv.NewReader(limited)
	header, err := r.Read()
	want := []string{"circlename", "regionname", "divisionname", "officename", "pincode", "officetype", "delivery", "district", "statename", "latitude", "longitude"}
	if err != nil || !equalCSV(header, want) || visit == nil {
		return 0, issue(400, "INVALID_DIRECTORY_LAYOUT", "directory")
	}
	count := 0
	for {
		if ctx.Err() != nil {
			return count, issue(408, "SOURCE_CANCELED", "directory")
		}
		row, e := r.Read()
		if limited.N <= 0 {
			return count, issue(413, "PAYLOAD_TOO_LARGE", "directory")
		}
		if e == io.EOF {
			return count, nil
		}
		if e != nil || len(row) != len(want) {
			return count, issue(400, "INVALID_DIRECTORY_CSV", "directory")
		}
		size := 0
		for _, value := range row {
			if !utf8.ValidString(value) {
				return count, issue(400, "INVALID_DIRECTORY_CSV", "directory")
			}
			size += len(value)
		}
		if size > 65536 || count >= 200000 {
			return count, issue(422, "TOO_COMPLEX", "directory.record_or_rows")
		}
		count++
		if e = visit(count, row); e != nil {
			return count, e
		}
	}
}

// PostalOfficeFromRow retains exact source tokens and unknown service status.
func PostalOfficeFromRow(ordinal int, row []string) (Office, error) {
	if ordinal < 1 || len(row) != 11 || len(row[3]) < 1 || len(row[3]) > 256 || !validPIN(row[4]) {
		return Office{}, issue(422, "INVALID_OFFICE", "directory")
	}
	o := Office{SourceOfficeID: fmt.Sprintf("directory-row-%06d", ordinal), PostalCode: row[4], Name: row[3], Status: "unknown"}
	lat, lon := row[9], row[10]
	missing := func(s string) bool { return s == "" || s == "NA" }
	if !missing(lat) && !missing(lon) {
		y, ey := strconv.ParseFloat(lat, 64)
		x, ex := strconv.ParseFloat(lon, 64)
		coordinate := []byte("[" + lon + "," + lat + "]")
		if ey != nil || ex != nil || math.IsNaN(x) || math.IsNaN(y) || math.IsInf(x, 0) || math.IsInf(y, 0) || math.Abs(x) > 180 || math.Abs(y) > 90 || !json.Valid(coordinate) {
			return Office{}, issue(422, "INVALID_COORDINATE", "directory")
		}
		o.Coordinates = coordinate
	}
	return o, nil
}

func equalCSV(a, b []string) bool {
	return len(a) == len(b) && bytes.Equal([]byte(strings.Join(a, "\x00")), []byte(strings.Join(b, "\x00")))
}

// ValidatePostalDerivatives explicitly accepts the two adapter outputs as P01
// derivatives. Immediate parent objects are hash-checked with a separate 32 MiB
// streaming budget; the ordinary acquired and geometry budgets are unchanged.
// The exact derived manifests, including pending gates, are staged unchanged.
func ValidatePostalDerivatives(ctx context.Context, root *os.Root, manifests map[string]json.RawMessage) (*Postal, error) {
	normalized := map[string]json.RawMessage{}
	for role, raw := range manifests {
		normalized[role] = raw
	}
	for _, role := range []string{"directory", "boundaries"} {
		raw := manifests[role]
		if len(raw) > ManifestLimit {
			return nil, issue(413, "PAYLOAD_TOO_LARGE", "manifest")
		}
		if err := strict(raw); err != nil {
			return nil, err
		}
		var fields map[string]json.RawMessage
		var kind, parent string
		if json.Unmarshal(raw, &fields) != nil || json.Unmarshal(fields["record_kind"], &kind) != nil || kind != "derived" ||
			json.Unmarshal(fields["parent_sha256"], &parent) != nil || !checksum.MatchString(parent) || !bytes.Equal(fields["original_object_uri"], []byte("null")) {
			return nil, issue(400, "INVALID_MANIFEST", "derived_parent")
		}
		fields["record_kind"] = json.RawMessage(`"original"`)
		fields["original_object_uri"] = fields["derived_object_uri"]
		local, _ := json.Marshal(fields)
		m, err := LoadManifest(local)
		if err != nil || m.SHA256 == parent {
			return nil, issue(400, "INVALID_MANIFEST", "derived_object")
		}
		path := "data/originals/sha256/" + parent[:2] + "/" + parent + "/original"
		file, err := root.Open(path)
		if err != nil {
			return nil, issue(400, "POSTAL_PARENT_UNAVAILABLE", "parent_sha256")
		}
		info, err := file.Stat()
		if err != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > 32<<20 {
			_ = file.Close()
			return nil, issue(413, "PAYLOAD_TOO_LARGE", "parent_bytes")
		}
		h := sha256.New()
		limited := &io.LimitedReader{R: file, N: (32 << 20) + 1}
		buffer := make([]byte, 64<<10)
		for {
			if ctx.Err() != nil {
				_ = file.Close()
				return nil, issue(408, "CANCELLED", "parent_hash")
			}
			n, e := limited.Read(buffer)
			_, _ = h.Write(buffer[:n])
			if e == io.EOF {
				break
			}
			if e != nil || limited.N <= 0 {
				_ = file.Close()
				return nil, issue(400, "INVALID_OBJECT", "parent_hash")
			}
		}
		_ = file.Close()
		if fmt.Sprintf("%x", h.Sum(nil)) != parent {
			return nil, issue(400, "HASH_MISMATCH", "parent_sha256")
		}
		normalized[role] = local
	}
	p, err := ValidatePostal(ctx, root, normalized)
	if err != nil {
		return nil, err
	}
	p.Manifests = manifests
	p.DirectoryManifest.RecordKind, p.Boundaries.Manifest.RecordKind = "derived", "derived"
	p.DirectoryManifest.OriginalURI, p.Boundaries.Manifest.OriginalURI = "", ""
	return p, nil
}
