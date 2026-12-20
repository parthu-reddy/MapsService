package routinggraph

import (
	"context"
	"io"
	"net"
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
	base     *http.Transport
	maxAge   time.Duration
	clock    func() time.Time
	replicas func(context.Context, string) []string
	mu       sync.Mutex
	since    time.Time
}

// engineClient is the client every pool uses to reach its engine: no redirects, and a connection that rotates.
func engineClient(transport *http.Transport, timeout time.Duration) *http.Client {
	return &http.Client{Transport: rotate(transport), Timeout: timeout, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
}

func rotate(base *http.Transport) *rotating {
	return &rotating{base: base, maxAge: ConnectionMaxAge, clock: time.Now, replicas: resolveReplicas}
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
	response, err := r.base.RoundTrip(req)
	if !unavailable(response, err) || req.Context().Err() != nil || req.GetBody == nil && req.Body != nil {
		return response, err
	}
	return r.elsewhere(req, response, err)
}

// unavailable reports an answer another replica may improve on. A replica being removed keeps accepting and answers
// 503 until it is killed, and one already gone drops or refuses the connection (scale_down_check, 20 December 2026).
func unavailable(response *http.Response, err error) bool {
	return err != nil || response.StatusCode == http.StatusServiceUnavailable
}

// resolveReplicas is every address behind the engine's name, each with its port.
func resolveReplicas(ctx context.Context, hostport string) []string {
	host, port, err := net.SplitHostPort(hostport)
	if err != nil {
		return nil
	}
	addresses, err := net.DefaultResolver.LookupHost(ctx, host)
	if err != nil {
		return nil
	}
	for i, address := range addresses {
		addresses[i] = net.JoinHostPort(address, port)
	}
	return addresses
}

// elsewhere repeats a request, each on its own connection, at the engine's addresses until one answers. Engine
// requests only compute, so repeating one changes nothing. With a single address the first answer stands.
func (r *rotating) elsewhere(req *http.Request, response *http.Response, err error) (*http.Response, error) {
	addresses := r.replicas(req.Context(), req.URL.Host)
	if len(addresses) < 2 {
		return response, err
	}
	for _, address := range addresses {
		again := req.Clone(req.Context())
		if req.GetBody != nil {
			body, bodyErr := req.GetBody()
			if bodyErr != nil {
				break
			}
			again.Body = body
		}
		if again.Host == "" {
			again.Host = req.URL.Host
		}
		again.URL.Host, again.Close = address, true
		next, nextErr := r.base.RoundTrip(again)
		if unavailable(next, nextErr) {
			if nextErr == nil {
				_ = next.Body.Close()
			}
			continue
		}
		if err == nil {
			_, _ = io.Copy(io.Discard, io.LimitReader(response.Body, 1<<16))
			_ = response.Body.Close()
			// The pooled connection leads to the replica that refused: the next request dials again.
			r.base.CloseIdleConnections()
		}
		return next, nil
	}
	return response, err
}

func (r *rotating) CloseIdleConnections() { r.base.CloseIdleConnections() }
