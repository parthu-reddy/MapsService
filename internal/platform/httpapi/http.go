// Package httpapi owns transport primitives, never domain storage or grants.
package httpapi

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"math"
	"mime"
	"net/http"
)

type requestIDKey struct{}
type APIError struct {
	Code      string `json:"code"`
	Message   string `json:"message"`
	RequestID string `json:"request_id"`
}
type ErrorEnvelope struct {
	Error APIError `json:"error"`
}

func JSON(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}
func Fail(w http.ResponseWriter, r *http.Request, status int, code, message string) {
	id, _ := r.Context().Value(requestIDKey{}).(string)
	recordFailure(r, code)
	JSON(w, status, ErrorEnvelope{APIError{code, message, id}})
}
func Method(w http.ResponseWriter, r *http.Request, allowed string) bool {
	if r.Method != allowed {
		w.Header().Set("Allow", allowed)
		Fail(w, r, 405, "METHOD_NOT_ALLOWED", "This method is not supported.")
		return false
	}
	return true
}

func NotFound(w http.ResponseWriter, r *http.Request) {
	Fail(w, r, 404, "NOT_FOUND", "This endpoint does not exist.")
}
func RejectQuery(w http.ResponseWriter, r *http.Request, allowed ...string) bool {
	q, err := ParseQuery(r)
	if err != nil {
		Fail(w, r, 400, "MALFORMED_REQUEST", "The query string is invalid.")
		return true
	}
	for key, values := range q {
		ok := false
		for _, name := range allowed {
			if key == name {
				ok = true
			}
		}
		if !ok || len(values) != 1 {
			Fail(w, r, 400, "MALFORMED_REQUEST", "Unknown or repeated query parameter.")
			return true
		}
	}
	return false
}

// ObjectBytes is the request-body limit of DecodeObject. Edge admission uses
// the same constant so a declared oversize body is refused before identity.
const ObjectBytes = 4096

// DecodeObject rejects duplicate keys, unknown fields, trailing data and large input.
func DecodeObject(w http.ResponseWriter, r *http.Request, target any) bool {
	return DecodeObjectLimit(w, r, target, ObjectBytes)
}

// DecodeObjectLimit shares the strict object grammar with explicitly bounded
// larger envelopes. Embedded record strings keep their owning numeric parser.
func DecodeObjectLimit(w http.ResponseWriter, r *http.Request, target any, limit int64) bool {
	if !BoundBody(w, r, limit, limit) {
		return false
	}
	media, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
	if err != nil || media != "application/json" {
		Fail(w, r, 415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json.")
		return false
	}
	data, err := io.ReadAll(io.LimitReader(r.Body, limit+1))
	if err != nil {
		Fail(w, r, 400, "MALFORMED_REQUEST", "The request body could not be read.")
		return false
	}
	if int64(len(data)) > limit {
		Fail(w, r, 413, "PAYLOAD_TOO_LARGE", "The request body exceeds its byte limit.")
		return false
	}
	if !json.Valid(data) {
		Fail(w, r, 400, "MALFORMED_REQUEST", "Provide valid JSON.")
		return false
	}
	if err = uniqueObject(data); err != nil {
		if errors.Is(err, errUnsafeNumber) {
			Fail(w, r, 422, "UNSAFE_NUMBER", "A JSON number cannot be represented safely.")
			return false
		}
		Fail(w, r, 400, "MALFORMED_REQUEST", "Provide one JSON object with unique keys.")
		return false
	}
	dec := json.NewDecoder(bytes.NewReader(data))
	dec.DisallowUnknownFields()
	if err = dec.Decode(target); err != nil {
		Fail(w, r, 400, "MALFORMED_REQUEST", "The JSON fields or values are invalid.")
		return false
	}
	return true
}

var errUnsafeNumber = errors.New("unsafe number")

func uniqueObject(data []byte) error {
	d := json.NewDecoder(bytes.NewReader(data))
	d.UseNumber()
	t, err := d.Token()
	if err != nil || t != json.Delim('{') {
		return errors.New("object required")
	}
	if err = uniqueMembers(d, 0, '}'); err != nil {
		return err
	}
	if _, err = d.Token(); err != io.EOF {
		return errors.New("trailing JSON")
	}
	return nil
}
func uniqueMembers(d *json.Decoder, depth int, closing rune) error {
	if depth > 8 {
		return errors.New("JSON depth exceeded")
	}
	seen := map[string]bool{}
	for d.More() {
		if closing == '}' {
			t, e := d.Token()
			if e != nil {
				return e
			}
			key, ok := t.(string)
			if !ok || seen[key] {
				return errors.New("duplicate key")
			}
			seen[key] = true
		}
		t, e := d.Token()
		if e != nil {
			return e
		}
		if n, ok := t.(json.Number); ok {
			f, e := n.Float64()
			if e != nil || math.IsInf(f, 0) || math.IsNaN(f) {
				return errUnsafeNumber
			}
		}
		if delim, ok := t.(json.Delim); ok {
			close := rune(']')
			if delim == '{' {
				close = '}'
			} else if delim != '[' {
				return errors.New("unexpected delimiter")
			}
			if e = uniqueMembers(d, depth+1, close); e != nil {
				return e
			}
		}
	}
	t, e := d.Token()
	if e != nil || t != json.Delim(closing) {
		return errors.New("unclosed JSON")
	}
	return nil
}
