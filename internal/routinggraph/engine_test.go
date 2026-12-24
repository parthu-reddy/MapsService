package routinggraph

import (
	"bytes"
	"context"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestPoolsReachTheEngineWithTheirOwnTransportAndRefuseRedirects(t *testing.T) {
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { http.Redirect(w, r, "http://127.0.0.1:1", 302) }))
	defer engine.Close()
	transport := &http.Transport{}
	client := engineClient(transport, time.Second)
	if recycling, ok := client.Transport.(recyclingTransport); !ok || recycling.base != transport {
		t.Fatalf("the engine client must recycle the pool's own transport, got %T", client.Transport)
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

// countingEngine answers with the request's own body and records how many requests each connection carried.
func countingEngine(t *testing.T, delay time.Duration) (engine *httptest.Server, carried func() []int64) {
	t.Helper()
	type key struct{}
	var mu sync.Mutex
	var counts []*atomic.Int64
	engine = httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		r.Context().Value(key{}).(*atomic.Int64).Add(1)
		raw, _ := io.ReadAll(r.Body)
		time.Sleep(delay)
		_, _ = w.Write(raw)
	}))
	engine.Config.ConnContext = func(ctx context.Context, _ net.Conn) context.Context {
		count := new(atomic.Int64)
		mu.Lock()
		counts = append(counts, count)
		mu.Unlock()
		return context.WithValue(ctx, key{}, count)
	}
	engine.Start()
	t.Cleanup(engine.Close)
	return engine, func() (out []int64) {
		mu.Lock()
		defer mu.Unlock()
		for _, count := range counts {
			out = append(out, count.Load())
		}
		return out
	}
}

func poolTransport(slots int) *http.Transport {
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.Proxy, transport.MaxConnsPerHost, transport.MaxIdleConnsPerHost = nil, slots, slots
	return transport
}

// Valhalla 3.9.3 keeps a record of every request a connection carried until that connection closes, so no connection
// may carry more than the limit; and it is reused up to exactly that limit.
func TestAnEngineConnectionIsReusedUpToItsRequestLimitAndNoFurther(t *testing.T) {
	engine, carried := countingEngine(t, 0)
	client := engineClient(poolTransport(1), 5*time.Second)
	for range 2*EngineConnectionRequests + 1 {
		response, err := client.Post(engine.URL, "text/plain", strings.NewReader("x"))
		if err != nil {
			t.Fatal(err)
		}
		_, _ = io.Copy(io.Discard, response.Body)
		_ = response.Body.Close()
	}
	got := carried()
	if len(got) != 3 || got[0] != EngineConnectionRequests || got[1] != EngineConnectionRequests || got[2] != 1 {
		t.Fatalf("requests per connection %v", got)
	}
}

// Two callers that strictly alternate would let a shared counter close the same connection every time.
func TestEveryEngineConnectionIsBoundedAndNoRequestIsLostUnderConcurrency(t *testing.T) {
	engine, carried := countingEngine(t, 0)
	client := engineClient(poolTransport(CountryEngineSlots), 10*time.Second)
	const callers, each = 4, 1500
	var failed atomic.Int64
	var wg sync.WaitGroup
	for caller := range callers {
		wg.Go(func() {
			// Large enough that a response is still being read when its connection is due to close.
			body := bytes.Repeat([]byte{byte('a' + caller)}, 96<<10)
			for range each {
				response, err := client.Post(engine.URL, "text/plain", bytes.NewReader(body))
				if err != nil {
					failed.Add(1)
					continue
				}
				raw, err := io.ReadAll(response.Body)
				_ = response.Body.Close()
				if err != nil || !bytes.Equal(raw, body) {
					failed.Add(1)
				}
			}
		})
	}
	wg.Wait()
	if failed.Load() != 0 {
		t.Fatalf("%d of %d requests failed or came back changed", failed.Load(), callers*each)
	}
	var total int64
	for _, count := range carried() {
		if total += count; count > EngineConnectionRequests {
			t.Fatalf("a connection carried %d requests: %v", count, carried())
		}
	}
	if total != callers*each {
		t.Fatalf("the engine saw %d requests, want %d: each exactly once", total, callers*each)
	}
}

// A caller's request, and its own Connection header, are never modified.
func TestRecyclingLeavesTheCallersRequestAlone(t *testing.T) {
	engine, _ := countingEngine(t, 0)
	client := engineClient(poolTransport(1), 5*time.Second)
	for range EngineConnectionRequests {
		req, _ := http.NewRequest("POST", engine.URL, strings.NewReader("x"))
		req.Header.Set("Content-Type", "text/plain")
		response, err := client.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		_, _ = io.Copy(io.Discard, response.Body)
		_ = response.Body.Close()
		if len(req.Header) != 1 || req.Close {
			t.Fatalf("the caller's request was changed: %v %v", req.Header, req.Close)
		}
	}
}

// Pool.Close must still reach the pool's idle connections through the recycling transport.
func TestClosingThePoolsClientClosesItsIdleEngineConnections(t *testing.T) {
	engine, carried := countingEngine(t, 0)
	client := engineClient(poolTransport(1), 5*time.Second)
	for range 2 {
		response, err := client.Post(engine.URL, "text/plain", strings.NewReader("x"))
		if err != nil {
			t.Fatal(err)
		}
		_, _ = io.Copy(io.Discard, response.Body)
		_ = response.Body.Close()
		client.CloseIdleConnections()
	}
	if got := carried(); len(got) != 2 {
		t.Fatalf("connections %v, want one per request", got)
	}
}

// What Valhalla answers when its own request timeout fires (prime_server 0.12.0 RESPONSE_504), byte for byte.
func TestAnEngineTimeoutIsReportedAsAnUnavailableEngine(t *testing.T) {
	if err := engineFailure(http.StatusGatewayTimeout, []byte("The server didn't respond in time")); err != ErrUnavailable {
		t.Fatalf("an engine timeout became %v", err)
	}
}
