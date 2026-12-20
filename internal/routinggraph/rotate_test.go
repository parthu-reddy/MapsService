package routinggraph

import (
	"context"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"
	"time"
)

func TestEngineConnectionIsReplacedAfterItsMaximumAge(t *testing.T) {
	var dials atomic.Int32
	server := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { _, _ = w.Write([]byte("{}")) }))
	server.Config.ConnState = func(_ net.Conn, state http.ConnState) {
		if state == http.StateNew {
			dials.Add(1)
		}
	}
	server.Start()
	defer server.Close()
	now := time.Unix(1_000_000, 0)
	transport := rotate(http.DefaultTransport.(*http.Transport).Clone())
	transport.clock = func() time.Time { return now }
	client := &http.Client{Transport: transport}
	get := func() {
		response, err := client.Get(server.URL)
		if err != nil {
			t.Fatal(err)
		}
		_, _ = io.Copy(io.Discard, response.Body)
		_ = response.Body.Close()
	}
	for range 5 {
		get()
		now = now.Add(ConnectionMaxAge / 10)
	}
	if got := dials.Load(); got != 1 {
		t.Fatalf("within the maximum age every request must reuse one connection, got %d dials", got)
	}
	now = now.Add(ConnectionMaxAge)
	get() // this request carries Connection: close
	get() // so this one dials again
	get()
	if got := dials.Load(); got != 2 {
		t.Fatalf("after the maximum age exactly one new connection must open, got %d dials", got)
	}
	now = now.Add(ConnectionMaxAge)
	get()
	get()
	if got := dials.Load(); got != 3 {
		t.Fatalf("the age restarts with each connection, got %d dials", got)
	}
}

func TestPoolsReachTheEngineThroughTheRotatingTransportAndRefuseRedirects(t *testing.T) {
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { http.Redirect(w, r, "http://127.0.0.1:1", 302) }))
	defer engine.Close()
	client := engineClient(&http.Transport{}, time.Second)
	if _, ok := client.Transport.(*rotating); !ok {
		t.Fatalf("the engine client must use the rotating transport, got %T", client.Transport)
	}
	response, err := client.Get(engine.URL)
	if err != nil || response.StatusCode != 302 {
		t.Fatalf("a redirect must be returned, not followed: %v", err)
	}
	_ = response.Body.Close()
	b := structural(t)
	if _, err := Seal(context.Background(), b); err != nil {
		t.Fatal(err)
	}
	p, err := New(context.Background(), b, engine.URL)
	if err != nil {
		t.Fatal(err)
	}
	defer p.Close()
	transport, ok := p.client.Transport.(*rotating)
	if !ok {
		t.Fatalf("New must build its client with engineClient, got %T", p.client.Transport)
	}
	if found := transport.replicas(context.Background(), "localhost:8002"); len(found) == 0 {
		t.Fatal("the pool must find the engine's replicas by name")
	}
}
