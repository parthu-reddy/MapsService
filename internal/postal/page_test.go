package postal

import (
	"bytes"
	"context"
	"crypto/tls"
	"encoding/json"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"testing/synctest"
	"time"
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
	s := &Store{release: "00000000-0000-4000-8000-000000000701"}
	const boundary = 77.62
	if s.pointFlightKey(boundary-0.0000001, 12.975) == s.pointFlightKey(boundary+0.0000001, 12.975) {
		t.Fatal("points on opposite sides of a shared postal boundary joined one flight")
	}
	if s.pointFlightKey(boundary, 12.975-0.0000001) == s.pointFlightKey(boundary, 12.975+0.0000001) {
		t.Fatal("different latitudes joined one flight")
	}

	options := PageOptions{Limit: 1}
	cursor := pageCursor{Context: strings.Repeat("a", 64), After: "123456"}
	wrongContext := pageCursor{Context: strings.Repeat("b", 64), After: cursor.After}
	if s.neighborFlightKey("234567", options, cursor) == s.neighborFlightKey("234567", options, wrongContext) {
		t.Fatal("a cursor from a different release context joined a valid page flight")
	}

	synctest.Test(t, func(t *testing.T) {
		ctx, cancel := context.WithCancel(t.Context())
		defer cancel()
		key := s.pointFlightKey(boundary, 12.975)
		release := make(chan struct{})
		first := make(chan error, 1)
		executions := 0
		work := func(ctx context.Context) (any, error) {
			executions++
			select {
			case <-ctx.Done():
				return nil, ctx.Err()
			case <-release:
				return "shared", nil
			}
		}
		go func() {
			_, err := s.coalesce(ctx, key, work)
			first <- err
		}()
		synctest.Wait()

		const callers = 50
		var waiters sync.WaitGroup
		for range callers {
			waiters.Go(func() {
				value, err := s.coalesce(t.Context(), key, work)
				if err != nil || value != "shared" {
					t.Errorf("shared lookup got %v, %v", value, err)
				}
			})
		}
		synctest.Wait()
		cancel()
		if err := <-first; err == nil {
			t.Error("canceled caller remained subscribed")
		}
		close(release)
		waiters.Wait()
		if executions != 1 {
			t.Errorf("executed %d identical queries, want 1", executions)
		}
		_, err := s.coalesce(ctx, key, func(context.Context) (any, error) {
			t.Error("an already canceled caller started backend work")
			return nil, nil
		})
		if err == nil {
			t.Error("an already canceled caller got a successful result")
		}
	})
}
