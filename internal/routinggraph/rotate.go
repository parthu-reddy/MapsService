package routinggraph

import (
	"net/http"
	"sync"
	"time"
)

// ConnectionMaxAge is how long one connection to the engine serves requests before the next request closes it and the
// one after dials again. The engine is reached by service name, and each dial resolves it: with a second replica the
// new connection can land on it. A pool holds one keep-alive connection under constant load, so without a maximum age
// it never dials again and an added replica serves nothing until the first one dies (P14-T020, 19 Dec 2026).
const ConnectionMaxAge = 30 * time.Second

// rotating closes its connection once per max age by marking one request Connection: close.
type rotating struct {
	base   *http.Transport
	maxAge time.Duration
	clock  func() time.Time
	mu     sync.Mutex
	since  time.Time
}

// engineClient is the client every pool uses to reach its engine: no redirects, and a connection that rotates.
func engineClient(transport *http.Transport, timeout time.Duration) *http.Client {
	return &http.Client{Transport: rotate(transport), Timeout: timeout, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
}

func rotate(base *http.Transport) *rotating {
	return &rotating{base: base, maxAge: ConnectionMaxAge, clock: time.Now}
}

func (r *rotating) RoundTrip(req *http.Request) (*http.Response, error) {
	r.mu.Lock()
	now := r.clock()
	closing := !r.since.IsZero() && now.Sub(r.since) >= r.maxAge
	if r.since.IsZero() || closing {
		r.since = now
	}
	r.mu.Unlock()
	if closing {
		req = req.Clone(req.Context())
		req.Close = true
	}
	return r.base.RoundTrip(req)
}

func (r *rotating) CloseIdleConnections() { r.base.CloseIdleConnections() }
