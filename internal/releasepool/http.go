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

// MaxPublicContract is a compiled admission boundary. The current product keeps
// contract1; a reviewed derived build can exercise additive contract2 overlap.
// Neither a request nor runtime configuration can widen this window.
const MaxPublicContract = 1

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
	l.serveContract(w, r, service, 1)
}

func (l *Lease) serveContract(w http.ResponseWriter, r *http.Request, service string, contract int) {
	started := beginTransport(w)
	ctx := transportContext(l.ctx, w)
	observation := newFlowObservation("release_response")
	defer func() { observation.finish(ctx, nil) }()
	l.operations.RLock()
	defer l.operations.RUnlock()
	observation.next(1)
	if l.closed.Load() || l.ctx.Err() != nil {
		transportFailure(w, "context", started, "context_unavailable")
		fail(w, ErrUnavailable)
		return
	}
	b, ok := l.entry.backends[service]
	if !ok {
		http.NotFound(w, r)
		return
	}
	if r.Method != "GET" && r.Method != "HEAD" && !(r.Method == "OPTIONS" && service == "tiles") && !(r.Method == "POST" && (service == "graph" || service == "search")) {
		w.WriteHeader(405)
		return
	}
	req := r.Clone(ctx)
	req.Header = r.Header.Clone()
	for k := range req.Header {
		publicTileHeader := service == "tiles" && (strings.EqualFold(k, "Accept-Encoding") || r.Method == "OPTIONS" && (strings.EqualFold(k, "Access-Control-Request-Method") || strings.EqualFold(k, "Access-Control-Request-Headers")))
		if !strings.EqualFold(k, "Accept") && !strings.EqualFold(k, "Content-Type") && !publicTileHeader {
			req.Header.Del(k)
		}
	}
	if req.Method == "HEAD" {
		req.Method = "GET"
	}
	out := &response{header: make(http.Header)}
	observation.next(2)
	b.Handler.ServeHTTP(out, req)
	observation.next(3)
	s, err := l.manager.registry.Lookup(ctx, l.entry.snapshot.SHA256)
	observation.next(4)
	if err != nil || !same(l.entry.snapshot, s) || l.ctx.Err() != nil || l.closed.Load() || out.overflow || (out.status >= 300 && out.status < 400) {
		cause := "admission_unavailable"
		if out.overflow {
			cause = "response_too_large"
		} else if l.ctx.Err() != nil || l.closed.Load() {
			cause = "context_unavailable"
		} else if out.status >= 300 && out.status < 400 {
			cause = "backend_redirect"
		}
		transportFailure(w, "projection", started, cause)
		fail(w, ErrUnavailable)
		return
	}
	if service == "tiles" && out.header.Get("Content-Encoding") != "" && out.header.Get("Content-Encoding") != "gzip" {
		transportFailure(w, "representation", started, "unsupported_encoding")
		fail(w, ErrUnavailable)
		return
	}
	hash := l.entry.snapshot.SHA256
	w.Header().Set("X-Maps-Release", hash)
	w.Header().Set("X-Maps-Contract", strconv.Itoa(contract))
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", out.header.Get("Content-Type"))
	w.Header().Set("X-Content-Type-Options", "nosniff")
	// Direct adapters deliberately withhold unverified native bytes on a late
	// readiness failure. Project their empty refusal as the public typed error,
	// so clients can distinguish outage from a successful empty answer.
	if out.status == http.StatusServiceUnavailable && out.body.Len() == 0 {
		transportFailure(w, "projection", started, "backend_unavailable")
		fail(w, ErrUnavailable)
		return
	}
	cacheKey := ""
	if service == "tiles" && strings.HasPrefix(r.URL.Path, "/public/") && strings.Contains(r.URL.Path, "/filtered/") && out.status == 200 {
		if value := out.header.Get("X-Maps-Cache-Key"); len(value) <= 180 {
			cacheKey = value
		}
	}
	if service == "tiles" {
		// Only public transport metadata is projected. Backend credentials,
		// redirects, cookies and arbitrary headers remain outside this boundary.
		if value := out.header.Get("Content-Encoding"); value != "" {
			w.Header().Set("Content-Encoding", value)
		}
		for _, value := range strings.Split(out.header.Get("Vary"), ",") {
			if strings.EqualFold(strings.TrimSpace(value), "Accept-Encoding") {
				w.Header().Set("Vary", "Accept-Encoding")
			}
		}
		if out.header.Get("Access-Control-Allow-Origin") == "*" {
			w.Header().Set("Access-Control-Allow-Origin", "*")
			exposed := "ETag, Content-Range, Accept-Ranges, Content-Encoding, X-Maps-Release, X-Maps-Contract"
			if cacheKey != "" {
				exposed += ", X-Maps-Cache-Key"
			}
			w.Header().Set("Access-Control-Expose-Headers", exposed)
			if r.Method == "OPTIONS" && out.status == 204 {
				if out.header.Get("Access-Control-Allow-Methods") == "GET, HEAD, OPTIONS" {
					w.Header().Set("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
				}
				if value := out.header.Get("Access-Control-Allow-Headers"); value == "If-None-Match" || value == "Range, If-None-Match, If-Range" {
					w.Header().Set("Access-Control-Allow-Headers", value)
				}
			}
		}
	}
	if service == "tiles" && (r.Method == "GET" || r.Method == "HEAD") && (out.status == 0 || out.status == 200) {
		identity := hash + "\n"
		if cacheKey != "" {
			identity += cacheKey + "\n"
			w.Header().Set("X-Maps-Cache-Key", hash+":"+cacheKey)
		}
		etagBytes := sha256.Sum256(append([]byte(identity), out.body.Bytes()...))
		etag := `"` + hex.EncodeToString(etagBytes[:]) + `"`
		w.Header().Set("ETag", etag)
		w.Header().Set("Cache-Control", "public, max-age=0, must-revalidate")
		if matchETag(r.Header.Get("If-None-Match"), etag) {
			w.WriteHeader(304)
			return
		}
		if out.header.Get("Accept-Ranges") == "bytes" && out.header.Get("Content-Encoding") == "" {
			// Get the complete bounded representation before applying conditions
			// or ranges, so every range shares the release/body ETag. Backend
			// validators can never be mistaken for the pool's release validator.
			w.Header().Set("Accept-Ranges", "bytes")
			if !validRange(r.Header.Values("Range"), out.body.Len()) {
				transportFailure(w, "range", started, "input_rejected")
				w.Header().Set("Content-Range", "bytes */"+strconv.Itoa(out.body.Len()))
				w.Header().Set("Cache-Control", "no-store")
				w.WriteHeader(416)
				return
			}
			ranged := r.Clone(l.ctx)
			ranged.Header = make(http.Header)
			for _, name := range []string{"Range", "If-Range"} {
				for _, value := range r.Header.Values(name) {
					ranged.Header.Add(name, value)
				}
			}
			observation.next(5)
			http.ServeContent(w, ranged, "", time.Time{}, bytes.NewReader(out.body.Bytes()))
			return
		}
	}
	status := out.status
	if status == 0 {
		status = 200
	}
	if status >= 400 {
		transportFailure(w, "backend", started, "backend_rejected")
	}
	w.Header().Set("Content-Length", strconv.Itoa(out.body.Len()))
	observation.next(5)
	w.WriteHeader(status)
	if r.Method != "HEAD" {
		_, _ = w.Write(out.body.Bytes())
	}
}

// Keep the native archive's single-range policy. Multipart, malformed,
// overflowing and unsatisfiable requests are refused without extra allocation.
func validRange(values []string, size int) bool {
	if len(values) == 0 || len(values) == 1 && values[0] == "" {
		return true
	}
	if len(values) != 1 || !strings.HasPrefix(values[0], "bytes=") {
		return false
	}
	parts := strings.Split(strings.TrimPrefix(values[0], "bytes="), "-")
	if len(parts) != 2 || parts[0] == "" && parts[1] == "" {
		return false
	}
	for _, part := range parts {
		for _, c := range part {
			if c < '0' || c > '9' {
				return false
			}
		}
	}
	if parts[0] == "" {
		n, err := strconv.ParseInt(parts[1], 10, 64)
		return err == nil && n > 0
	}
	start, err := strconv.ParseInt(parts[0], 10, 64)
	if err != nil || start >= int64(size) {
		return false
	}
	if parts[1] == "" {
		return true
	}
	end, err := strconv.ParseInt(parts[1], 10, 64)
	return err == nil && end >= start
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
		started := beginTransport(w)
		r = r.WithContext(transportContext(r.Context(), w))
		if r.URL.RawPath != "" || !strings.HasPrefix(r.URL.Path, base) {
			http.NotFound(w, r)
			return
		}
		path := strings.TrimPrefix(r.URL.Path, base)
		protocol := strings.SplitN(path, "/", 2)[0]
		contract := 0
		if !strings.HasPrefix(path, protocol+"/") {
			protocol = ""
		}
		if protocol == "v1" {
			contract = 1
		} else if protocol == "v2" && MaxPublicContract >= 2 {
			contract = 2
		}
		if path == protocol+"/context" && contract > 0 && r.Method == "GET" {
			l, err := m.Acquire(r.Context(), "")
			if err != nil {
				transportFailure(w, "admission", started, "admission_unavailable")
				fail(w, err)
				return
			}
			defer l.Close()
			// Warm proves initial readiness only. A new browser context must
			// check the exact whole set again within this chain's one deadline.
			// Keep the lease counted until every synchronous probe has returned;
			// cancellation never detaches a callback from the retirement guard.
			for _, service := range services(l.entry.backends) {
				if err := l.entry.backends[service].Probe(l.ctx); err != nil || l.ctx.Err() != nil {
					cause := "backend_unavailable"
					if l.ctx.Err() != nil {
						cause = "context_unavailable"
					}
					transportFailure(w, "readiness_"+service, started, cause)
					fail(w, ErrUnavailable)
					return
				}
			}
			// Native I/O may overlap a revocation, re-admission or publication.
			// Never issue the stale context or silently substitute another set.
			check, err := m.registry.Lookup(l.ctx, l.entry.snapshot.SHA256)
			if err != nil || !same(l.entry.snapshot, check) || l.ctx.Err() != nil {
				cause := "admission_unavailable"
				if l.ctx.Err() != nil {
					cause = "context_unavailable"
				}
				transportFailure(w, "readiness_admission", started, cause)
				fail(w, ErrUnavailable)
				return
			}
			active, err := m.registry.Current(l.ctx)
			if err != nil || !valid(active) || active.SHA256 != l.entry.snapshot.SHA256 || l.ctx.Err() != nil {
				cause := "publication_changed"
				if err != nil {
					cause = "publication_unavailable"
				}
				if l.ctx.Err() != nil {
					cause = "context_unavailable"
				}
				transportFailure(w, "readiness_publication", started, cause)
				fail(w, ErrUnavailable)
				return
			}
			h := l.entry.snapshot.SHA256
			urls := map[string]string{}
			sourceTimes := map[string]string{}
			for service, backend := range l.entry.backends {
				urls[service] = base + protocol + "/sets/" + h + "/" + service + "/"
				if (service == "tiles" || service == "search") && backend.SourceTime != "" {
					sourceTimes[service] = backend.SourceTime
				}
			}
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "application/json")
			// Stepped, and rounded down, so an unchanged release keeps an unchanged startup document and its ETag.
			expires := m.clock().Add(m.window).UTC().Truncate(m.window / 24)
			body := map[string]any{"contract": contract, "release": h, "expires_at_utc": expires.Format(time.RFC3339Nano), "services": urls, "synthetic": l.entry.snapshot.Synthetic}
			if len(sourceTimes) != 0 {
				body["source_times"] = sourceTimes
			}
			_ = json.NewEncoder(w).Encode(body)
			return
		}
		if contract == 0 {
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(426)
			_ = json.NewEncoder(w).Encode(map[string]string{"code": "CLIENT_UPGRADE_REQUIRED"})
			return
		}
		parts := strings.SplitN(path, "/", 5)
		if len(parts) != 5 || parts[0] != protocol || parts[1] != "sets" || len(parts[2]) != 64 || len(parts[4]) > 2048 || strings.Contains(parts[4], "..") || strings.Contains(parts[4], "//") {
			http.NotFound(w, r)
			return
		}
		if kinds(parts[3]) == nil {
			http.NotFound(w, r)
			return
		}
		l, err := m.Acquire(r.Context(), parts[2])
		if err != nil {
			transportFailure(w, "admission", started, "admission_unavailable")
			fail(w, err)
			return
		}
		defer l.Close()
		req := r.Clone(r.Context())
		u := *r.URL
		u.Path = "/" + parts[4]
		u.RawPath = ""
		req.URL = &u
		l.serveContract(w, req, parts[3], contract)
	}), nil
}
