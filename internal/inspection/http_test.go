package inspection

import (
	"context"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestInspectionCursorScopeAndRefusals(t *testing.T) {
	key := []byte(strings.Repeat("x", 32))
	id := "10000000-0000-4000-8000-000000000001"
	c := cursor{"areas/" + id + "/1", id, time.Now().UTC(), time.Now().Add(time.Minute)}
	token := seal(key, c)
	for _, bad := range []string{token + "x", seal(key, cursor{c.Target, c.After, c.At, time.Now().Add(-time.Second)}), "arbitrary"} {
		if _, e := open(key, bad, c.Target); e == nil {
			t.Fatal("bad cursor")
		}
	}
	if _, e := open(key, token, "routes/other"); e == nil {
		t.Fatal("retargeted cursor")
	}
	for _, target := range []string{"saved-routes/" + id + "/1", "saved-route-roads/" + id + "/1", "road-sections/" + id + "/1", "road-sections/" + id + "/2"} {
		own := seal(key, cursor{target, id, c.At, c.Expires})
		for _, other := range []string{"saved-routes/" + id + "/1", "saved-route-roads/" + id + "/1", "road-sections/" + id + "/1", "road-sections/" + id + "/2"} {
			if target == other {
				continue
			}
			if _, err := open(key, own, other); err == nil {
				t.Fatal("inspection target/revision cursor crossover")
			}
		}
	}
	calls := 0
	h, e := Handler(key, func(*http.Request) access.Identity { return nil }, map[string]Reader{"areas": func(_ context.Context, _ access.Identity, p []string, at time.Time, after string) (metadata.Enrichment, error) {
		calls++
		v := metadata.NewEnrichment(at)
		if after == "" {
			v.Truncated = true
			v.NextAfter = id
		}
		return v, nil
	}})
	if e != nil {
		t.Fatal(e)
	}
	for _, tc := range []struct {
		method, path string
		want         int
	}{{"GET", "areas/" + id + "/1", 200}, {"GET", "areas/" + id + "/1?cursor=" + token, 200}, {"GET", "areas/other/1?cursor=" + token, 400}, {"GET", "areas/id/1?actor=publisher", 400}, {"POST", "areas/id/1", 405}, {"GET", "routes/id", 404}, {"GET", "areas/id/1?cursor=a&cursor=b", 400}} {
		r := httptest.NewRequest(tc.method, "/api/v1/inspection/"+tc.path, nil)
		r.Header.Set("X-User-Role", "publisher")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != tc.want || w.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatal(tc, w.Code, w.Body.String())
		}
	}
	if calls != 2 {
		t.Fatal("invalid request reached provider", calls)
	}
}

func TestInspectionAlwaysUsesCurrentReaderDecision(t *testing.T) {
	const id = "10000000-0000-4000-8000-000000000001"
	calls := 0
	h, err := Handler([]byte(strings.Repeat("w", 32)), func(*http.Request) access.Identity { return nil }, map[string]Reader{
		"areas": func(_ context.Context, _ access.Identity, parts []string, at time.Time, _ string) (metadata.Enrichment, error) {
			calls++
			if len(parts) != 2 || parts[0] != id || parts[1] != "1" {
				t.Fatal("inspection target changed")
			}
			if calls > 1 {
				return metadata.Enrichment{}, access.ErrNotFound
			}
			v := metadata.NewEnrichment(at)
			if !v.Append(metadata.Projection{ID: id, Revision: 1, DocumentJSON: `{"publication":"withdrawing-canary"}`, Matches: []metadata.Match{}}) {
				t.Fatal("fixture projection exceeds the enrichment contract")
			}
			return v, nil
		},
	})
	if err != nil {
		t.Fatal(err)
	}
	path := "/api/v1/inspection/areas/" + id + "/1"
	for i := 0; i < 3; i++ {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if i == 0 {
			if w.Code != http.StatusOK || !strings.Contains(w.Body.String(), "withdrawing-canary") {
				t.Fatalf("initial publication was not projected: %d %s", w.Code, w.Body.String())
			}
			continue
		}
		if w.Code != http.StatusNotFound || w.Body.String() != "{\"code\":\"NOT_FOUND\"}\n" || strings.Contains(w.Body.String(), "withdrawing-canary") {
			t.Fatalf("read %d revived withdrawn publication: %d %s", i+1, w.Code, w.Body.String())
		}
		if w.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatal("withdrawn response became publicly cacheable")
		}
	}
	if calls != 3 {
		t.Fatalf("reader calls=%d, want one current decision per request", calls)
	}
}
