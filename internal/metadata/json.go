// Package metadata defines inert, versioned metadata contracts. Domain owners
// keep their own records; sharing these types grants no cross-service writes.
package metadata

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

const (
	RecordBytes = 65536
	Fields      = 64
	Depth       = 8
	StringBytes = 16384
	ArrayItems  = 1024
)

type Issue struct {
	Status int
	Code   string
}

func (e *Issue) Error() string            { return e.Code }
func issue(status int, code string) error { return &Issue{status, code} }

// decode bounds the complete uncompressed contract before constructing values.
// An HTTP adapter must reject unsupported encodings or cap expansion separately.
func decode(r io.Reader) (map[string]any, error) {
	return decodeLimit(r, RecordBytes)
}

func decodeLimit(r io.Reader, limit int) (map[string]any, error) {
	raw, err := io.ReadAll(io.LimitReader(r, int64(limit)+1))
	if err != nil {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	if len(raw) > limit {
		return nil, issue(413, "PAYLOAD_TOO_LARGE")
	}
	if !utf8.Valid(raw) || !validEscapes(raw) {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	v, err := value(d, 0)
	if err != nil {
		return nil, err
	}
	if _, err = d.Token(); err != io.EOF {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	m, ok := v.(map[string]any)
	if !ok {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	return m, nil
}

func value(d *json.Decoder, depth int) (any, error) {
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
				if len(a) >= ArrayItems {
					return nil, issue(422, "TOO_COMPLEX")
				}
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
		if e != nil || math.IsInf(f, 0) || math.IsNaN(f) {
			return nil, issue(422, "UNSAFE_NUMBER")
		}
		if f == 0 {
			mantissa := strings.Split(strings.ToLower(string(x)), "e")[0]
			if strings.ContainsAny(mantissa, "123456789") {
				return nil, issue(422, "UNSAFE_NUMBER")
			}
			return json.Number("0"), nil
		}
		// ParseFloat is only a range gate. Integral decimal/exponent forms are
		// checked as rationals before any lossy numeric interpretation.
		r, ok := new(big.Rat).SetString(string(x))
		if !ok || r.IsInt() && new(big.Int).Abs(r.Num()).Cmp(big.NewInt(9007199254740991)) > 0 {
			return nil, issue(422, "UNSAFE_NUMBER")
		}
	case string:
		if strings.ContainsRune(x, 0) {
			return nil, issue(400, "MALFORMED_REQUEST")
		}
		if len(x) > StringBytes {
			return nil, issue(422, "TOO_COMPLEX")
		}
	}
	return t, nil
}

func bounded(v any, depth int) error {
	switch x := v.(type) {
	case map[string]any:
		if depth > Depth {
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
			if e := bounded(c, n); e != nil {
				return e
			}
		}
	case []any:
		if depth > Depth || len(x) > ArrayItems {
			return issue(422, "TOO_COMPLEX")
		}
		for _, c := range x {
			n := depth
			switch c.(type) {
			case map[string]any, []any:
				n++
			}
			if e := bounded(c, n); e != nil {
				return e
			}
		}
	}
	return nil
}

// encoding/json repairs lone surrogates. Reject them to retain exact keys and
// strings. No NFC/NFD normalization or case folding occurs.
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
