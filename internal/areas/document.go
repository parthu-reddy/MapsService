// Package areas owns unmounted custom-area drafts. A draft is not validated
// geometry, an admitted coverage result, or a public map feature.
package areas

import (
	"bytes"
	"encoding/json"
	"io"
	"math"
	"math/big"
	"strconv"
	"strings"
	"unicode/utf8"
)

// These inclusive defaults are pinned by config/contracts/limits.v1.json.
const (
	RequestBytes   = 10000000
	MetadataBytes  = 65536
	MetadataFields = 64
	MetadataDepth  = 8
	StringBytes    = 16384
	ArrayItems     = 1024
	// Embedded area metadata includes its implicit UUID/revision-1 binding.
	MetadataEnvelopeBytes = len(`{"subject_kind":"custom_area","subject_id":"00000000-0000-0000-0000-000000000000","subject_revision":"1","attributes":}`)
)

type Issue struct {
	Status int
	Code   string
}

func (e *Issue) Error() string            { return e.Code }
func issue(status int, code string) error { return &Issue{status, code} }

// Document is only constructed by Decode. Its canonical JSON uses sorted
// object keys, retains nonzero numeric lexemes, and never normalizes Unicode text.
// Missing optional members and explicit null remain distinct.
type Document struct{ raw []byte }

func (d Document) JSON() []byte { return bytes.Clone(d.raw) }

// Decode is a bounded application contract, independent of HTTP. It accepts
// uncompressed JSON only. A future HTTP adapter must also bound compressed
// input before decompression, use current identity, and require validated W02
// geometry before any feature can become queryable or published.
func Decode(r io.Reader) (Document, error) {
	raw, err := io.ReadAll(io.LimitReader(r, RequestBytes+1))
	if err != nil {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	if len(raw) > RequestBytes {
		return Document{}, issue(413, "PAYLOAD_TOO_LARGE")
	}
	if !utf8.Valid(raw) || !validEscapes(raw) {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	v, err := value(d, 0)
	if err != nil {
		return Document{}, err
	}
	if _, err = d.Token(); err != io.EOF {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	m, ok := v.(map[string]any)
	if !ok {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	for k := range m {
		if k != "name" && k != "address" && k != "category" && k != "attributes" && k != "geometry" {
			return Document{}, issue(400, "MALFORMED_REQUEST")
		}
	}
	name, ok := m["name"].(string)
	if !ok || strings.TrimSpace(name) == "" || len(name) > StringBytes {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	if category, exists := m["category"]; exists && category != nil {
		if s, ok := category.(string); !ok || len(s) > StringBytes {
			return Document{}, issue(400, "MALFORMED_REQUEST")
		}
	}
	if address, exists := m["address"]; exists && address != nil {
		a, ok := address.(map[string]any)
		if !ok || len(a) > MetadataFields {
			return Document{}, issue(400, "MALFORMED_REQUEST")
		}
		for k, v := range a {
			switch k {
			case "formatted", "house_number", "street", "locality", "district", "state", "postal_code", "country_iso":
			default:
				return Document{}, issue(400, "MALFORMED_REQUEST")
			}
			if v == nil {
				continue
			}
			s, ok := v.(string)
			if !ok || len(s) > StringBytes {
				return Document{}, issue(400, "MALFORMED_REQUEST")
			}
			if k == "country_iso" && (len(s) != 2 || s[0] < 'A' || s[0] > 'Z' || s[1] < 'A' || s[1] > 'Z') {
				return Document{}, issue(400, "MALFORMED_REQUEST")
			}
		}
	}
	a, ok := m["attributes"].(map[string]any)
	if !ok {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	// Count submitted attribute bytes before canonicalization: padding cannot
	// evade the record byte budget. Geometry has its own W02 complexity policy.
	var members map[string]json.RawMessage
	if json.Unmarshal(raw, &members) != nil {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	canonicalAttributes, _ := json.Marshal(a)
	if len(members["attributes"])+MetadataEnvelopeBytes > MetadataBytes || len(canonicalAttributes)+MetadataEnvelopeBytes > MetadataBytes {
		return Document{}, issue(413, "PAYLOAD_TOO_LARGE")
	}
	if len(a) > MetadataFields {
		return Document{}, issue(422, "TOO_COMPLEX")
	}
	if err = metadata(a, 0); err != nil {
		return Document{}, err
	}
	g, ok := m["geometry"].(map[string]any)
	if !ok || len(g) != 2 || g["type"] != "Polygon" && g["type"] != "MultiPolygon" {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	if _, ok = g["coordinates"].([]any); !ok {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	canonical, err := json.Marshal(m)
	if err != nil {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	return Document{canonical}, nil
}

func metadata(v any, depth int) error {
	switch x := v.(type) {
	case map[string]any:
		if depth > MetadataDepth {
			return issue(422, "TOO_COMPLEX")
		}
		for k, c := range x {
			if len(k) > StringBytes {
				return issue(422, "TOO_COMPLEX")
			}
			n := depth
			switch c.(type) {
			case map[string]any, []any:
				n++
			}
			if err := metadata(c, n); err != nil {
				return err
			}
		}
	case []any:
		if depth > MetadataDepth || len(x) > ArrayItems {
			return issue(422, "TOO_COMPLEX")
		}
		for _, c := range x {
			n := depth
			switch c.(type) {
			case map[string]any, []any:
				n++
			}
			if err := metadata(c, n); err != nil {
				return err
			}
		}
	case string:
		if len(x) > StringBytes {
			return issue(422, "TOO_COMPLEX")
		}
	}
	return nil
}

func value(d *json.Decoder, depth int) (any, error) {
	// Hard parser depth protects the entire request before metadata/geometry
	// validation. It allows metadata depth 8 inside the request envelope.
	if depth > 16 {
		return nil, issue(422, "TOO_COMPLEX")
	}
	t, err := d.Token()
	if err != nil {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	switch x := t.(type) {
	case json.Delim:
		switch x {
		case '{':
			m := map[string]any{}
			for d.More() {
				k, e := d.Token()
				s, ok := k.(string)
				if e != nil || !ok || strings.ContainsRune(s, 0) {
					return nil, issue(400, "MALFORMED_REQUEST")
				}
				if _, exists := m[s]; exists {
					return nil, issue(400, "DUPLICATE_KEY")
				}
				v, e := value(d, depth+1)
				if e != nil {
					return nil, e
				}
				m[s] = v
			}
			if end, e := d.Token(); e != nil || end != json.Delim('}') {
				return nil, issue(400, "MALFORMED_REQUEST")
			}
			return m, nil
		case '[':
			a := []any{}
			for d.More() {
				v, e := value(d, depth+1)
				if e != nil {
					return nil, e
				}
				a = append(a, v)
			}
			if end, e := d.Token(); e != nil || end != json.Delim(']') {
				return nil, issue(400, "MALFORMED_REQUEST")
			}
			return a, nil
		}
		return nil, issue(400, "MALFORMED_REQUEST")
	case json.Number:
		if len(x) > 1024 {
			return nil, issue(422, "TOO_COMPLEX")
		}
		f, e := strconv.ParseFloat(string(x), 64)
		// Underflow, overflow, and unsafe integral decimal/exponent forms may
		// not silently change values in JavaScript clients or downstream JSON.
		if e != nil || math.IsInf(f, 0) || math.IsNaN(f) {
			return nil, issue(422, "UNSAFE_NUMBER")
		}
		if f == 0 {
			mantissa := strings.Split(strings.ToLower(string(x)), "e")[0]
			if strings.ContainsAny(mantissa, "123456789") {
				return nil, issue(422, "UNSAFE_NUMBER")
			}
			// Canonical zero avoids JSONB scale overflow for 0e-999999999.
			return json.Number("0"), nil
		}
		r, ok := new(big.Rat).SetString(string(x))
		if !ok {
			return nil, issue(422, "UNSAFE_NUMBER")
		}
		if f == 0 && r.Sign() != 0 || r.IsInt() && new(big.Int).Abs(r.Num()).Cmp(big.NewInt(9007199254740991)) > 0 {
			return nil, issue(422, "UNSAFE_NUMBER")
		}
	case string:
		// PostgreSQL text/JSONB cannot represent U+0000.
		if strings.ContainsRune(x, 0) {
			return nil, issue(400, "MALFORMED_REQUEST")
		}
	}
	return t, nil
}

// encoding/json replaces lone UTF-16 surrogate escapes with U+FFFD. Reject
// them instead of silently altering the user's original strings or keys.
func validEscapes(raw []byte) bool {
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
		if n >= 0xdc00 && n <= 0xdfff {
			return false
		}
		if n >= 0xd800 && n <= 0xdbff {
			if i+6 >= len(raw) || raw[i+1] != '\\' || raw[i+2] != 'u' {
				return false
			}
			low, e := strconv.ParseUint(string(raw[i+3:i+7]), 16, 16)
			if e != nil || low < 0xdc00 || low > 0xdfff {
				return false
			}
			i += 6
		}
	}
	return true
}
