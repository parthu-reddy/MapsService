// Package canary evaluates mandatory bounded correctness probes before promotion.
// A healthy HTTP status or a latency observation never overrides a failed oracle.
package canary

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
)

type Expectation struct {
	Release       string
	CanonicalJSON []byte
}
type Decision struct {
	Eligible       bool   `json:"eligible"`
	Cause          string `json:"cause"`
	Status         int    `json:"status"`
	ResponseSHA256 string `json:"response_sha256"`
}

// ExactJSON is for immutable or explicitly normalized probe documents. The
// caller freezes its independent expected bytes before the candidate fault.
func ExactJSON(response *http.Response, expect Expectation) Decision {
	out := Decision{Cause: "probe_unavailable"}
	if response == nil {
		return out
	}
	defer response.Body.Close()
	out.Status = response.StatusCode
	raw, e := io.ReadAll(io.LimitReader(response.Body, (2<<20)+1))
	if e != nil || len(raw) > 2<<20 || !json.Valid(raw) {
		return out
	}
	sum := sha256.Sum256(raw)
	out.ResponseSHA256 = hex.EncodeToString(sum[:])
	if response.StatusCode != 200 {
		out.Cause = "http_failure"
		return out
	}
	if expect.Release == "" || response.Header.Get("X-Maps-Release") != expect.Release {
		out.Cause = "stale_release"
		return out
	}
	var got, want any
	if json.Unmarshal(raw, &got) != nil || json.Unmarshal(expect.CanonicalJSON, &want) != nil {
		return out
	}
	// A byte-for-byte canonical JSON oracle retains fields, typed values and order
	// in arrays. An inserted private field or altered path cannot be discarded.
	a, _ := json.Marshal(got)
	b, _ := json.Marshal(want)
	if !bytes.Equal(a, b) {
		out.Cause = "correctness_or_private_field_mismatch"
		return out
	}
	out.Eligible = true
	out.Cause = "none"
	return out
}
