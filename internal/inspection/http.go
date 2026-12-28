// Package inspection provides an unmounted transport for bounded post-calculation
// metadata. Providers resolve IDs against accepted server-side context; browser
// edge walks, authority fields and routing options are never accepted here.
package inspection

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"net/url"
	"strings"
	"time"
)

type Reader func(context.Context, access.Identity, []string, time.Time, string) (metadata.Enrichment, error)
type cursor struct {
	Target  string    `json:"target"`
	After   string    `json:"after"`
	At      time.Time `json:"at"`
	Expires time.Time `json:"expires"`
}

func seal(key []byte, c cursor) string {
	b, _ := json.Marshal(c)
	h := hmac.New(sha256.New, key)
	h.Write(b)
	return base64.RawURLEncoding.EncodeToString(b) + "." + base64.RawURLEncoding.EncodeToString(h.Sum(nil))
}
func open(key []byte, s, target string) (cursor, error) {
	var c cursor
	parts := strings.Split(s, ".")
	if len(parts) != 2 || len(s) > 1024 {
		return c, metadata.ErrEnrichment
	}
	b, e := base64.RawURLEncoding.DecodeString(parts[0])
	if e != nil {
		return c, metadata.ErrEnrichment
	}
	sig, e := base64.RawURLEncoding.DecodeString(parts[1])
	h := hmac.New(sha256.New, key)
	h.Write(b)
	if e != nil || !hmac.Equal(sig, h.Sum(nil)) || json.Unmarshal(b, &c) != nil || c.Target != target || !metadata.ValidAfter(c.After) || c.After == "" || c.At.IsZero() || !time.Now().Before(c.Expires) {
		return cursor{}, metadata.ErrEnrichment
	}
	return c, nil
}
func Handler(key []byte, resolve func(*http.Request) access.Identity, readers map[string]Reader) (http.Handler, error) {
	if len(key) < 32 || resolve == nil {
		return nil, metadata.ErrEnrichment
	}
	key = append([]byte{}, key...)
	copyReaders := map[string]Reader{}
	for k, v := range readers {
		copyReaders[k] = v
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer r.Body.Close()
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		started := time.Now()
		fail := func(status int, code string) {
			w.WriteHeader(status)
			_ = json.NewEncoder(w).Encode(map[string]string{"code": code})
		}
		unavailable := func(cause error) {
			httpapi.ServerFault(r.Context(), httpapi.InspectionRequest, started, 503, cause)
			fail(503, "METADATA_UNAVAILABLE")
		}
		if r.Method != "GET" {
			fail(405, "METHOD_NOT_ALLOWED")
			return
		}
		if len(r.URL.RequestURI()) > 2048 || r.ContentLength > 0 || r.Header.Get("Content-Encoding") != "" {
			fail(400, "MALFORMED_REQUEST")
			return
		}
		if !strings.HasPrefix(r.URL.Path, "/api/v1/inspection/") {
			fail(404, "NOT_FOUND")
			return
		}
		target := strings.TrimPrefix(r.URL.Path, "/api/v1/inspection/")
		parts := strings.Split(target, "/")
		if len(parts) < 2 || len(parts) > 3 || strings.ContainsAny(target, "%\\") || strings.Contains(target, "..") {
			fail(400, "MALFORMED_REQUEST")
			return
		}
		reader := copyReaders[parts[0]]
		if reader == nil {
			fail(404, "NOT_FOUND")
			return
		}
		q, e := url.ParseQuery(r.URL.RawQuery)
		if e != nil || len(q) > 1 || len(q["cursor"]) > 1 || len(q) == 1 && q.Get("cursor") == "" {
			fail(400, "MALFORMED_REQUEST")
			return
		}
		c := cursor{Target: target, At: time.Now().UTC(), Expires: time.Now().UTC().Add(5 * time.Minute)}
		if q.Get("cursor") != "" {
			c, e = open(key, q.Get("cursor"), target)
			if e != nil {
				fail(400, "INVALID_CURSOR")
				return
			}
		}
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		defer cancel()
		v, e := reader(ctx, resolve(r), parts[1:], c.At, c.After)
		if e != nil {
			switch {
			case errors.Is(e, access.ErrNotFound), errors.Is(e, access.ErrDenied):
				fail(404, "NOT_FOUND")
			case errors.Is(e, access.ErrUnauthenticated):
				fail(401, "AUTHENTICATION_REQUIRED")
			case errors.Is(e, metadata.ErrEnrichment):
				fail(400, "MALFORMED_REQUEST")
			case errors.Is(e, metadata.ErrEnrichmentComplex):
				fail(422, "TOO_COMPLEX")
			default:
				unavailable(e)
			}
			return
		}
		if v.NextAfter != "" {
			if !metadata.ValidAfter(v.NextAfter) {
				unavailable(errors.New("invalid next cursor"))
				return
			}
			c.After = v.NextAfter
			v.NextAfter = seal(key, c)
		}
		body, e := json.Marshal(struct {
			Target string `json:"target"`
			metadata.Enrichment
		}{target, v})
		if e != nil || len(body) > metadata.EnrichmentBytes {
			fail(422, "TOO_COMPLEX")
			return
		}
		if ctx.Err() != nil {
			return
		}
		_, _ = w.Write(body)
	}), nil
}
