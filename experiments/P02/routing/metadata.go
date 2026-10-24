package routing

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"unicode/utf8"
)

var ErrAmbiguous = errors.New("ambiguous road binding requires review")
var ErrConflict = errors.New("immutable metadata identity conflicts")

type MetadataError struct {
	Code       string
	HTTPStatus int
}

func (e *MetadataError) Error() string            { return e.Code }
func metadataError(code string, status int) error { return &MetadataError{code, status} }

type SectionBinding struct {
	Graph   string  `json:"graph_release"`
	EdgeID  string  `json:"edge_id"`
	Forward bool    `json:"forward_along_osm_way"`
	From    float64 `json:"source_fraction"`
	To      float64 `json:"target_fraction"`
}
type Record struct {
	ID              string          `json:"id"`
	SubjectKind     string          `json:"subject_kind"`
	SubjectID       string          `json:"subject_id"`
	SubjectRevision string          `json:"subject_revision"`
	Attributes      json.RawMessage `json:"attributes"`
	Binding         *SectionBinding `json:"binding,omitempty"`
	Publication     string          `json:"publication"`
}

var safeID = regexp.MustCompile(`^[a-zA-Z0-9_-]{1,80}$`)

func ValidateRecord(record Record) error {
	if !safeID.MatchString(record.ID) || strings.TrimSpace(record.SubjectID) == "" || strings.TrimSpace(record.SubjectRevision) == "" || !utf8.ValidString(record.SubjectID) || !utf8.ValidString(record.SubjectRevision) || record.Publication != "private_draft" {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	if record.SubjectKind != "road_section" && record.SubjectKind != "saved_route" && record.SubjectKind != "custom_area" {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	if record.SubjectKind == "road_section" {
		b := record.Binding
		if b == nil || !validGraph(b.Graph) || !finiteNonnegative(b.From) || !finiteNonnegative(b.To) || b.From >= b.To || b.To > 1 {
			return metadataError("MALFORMED_REQUEST", 400)
		}
		if id, e := strconv.ParseUint(b.EdgeID, 10, 64); e != nil || id == 0 || strconv.FormatUint(id, 10) != b.EdgeID {
			return metadataError("MALFORMED_REQUEST", 400)
		}
	} else if record.Binding != nil {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	raw, e := json.Marshal(record)
	if e != nil || !validUnicodeJSON(raw) {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	if len(raw) > 65536 {
		return metadataError("PAYLOAD_TOO_LARGE", 413)
	}
	if !validUnicodeJSON(record.Attributes) {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	d := json.NewDecoder(bytes.NewReader(record.Attributes))
	d.UseNumber()
	token, e := d.Token()
	if e != nil || token != json.Delim('{') {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	if e = validateMembers(d, 0, '}'); e != nil {
		return e
	}
	if _, e = d.Token(); e != io.EOF {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	return nil
}
func validateMembers(d *json.Decoder, depth int, closing rune) error {
	if depth > 8 {
		return metadataError("TOO_COMPLEX", 422)
	}
	seen := map[string]bool{}
	count := 0
	for d.More() {
		count++
		if closing == '}' {
			token, e := d.Token()
			if e != nil {
				return metadataError("MALFORMED_REQUEST", 400)
			}
			key, ok := token.(string)
			if !ok || seen[key] {
				return metadataError("MALFORMED_REQUEST", 400)
			}
			seen[key] = true
			if len(key) > 16384 {
				return metadataError("TOO_COMPLEX", 422)
			}
			if depth == 0 && count > 64 {
				return metadataError("TOO_COMPLEX", 422)
			}
		} else if count > 1024 {
			return metadataError("TOO_COMPLEX", 422)
		}
		token, e := d.Token()
		if e != nil {
			return metadataError("MALFORMED_REQUEST", 400)
		}
		switch value := token.(type) {
		case string:
			if len(value) > 16384 {
				return metadataError("TOO_COMPLEX", 422)
			}
		case json.Number:
			if !safeNumber(value.String()) {
				return metadataError("UNSAFE_NUMBER", 422)
			}
		case json.Delim:
			next := rune(']')
			if value == '{' {
				next = '}'
			} else if value != '[' {
				return metadataError("MALFORMED_REQUEST", 400)
			}
			if e = validateMembers(d, depth+1, next); e != nil {
				return e
			}
		}
	}
	t, e := d.Token()
	if e != nil || t != json.Delim(closing) {
		return metadataError("MALFORMED_REQUEST", 400)
	}
	return nil
}

// Compare decimal tokens before floating-point conversion; huge exponents never
// allocate a huge big integer. Raw JSON keeps admitted numeric lexemes intact.
func safeNumber(value string) bool {
	value = strings.TrimPrefix(value, "-")
	exponent := 0
	if index := strings.IndexAny(value, "eE"); index >= 0 {
		v, e := strconv.Atoi(value[index+1:])
		if e != nil {
			digits := strings.ReplaceAll(value[:index], ".", "")
			if strings.Trim(digits, "0") == "" {
				return true
			}
			return strings.HasPrefix(value[index+1:], "-")
		}
		exponent = v
		value = value[:index]
	}
	fraction := 0
	if i := strings.IndexByte(value, '.'); i >= 0 {
		fraction = len(value) - i - 1
		value = value[:i] + value[i+1:]
	}
	digits := strings.TrimLeft(value, "0")
	if digits == "" {
		return true
	}
	// Saturate before adding an untrusted exponent to bounded token lengths.
	if exponent > 100000 {
		return false
	}
	if exponent < -100000 {
		return true
	}
	power := exponent - fraction
	order := len(digits) + power - 1
	if order > 308 {
		return false
	}
	if order == 308 {
		prefix := digits
		if len(prefix) < 17 {
			prefix += strings.Repeat("0", 17-len(prefix))
		}
		first := prefix[:17]
		if first > "17976931348623157" || first == "17976931348623157" && len(prefix) > 17 && strings.Trim(prefix[17:], "0") != "" {
			return false
		}
	}
	integer := digits
	if power < 0 {
		cut := -power
		if cut >= len(digits) {
			return true
		}
		if strings.Trim(digits[len(digits)-cut:], "0") != "" {
			return true
		}
		integer = digits[:len(digits)-cut]
	} else {
		if len(digits)+power > 16 {
			return false
		}
		integer += strings.Repeat("0", power)
	}
	integer = strings.TrimLeft(integer, "0")
	return len(integer) < 16 || len(integer) == 16 && integer <= "9007199254740991"
}
func validUnicodeJSON(raw []byte) bool {
	if !utf8.Valid(raw) || !json.Valid(raw) {
		return false
	}
	// encoding/json replaces lone UTF-16 surrogates; reject them before decoding.
	for i := 0; i < len(raw); i++ {
		if raw[i] != '\\' {
			continue
		}
		i++
		if i >= len(raw) {
			return false
		}
		if raw[i] != 'u' {
			continue
		}
		if i+4 >= len(raw) {
			return false
		}
		n, e := strconv.ParseUint(string(raw[i+1:i+5]), 16, 16)
		if e != nil {
			return false
		}
		i += 4
		if n >= 0xDC00 && n <= 0xDFFF {
			return false
		}
		if n >= 0xD800 && n <= 0xDBFF {
			if i+6 >= len(raw) || raw[i+1] != '\\' || raw[i+2] != 'u' {
				return false
			}
			low, e := strconv.ParseUint(string(raw[i+3:i+7]), 16, 16)
			if e != nil || low < 0xDC00 || low > 0xDFFF {
				return false
			}
			i += 6
		}
	}
	return true
}

// Store is an immutable local engineering prototype, not the production DB/ACL.
// A same-filesystem hard link publishes a synced complete record without overwrite.
type Store struct{ dir string }

func OpenStore(dir string) (*Store, error) {
	if e := os.MkdirAll(dir, 0700); e != nil {
		return nil, e
	}
	s, e := os.Lstat(dir)
	if e != nil || !s.IsDir() || s.Mode()&os.ModeSymlink != 0 {
		return nil, ErrInput
	}
	return &Store{dir}, nil
}
func (s *Store) Put(record Record) error {
	if record.Publication == "" {
		record.Publication = "private_draft"
	}
	if e := ValidateRecord(record); e != nil {
		return e
	}
	raw, e := json.Marshal(record)
	if e != nil {
		return e
	}
	file, e := os.CreateTemp(s.dir, ".metadata-")
	if e != nil {
		return e
	}
	defer os.Remove(file.Name())
	if _, e = file.Write(raw); e != nil {
		file.Close()
		return e
	}
	if e = file.Sync(); e != nil {
		file.Close()
		return e
	}
	if e = file.Close(); e != nil {
		return e
	}
	path := filepath.Join(s.dir, record.ID+".json")
	if e = os.Link(file.Name(), path); e != nil {
		if !os.IsExist(e) {
			return e
		}
		old, err := os.ReadFile(path)
		if err == nil && bytes.Equal(old, raw) {
			return nil
		}
		return ErrConflict
	}
	dir, e := os.Open(s.dir)
	if e != nil {
		return e
	}
	defer dir.Close()
	return dir.Sync()
}
func (s *Store) Get(id string) (Record, error) {
	if !safeID.MatchString(id) {
		return Record{}, ErrInput
	}
	path := filepath.Join(s.dir, id+".json")
	info, e := os.Lstat(path)
	if e != nil {
		return Record{}, e
	}
	if !info.Mode().IsRegular() || info.Size() > 65536 {
		return Record{}, ErrInput
	}
	raw, e := os.ReadFile(path)
	if e != nil {
		return Record{}, e
	}
	if !validUnicodeJSON(raw) {
		return Record{}, metadataError("MALFORMED_REQUEST", 400)
	}
	var record Record
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	if decoder.Decode(&record) != nil {
		return Record{}, metadataError("MALFORMED_REQUEST", 400)
	}
	if e = ValidateRecord(record); e != nil {
		return Record{}, e
	}
	if record.ID != id {
		return Record{}, ErrConflict
	}
	return record, nil
}

type DirectedIdentity struct {
	ID      string
	Forward bool
}
type Selection struct{ walk Walk }

// VerifySelection compares a deliberately selected expected edge sequence. The
// caller's current authorisation/review must be supplied by the later app layer.
// A high matching score or endpoint coincidence never supplies that review.
func VerifySelection(walk Walk, graph string, expected []DirectedIdentity) (Selection, error) {
	if walk.BindingStatus == "ambiguous" {
		return Selection{}, ErrAmbiguous
	}
	if !validGraph(graph) || walk.Graph != graph {
		return Selection{}, ErrGraph
	}
	if len(expected) == 0 || len(expected) != len(walk.Edges) {
		return Selection{}, ErrInput
	}
	for i, edge := range walk.Edges {
		if edge.Graph != graph || edge.Sequence != i || edge.ID != expected[i].ID || edge.Forward != expected[i].Forward || !finiteNonnegative(edge.From) || !finiteNonnegative(edge.To) || edge.From >= edge.To || edge.To > 1 {
			return Selection{}, ErrInput
		}
	}
	copy := walk
	copy.Edges = append([]Edge(nil), walk.Edges...)
	return Selection{copy}, nil
}

type Enrichment struct {
	RecordID   string          `json:"record_id"`
	SubjectID  string          `json:"subject_id"`
	Sequence   int             `json:"sequence"`
	From       float64         `json:"from_fraction"`
	To         float64         `json:"to_fraction"`
	Attributes json.RawMessage `json:"attributes"`
}

func Enrich(selection Selection, currentGraph string, records []Record) ([]Enrichment, error) {
	if !validGraph(currentGraph) || selection.walk.Graph != currentGraph || len(selection.walk.Edges) == 0 {
		return nil, ErrGraph
	}
	out := []Enrichment{}
	for _, record := range records {
		if e := ValidateRecord(record); e != nil {
			return nil, e
		}
		if record.SubjectKind != "road_section" {
			continue
		}
		b := record.Binding
		if b.Graph != currentGraph {
			return nil, ErrGraph
		}
		for _, edge := range selection.walk.Edges {
			if b.EdgeID != edge.ID || b.Forward != edge.Forward {
				continue
			}
			from, to := math.Max(b.From, edge.From), math.Min(b.To, edge.To)
			if from < to {
				out = append(out, Enrichment{record.ID, record.SubjectID, edge.Sequence, from, to, append(json.RawMessage(nil), record.Attributes...)})
			}
		}
	}
	return out, nil
}
func ForSavedPath(routeID, pathRevision string, records []Record) []Record {
	out := []Record{}
	for _, record := range records {
		if record.SubjectKind == "saved_route" && record.SubjectID == routeID && record.SubjectRevision == pathRevision {
			out = append(out, record)
		}
	}
	return out
}
