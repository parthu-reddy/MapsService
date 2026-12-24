package routinggraph

import (
	"context"
	"net"
	"net/http"
	"net/http/httptrace"
	"sync/atomic"
	"time"
)

// EngineConnectionRequests is how many requests one connection to the engine carries before it is replaced. Valhalla
// 3.9.3 (prime_server 0.12.0) keeps the id of every request a connection carried until that connection closes, then
// makes every worker process all of them: after the eight-hour soak that stalled the engine for 10 s and took it to its
// memory limit (execution/maps-priority/p14-t007-oracle/VALHALLA-MEMORY.md). Remove this with the first engine release
// that has prime_server 0.14.1 (valhalla/valhalla#6616).
const EngineConnectionRequests = 1000

// engineClient is the client every pool uses to reach its engine: the pool's own transport with its connections
// recycled, and a redirect returned, never followed. The engine runs as one replica (tests/deploy/test_national_services.py
// derives the count from CountryEngineSlots and the engine's worker threads), so one keep-alive connection per slot is
// all it needs.
func engineClient(transport *http.Transport, timeout time.Duration) *http.Client {
	dial := transport.DialContext
	if dial == nil {
		dial = (&net.Dialer{}).DialContext
	}
	transport.DialContext = func(ctx context.Context, network, address string) (net.Conn, error) {
		conn, err := dial(ctx, network, address)
		if err != nil {
			return nil, err
		}
		return &engineConn{Conn: conn}, nil
	}
	return &http.Client{Transport: recyclingTransport{transport}, Timeout: timeout, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
}

// engineConn is one connection to the engine and the number of requests it was chosen for.
type engineConn struct {
	net.Conn
	requests atomic.Int64
}

// recyclingTransport asks the engine to close a connection with the last request it may carry. The engine answers that
// request in full first (HTTP/1.1 "Connection: close"), so nothing in flight is lost. Each connection counts its own
// requests: a shared count could keep choosing the same one of two alternating connections.
type recyclingTransport struct{ base *http.Transport }

func (t recyclingTransport) RoundTrip(r *http.Request) (*http.Response, error) {
	var request *http.Request
	// GotConn runs inside this call, after the connection is chosen and before the request is written.
	request = r.Clone(httptrace.WithClientTrace(r.Context(), &httptrace.ClientTrace{GotConn: func(got httptrace.GotConnInfo) {
		if conn, ok := got.Conn.(*engineConn); ok && conn.requests.Add(1) >= EngineConnectionRequests {
			request.Header.Set("Connection", "close")
		}
	}}))
	return t.base.RoundTrip(request)
}

func (t recyclingTransport) CloseIdleConnections() { t.base.CloseIdleConnections() }
