package routinggraph

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestPoolsReachTheEngineWithTheirOwnTransportAndRefuseRedirects(t *testing.T) {
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { http.Redirect(w, r, "http://127.0.0.1:1", 302) }))
	defer engine.Close()
	transport := &http.Transport{}
	client := engineClient(transport, time.Second)
	if client.Transport != transport {
		t.Fatalf("the engine client must use the pool's transport, got %T", client.Transport)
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
	if p.client.CheckRedirect == nil {
		t.Fatal("New must build its client with engineClient")
	}
	if got, err := p.client.Get(engine.URL); err != nil || got.StatusCode != 302 {
		t.Fatalf("the pool's client must return the redirect: %v", err)
	} else {
		_ = got.Body.Close()
	}
}

// What Valhalla answers when its own request timeout fires (prime_server 0.12.0 RESPONSE_504), byte for byte.
func TestAnEngineTimeoutIsReportedAsAnUnavailableEngine(t *testing.T) {
	if err := engineFailure(http.StatusGatewayTimeout, []byte("The server didn't respond in time")); err != ErrUnavailable {
		t.Fatalf("an engine timeout became %v", err)
	}
}
