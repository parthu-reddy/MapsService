package httpapi

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net/http"
)

// RoadObjectBytes is the request-body limit of DecodeRoadObject.
const RoadObjectBytes = 65536

// DecodeRoadObject bounds explicit selections independently of trace/route bodies.
func DecodeRoadObject(w http.ResponseWriter, r *http.Request, target any) bool {
	if !BoundBody(w, r, RoadObjectBytes, RoadObjectBytes) {
		return false
	}
	media, _, e := mime.ParseMediaType(r.Header.Get("Content-Type"))
	if e != nil || media != "application/json" {
		Fail(w, r, 415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json.")
		return false
	}
	raw, e := io.ReadAll(io.LimitReader(r.Body, RoadObjectBytes+1))
	if e != nil {
		Fail(w, r, 400, "MALFORMED_REQUEST", "The request body could not be read.")
		return false
	}
	if len(raw) > RoadObjectBytes {
		Fail(w, r, 413, "PAYLOAD_TOO_LARGE", "The road selection body exceeds 65536 bytes.")
		return false
	}
	if e = uniqueObject(raw); e != nil {
		code, status := "MALFORMED_REQUEST", 400
		if errors.Is(e, errUnsafeNumber) {
			code, status = "UNSAFE_NUMBER", 422
		}
		Fail(w, r, status, code, "Provide one bounded JSON object with unique, finite fields.")
		return false
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(target) != nil {
		Fail(w, r, 400, "MALFORMED_REQUEST", "The JSON fields or values are invalid.")
		return false
	}
	return true
}
