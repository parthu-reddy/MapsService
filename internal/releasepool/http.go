package releasepool

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/http"
	"strconv"
	"strings"
	"time"
)

const MaxResponseBytes = 2 << 20

type response struct {
	header   http.Header
	body     bytes.Buffer
	status   int
	overflow bool
}

func (r *response) Header() http.Header { return r.header }
func (r *response) WriteHeader(code int) {
	if r.status == 0 && code >= 200 {
		r.status = code
	}
}
func (r *response) Write(p []byte) (int, error) {
	if r.status == 0 {
		r.status = 200
	}
	if r.body.Len()+len(p) > MaxResponseBytes {
		r.overflow = true
		return 0, ErrUnavailable
	}
	return r.body.Write(p)
}

// Serve dispatches a public operation on this lease's exact backend. Buffering
// bounds memory and permits a final live admission check before any bytes escape.
// It deliberately does not support streams, redirects or private resources.
func (l *Lease) Serve(w http.ResponseWriter, r *http.Request, service string) {
	l.operations.RLock()
	defer l.operations.RUnlock()
	if l.closed.Load() || l.ctx.Err() != nil {
		fail(w, ErrUnavailable)
		return
	}
	b, ok := l.entry.backends[service]
	if !ok {
		http.NotFound(w, r)
		return
	}
	if r.Method != "GET" && r.Method != "HEAD" && !(r.Method == "POST" && (service == "graph" || service == "search")) {
		w.WriteHeader(405)
		return
	}
	req := r.Clone(l.ctx)
	req.Header = r.Header.Clone()
	for k := range req.Header {
		if !strings.EqualFold(k, "Accept") && !strings.EqualFold(k, "Content-Type") {
			req.Header.Del(k)
		}
	}
	if req.Method == "HEAD" {
		req.Method = "GET"
	}
	out := &response{header: make(http.Header)}
	b.Handler.ServeHTTP(out, req)
	s, err := l.manager.registry.Lookup(l.ctx, l.entry.snapshot.SHA256)
	if err != nil || !same(l.entry.snapshot, s) || l.ctx.Err() != nil || l.closed.Load() || out.overflow || (out.status >= 300 && out.status < 400) {
		fail(w, ErrUnavailable)
		return
	}
	hash := l.entry.snapshot.SHA256
	w.Header().Set("X-Maps-Release", hash)
	w.Header().Set("X-Maps-Contract", "1")
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", out.header.Get("Content-Type"))
	w.Header().Set("X-Content-Type-Options", "nosniff")
	if service == "tiles" && r.Method != "POST" && (out.status == 0 || out.status == 200) {
		etagBytes := sha256.Sum256(append([]byte(hash+"\n"), out.body.Bytes()...))
		etag := `"` + hex.EncodeToString(etagBytes[:]) + `"`
		w.Header().Set("ETag", etag)
		w.Header().Set("Cache-Control", "public, max-age=0, must-revalidate")
		if matchETag(r.Header.Get("If-None-Match"), etag) {
			w.WriteHeader(304)
			return
		}
	}
	status := out.status
	if status == 0 {
		status = 200
	}
	w.Header().Set("Content-Length", strconv.Itoa(out.body.Len()))
	w.WriteHeader(status)
	if r.Method != "HEAD" {
		_, _ = w.Write(out.body.Bytes())
	}
}

func matchETag(raw, etag string) bool {
	for _, v := range strings.Split(raw, ",") {
		v = strings.TrimSpace(v)
		if v == "*" || strings.TrimPrefix(v, "W/") == etag {
			return true
		}
	}
	return false
}

func fail(w http.ResponseWriter, err error) {
	status := 503
	code := "RELEASE_UNAVAILABLE"
	if errors.Is(err, ErrReload) {
		status = 409
		code = "RELEASE_RELOAD_REQUIRED"
	}
	if errors.Is(err, ErrBusy) {
		status = 429
		code = "RELEASE_BUSY"
	}
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(map[string]string{"code": code, "remedy": "Reload the map to select a current compatible release."})
}

// Handler is intentionally unmounted by default services. Base must be a trusted
// absolute path, supplied by the host (including any reverse-proxy subpath).
func (m *Manager) Handler(base string) (http.Handler, error) {
	if !strings.HasPrefix(base, "/") || !strings.HasSuffix(base, "/") || strings.ContainsAny(base, ".%?#\\") || strings.Contains(base, "//") {
		return nil, ErrContext
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.RawPath != "" || !strings.HasPrefix(r.URL.Path, base) {
			http.NotFound(w, r)
			return
		}
		path := strings.TrimPrefix(r.URL.Path, base)
		if path == "v1/context" && r.Method == "GET" {
			l, err := m.Acquire(r.Context(), "")
			if err != nil {
				fail(w, err)
				return
			}
			defer l.Close()
			h := l.entry.snapshot.SHA256
			urls := map[string]string{}
			for service := range serviceKinds {
				urls[service] = base + "v1/sets/" + h + "/" + service + "/"
			}
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]any{"contract": 1, "release": h, "expires_at_utc": m.clock().Add(m.window).UTC().Format(time.RFC3339Nano), "services": urls, "synthetic": l.entry.snapshot.Synthetic})
			return
		}
		if !strings.HasPrefix(path, "v1/") {
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(426)
			_ = json.NewEncoder(w).Encode(map[string]string{"code": "CLIENT_UPGRADE_REQUIRED"})
			return
		}
		parts := strings.SplitN(path, "/", 5)
		if len(parts) != 5 || parts[0] != "v1" || parts[1] != "sets" || len(parts[2]) != 64 || len(parts[4]) > 2048 || strings.Contains(parts[4], "..") || strings.Contains(parts[4], "//") {
			http.NotFound(w, r)
			return
		}
		if _, ok := serviceKinds[parts[3]]; !ok {
			http.NotFound(w, r)
			return
		}
		l, err := m.Acquire(r.Context(), parts[2])
		if err != nil {
			fail(w, err)
			return
		}
		defer l.Close()
		req := r.Clone(r.Context())
		u := *r.URL
		u.Path = "/" + parts[4]
		u.RawPath = ""
		req.URL = &u
		l.Serve(w, req, parts[3])
	}), nil
}
