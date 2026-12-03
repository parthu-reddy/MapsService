package httpapi

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"io"
	"net"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"sync"
	"time"
)

// Controls are single-process admission budgets, shared across connections and
// routes. RemoteAddr is the network authority; forwarded/browser identifiers
// never select a bucket. A proxy therefore shares its network budget. Multi-
// replica quotas require an owning deployment integration, not this local map.
type ControlPolicy struct {
	Origin                              string
	ReadOrigins                         []string
	WireBytes, ExpandedBytes            int64
	Network, Identity, Actor, Expensive int
	Window                              time.Duration
	MaxBuckets                          int
}

func DefaultControlPolicy(origin string) ControlPolicy {
	return ControlPolicy{Origin: origin, WireBytes: 4096, ExpandedBytes: 4096, Network: 600, Identity: 60, Actor: 240, Expensive: 60, Window: time.Minute, MaxBuckets: 4096}
}

type bucket struct {
	start time.Time
	used  int
}
type Controls struct {
	policy  ControlPolicy
	mu      sync.Mutex
	buckets map[string]bucket
	key     [32]byte
}

func NewControls(p ControlPolicy) *Controls {
	if p.WireBytes < 0 || p.WireBytes > 10000000 || p.ExpandedBytes < 0 || p.ExpandedBytes > 10000000 || p.Network < 1 || p.Identity < 1 || p.Actor < 1 || p.Expensive < 1 || p.Window <= 0 || p.MaxBuckets < 1 {
		panic("invalid request control policy")
	}
	for _, origin := range append([]string{p.Origin}, p.ReadOrigins...) {
		if origin == "" {
			continue
		}
		u, e := url.Parse(origin)
		if e != nil || u.Scheme != "https" || u.Host == "" || u.User != nil || u.Path != "" || u.RawQuery != "" || u.Fragment != "" {
			panic("invalid control origin")
		}
	}
	c := &Controls{policy: p, buckets: map[string]bucket{}}
	if _, e := rand.Read(c.key[:]); e != nil {
		panic("entropy unavailable")
	}
	return c
}
func (c *Controls) allow(key string, limit int) (bool, int) {
	mac := hmac.New(sha256.New, c.key[:])
	_, _ = mac.Write([]byte(key))
	key = hex.EncodeToString(mac.Sum(nil))
	now := time.Now()
	c.mu.Lock()
	defer c.mu.Unlock()
	b, ok := c.buckets[key]
	if !ok || !now.Before(b.start.Add(c.policy.Window)) {
		for k, v := range c.buckets {
			if !now.Before(v.start.Add(c.policy.Window)) {
				delete(c.buckets, k)
			}
		}
		if len(c.buckets) >= c.policy.MaxBuckets {
			return false, int(c.policy.Window.Seconds()) + 1
		}
		b = bucket{start: now}
	}
	retry := int(time.Until(b.start.Add(c.policy.Window)).Seconds()) + 1
	if b.used >= limit {
		return false, retry
	}
	b.used++
	c.buckets[key] = b
	return true, 0
}
func quota(w http.ResponseWriter, r *http.Request, c *Controls, key string, limit int) bool {
	ok, retry := c.allow(key, limit)
	if !ok {
		w.Header().Set("Retry-After", strconv.Itoa(retry))
		Fail(w, r, 429, "RATE_LIMITED", "The request budget is exhausted.")
	}
	return ok
}

// AdmitActor is called only with server-verified issuer+subject. IP admission
// precedes identity lookup; actor admission precedes domain/SQL/engine work.
func (c *Controls) AdmitActor(w http.ResponseWriter, r *http.Request, issuer, subject string) bool {
	if subject == "" {
		return true
	}
	key := issuer + "\x00" + subject
	if !quota(w, r, c, "actor:"+key, c.policy.Actor) {
		return false
	}
	if (r.Method != "GET" && r.Method != "HEAD") || strings.Contains(r.URL.Path, "export") || strings.Contains(r.URL.Path, "search") || strings.Contains(r.URL.Path, "history") {
		return quota(w, r, c, "expensive:"+key, c.policy.Expensive)
	}
	return true
}

// AdmitNetwork also protects public scaffold API routes before domain dispatch.
// Health/metrics stay independent; configured auth adds its exact origin policy.
func (c *Controls) AdmitNetwork(w http.ResponseWriter, r *http.Request) bool {
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		host = "unknown"
	}
	if !quota(w, r, c, "network:"+host, c.policy.Network) {
		return false
	}
	return !strings.HasPrefix(r.URL.Path, "/api/v1/auth/") || r.URL.Path == "/api/v1/auth/session" || quota(w, r, c, "identity:"+host, c.policy.Identity)
}

type controlledKey struct{}

// Wrap runs before identity resolution, decompression, JSON and worker work.
// Nested wrapping preserves the outer policy and avoids double consumption.
func (c *Controls) Wrap(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Context().Value(controlledKey{}) != nil {
			next.ServeHTTP(w, r)
			return
		}
		w.Header().Add("Vary", "Origin")
		origin := r.Header.Get("Origin")
		allowed := origin == "" || origin == c.policy.Origin && origin != ""
		for _, v := range c.policy.ReadOrigins {
			if v != "" && origin == v {
				allowed = true
			}
		}
		if !allowed || origin != "" && origin != c.policy.Origin && r.Method != "GET" && r.Method != "HEAD" && r.Method != "OPTIONS" {
			Fail(w, r, 403, "DENIED", "The request origin is unavailable.")
			return
		}
		if origin != "" {
			w.Header().Set("Access-Control-Allow-Origin", origin)
			w.Header().Set("Access-Control-Allow-Credentials", "true")
		}
		if !c.AdmitNetwork(w, r) {
			return
		}
		if r.Method == "OPTIONS" {
			method := r.Header.Get("Access-Control-Request-Method")
			if method != "GET" && method != "HEAD" && !(origin == c.policy.Origin && (method == "POST" || method == "PATCH" || method == "DELETE")) {
				Fail(w, r, 403, "DENIED", "The preflight is unavailable.")
				return
			}
			for _, h := range strings.Split(r.Header.Get("Access-Control-Request-Headers"), ",") {
				switch strings.ToLower(strings.TrimSpace(h)) {
				case "", "content-type", "x-csrf-token", "idempotency-key":
				default:
					Fail(w, r, 403, "DENIED", "The preflight headers are unavailable.")
					return
				}
			}
			w.Header().Add("Vary", "Access-Control-Request-Method")
			w.Header().Add("Vary", "Access-Control-Request-Headers")
			w.Header().Set("Access-Control-Allow-Methods", method)
			w.Header().Set("Access-Control-Allow-Headers", "Content-Type, X-CSRF-Token, Idempotency-Key")
			w.WriteHeader(204)
			return
		}
		if !BoundBody(w, r, c.policy.WireBytes, c.policy.ExpandedBytes) {
			return
		}
		r = r.WithContext(context.WithValue(r.Context(), controlledKey{}, c))
		next.ServeHTTP(w, r)
	})
}

// BoundBody bounds both representations at limit+1, validates the complete
// gzip stream (including CRC/trailer), and never parses/truncates domain JSON.
func BoundBody(w http.ResponseWriter, r *http.Request, wireLimit, expandedLimit int64) bool {
	fail := func(status int, code string) bool {
		Fail(w, r, status, code, "The request body is unavailable.")
		return false
	}
	if r.ContentLength > wireLimit {
		return fail(413, "PAYLOAD_TOO_LARGE")
	}
	if r.Body == nil {
		r.Body = http.NoBody
		return true
	}
	raw, err := io.ReadAll(io.LimitReader(r.Body, wireLimit+1))
	_ = r.Body.Close()
	if int64(len(raw)) > wireLimit {
		return fail(413, "PAYLOAD_TOO_LARGE")
	}
	if err != nil {
		return fail(400, "MALFORMED_REQUEST")
	}
	switch r.Header.Get("Content-Encoding") {
	case "", "identity":
	case "gzip":
		gz, e := gzip.NewReader(bytes.NewReader(raw))
		if e != nil {
			return fail(400, "MALFORMED_REQUEST")
		}
		raw, e = io.ReadAll(io.LimitReader(gz, expandedLimit+1))
		_ = gz.Close()
		if int64(len(raw)) > expandedLimit {
			return fail(413, "PAYLOAD_TOO_LARGE")
		}
		if e != nil {
			return fail(400, "MALFORMED_REQUEST")
		}
	default:
		return fail(415, "UNSUPPORTED_MEDIA_TYPE")
	}
	if int64(len(raw)) > expandedLimit {
		return fail(413, "PAYLOAD_TOO_LARGE")
	}
	r.Body = io.NopCloser(bytes.NewReader(raw))
	r.ContentLength = int64(len(raw))
	r.Header.Del("Content-Encoding")
	return true
}

// ContentCodingSupported reports whether the declared request content coding is
// one Maps decodes: none, "identity" or "gzip". Handlers check it from headers
// alone, before a body byte is read.
func ContentCodingSupported(r *http.Request) bool {
	switch r.Header.Get("Content-Encoding") {
	case "", "identity", "gzip":
		return len(r.Header.Values("Content-Encoding")) <= 1
	}
	return false
}

// ReadBounded reads a request body for a handler that classifies read failures
// itself. The wire bytes and, for gzip, the decompressed bytes are each limited
// to limit; either overflow is an *http.MaxBytesError, so callers map one error
// to 413 whatever the coding. The complete gzip stream (CRC and trailer) is
// verified. Nothing is truncated: a body over the limit is never returned.
func ReadBounded(w http.ResponseWriter, r *http.Request, limit int64) ([]byte, error) {
	raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, limit))
	if err != nil {
		return nil, err
	}
	if r.Header.Get("Content-Encoding") != "gzip" {
		return raw, nil
	}
	gz, err := gzip.NewReader(bytes.NewReader(raw))
	if err != nil {
		return nil, err
	}
	defer gz.Close()
	expanded, err := io.ReadAll(io.LimitReader(gz, limit+1))
	if err != nil {
		return nil, err
	}
	if int64(len(expanded)) > limit {
		return nil, &http.MaxBytesError{Limit: limit}
	}
	return expanded, nil
}

// EmptyBodyBytes is the declared-length limit of routes that require EmptyBody.
const EmptyBodyBytes = 0

// EmptyBody accepts a known empty request or a streaming request that reaches
// EOF before sending a byte. Limit the read to one byte before any mutation.
func EmptyBody(r *http.Request) bool {
	if r.ContentLength == 0 {
		return true
	}
	if r.ContentLength > 0 || r.Body == nil {
		return false
	}
	body, err := io.ReadAll(io.LimitReader(r.Body, 1))
	return err == nil && len(body) == 0
}
