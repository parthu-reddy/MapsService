package postal

import (
	"bytes"
	"context"
	"crypto/tls"
	"encoding/json"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"golang.org/x/sync/singleflight"
)

type memoryCache struct{ body []byte }

func (c *memoryCache) Get(context.Context, string) ([]byte, error) { return c.body, nil }
func (c *memoryCache) Set(_ context.Context, _ string, b []byte, _ time.Duration) error {
	c.body = bytes.Clone(b)
	return nil
}
func TestCursorAndCacheIntegrity(t *testing.T) {
	store := &Store{key: bytes.Repeat([]byte{1}, 32)}
	c := pageCursor{Context: strings.Repeat("a", 64), After: "012345", Expires: time.Now().Add(time.Minute).Unix()}
	raw := store.encodeCursor(c)
	var actual pageCursor
	if store.decodeCursor(raw, &actual) != nil || actual != c {
		t.Fatal("cursor roundtrip")
	}
	for _, bad := range []string{raw + "a", "", strings.Repeat("a", 1025), strings.Replace(raw, ".", "..", 1), store.encodeCursor(pageCursor{c.Context, c.After, time.Now().Add(-time.Second).Unix()})} {
		if store.decodeCursor(bad, &actual) == nil {
			t.Fatal("invalid cursor accepted")
		}
	}
	cache := &memoryCache{}
	s, _ := store.WithCache(cache, bytes.Repeat([]byte{1}, 32))
	s.cacheResult(context.Background(), "key", []byte(`{"state":"COMPLETE_EMPTY"}`))
	if !bytes.Equal(s.cached(context.Background(), "key"), []byte(`{"state":"COMPLETE_EMPTY"}`)) {
		t.Fatal("cached body")
	}
	if s.cached(context.Background(), "other") != nil {
		t.Fatal("cross-key cache accepted")
	}
	cache.body = []byte(`{"state":"COMPLETE_EMPTY"}`)
	if s.cached(context.Background(), "key") != nil {
		t.Fatal("unsigned cache accepted")
	}
	expired, _ := json.Marshal(cachedPage{"key", time.Now().Add(-time.Second).Unix(), json.RawMessage(`{}`)})
	cache.body = []byte(s.seal(expired))
	if s.cached(context.Background(), "key") != nil {
		t.Fatal("expired cache accepted")
	}
	if _, e := s.WithCache(cache, []byte("short")); e == nil {
		t.Fatal("weak key accepted")
	}
}
func TestNeighborQueryContract(t *testing.T) {
	for _, q := range []string{"include_geometry=true", "include_geometry=1&format=geojson", "format=geojson", "include_corners=yes", "limit=0", "limit=129", "limit=01", "cursor=", "limit=1&limit=2"} {
		w := httptest.NewRecorder()
		Handler(nil).ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/countries/IN/postal-codes/123456/neighbors?"+q, nil))
		if w.Code != 400 {
			t.Fatalf("%s => %d", q, w.Code)
		}
	}
	for _, cfg := range []*tls.Config{nil, {ServerName: "cache", InsecureSkipVerify: true}, {}} {
		if _, e := NewRedisCache("cache:6379", "", "password", cfg, false); e == nil {
			t.Fatal("unverified cache accepted")
		}
	}
	if _, e := NewRedisCache("cache:6379", "", "password", &tls.Config{ServerName: "cache"}, false); e != nil {
		t.Fatal(e)
	}
}

func TestSingleflightStampedeCoalescing(t *testing.T) {
	s := &Store{release: "00000000-0000-4000-8000-000000000701", sf: &singleflight.Group{}}
	for _, sfKey := range []string{"neighbor:123456", "lookup:123456", "geometry:123456", "atpoint:77.62:12.97"} {
		var executions atomic.Int32
		gate := make(chan struct{})
		const callers = 50
		var wg sync.WaitGroup
		results := make([]any, callers)
		errs := make([]error, callers)

		for i := 0; i < callers; i++ {
			wg.Add(1)
			go func(idx int) {
				defer wg.Done()
				results[idx], errs[idx] = s.coalesce(context.Background(), sfKey, func(context.Context) (any, error) {
					executions.Add(1)
					<-gate
					return "coalesced_" + sfKey, nil
				})
			}(i)
		}

		time.Sleep(20 * time.Millisecond)
		close(gate)
		wg.Wait()

		if executions.Load() != 1 {
			t.Fatalf("key %s: expected exactly 1 backend execution across %d callers, got %d", sfKey, callers, executions.Load())
		}
		for i := 0; i < callers; i++ {
			if errs[i] != nil || results[i] != "coalesced_"+sfKey {
				t.Fatalf("key %s caller %d failed: val=%v err=%v", sfKey, i, results[i], errs[i])
			}
		}
	}
}
