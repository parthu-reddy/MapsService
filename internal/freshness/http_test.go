package freshness

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"mapsservice.local/maps/internal/jobs"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func clocks() Clocks {
	effective := time.Date(2020, 1, 2, 0, 0, 0, 0, time.UTC)
	published := effective.Add(24 * time.Hour)
	return Clocks{Source: "Owned stale upstream", SourceSHA256: strings.Repeat("a", 64), SourceEffective: &effective, SourcePublished: &published, Acquired: time.Date(2026, 10, 31, 0, 0, 0, 0, time.UTC), Activated: time.Date(2026, 10, 31, 1, 0, 0, 0, time.UTC), StaleAfterSeconds: 30 * 86400}
}
func TestSourceAgeAndDurableFailureClocks(t *testing.T) {
	success := jobs.State{SourceSHA: strings.Repeat("a", 64), Status: "succeeded", UpdatedAt: "2026-10-30T00:00:00Z"}
	failed := success
	failed.Status = "failed"
	failed.UpdatedAt = "2026-10-31T02:00:00Z"
	states := []jobs.State{success}
	s := Store{Clocks: clocks(), Jobs: func(context.Context) ([]jobs.State, error) { return states, nil }, Now: func() time.Time { return time.Date(2026, 11, 1, 0, 0, 0, 0, time.UTC) }}
	before, e := s.Read(context.Background())
	if e != nil || before.SourceAgeState != "stale" || before.LastSuccess == nil {
		t.Fatal(before, e)
	}
	states = append(states, failed)
	after, e := s.Read(context.Background())
	if e != nil || !after.LastSuccess.Equal(*before.LastSuccess) || after.LatestStatus != "failed" || after.SourceAgeState != "stale" || *after.SourceAgeSeconds != *before.SourceAgeSeconds {
		t.Fatal(after, e)
	}
	s.Clocks.Acquired = s.Now().Add(-time.Second)
	still, e := s.Read(context.Background())
	if e != nil || still.SourceAgeState != "stale" || *still.SourceAgeSeconds != *before.SourceAgeSeconds {
		t.Fatal("new acquisition hid source age", e)
	}
	s.Clocks.SourceEffective = nil
	unknown, e := s.Read(context.Background())
	if e != nil || unknown.SourceAgeState != "unknown" || unknown.SourceAgeSeconds != nil {
		t.Fatal("unknown became fresh", e)
	}
	s.Clocks.SourceEffective = clocks().SourceEffective
	s.Clocks.Source = "<script>PRIVATE-clock</script>"
	w := httptest.NewRecorder()
	s.ServeHTTP(w, httptest.NewRequest("GET", "http://localhost/freshness", nil))
	if w.Code != 200 || strings.Contains(w.Body.String(), "<script>") || !strings.Contains(w.Body.String(), "&lt;script&gt;") {
		t.Fatal("dashboard content", w.Code)
	}
	w = httptest.NewRecorder()
	s.ServeHTTP(w, httptest.NewRequest("GET", "http://localhost/api/freshness", nil))
	var body Snapshot
	if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &body) != nil || body.LatestStatus != "failed" {
		t.Fatal("capabilities", w.Code)
	}
}
func TestFreshnessFailuresAndReadOnlyTransport(t *testing.T) {
	var logs strings.Builder
	s := Store{Clocks: clocks(), Jobs: func(context.Context) ([]jobs.State, error) { return nil, errors.New("PRIVATE_SQL_AND_TOKEN") }, Logger: slog.New(slog.NewJSONHandler(&logs, nil))}
	w := httptest.NewRecorder()
	s.ServeHTTP(w, httptest.NewRequest("GET", "http://localhost/api/freshness", nil))
	if w.Code != 503 || strings.Contains(logs.String(), "PRIVATE") || !strings.Contains(logs.String(), w.Header().Get("X-Request-ID")) {
		t.Fatal("safe failure correlation")
	}
	for _, request := range []struct{ method, path string }{{"POST", "/freshness"}, {"GET", "/api/freshness?actor=admin"}} {
		w := httptest.NewRecorder()
		s.ServeHTTP(w, httptest.NewRequest(request.method, "http://localhost"+request.path, nil))
		if w.Code == 200 {
			t.Fatal("mutation/query accepted")
		}
	}
	s.Jobs = func(context.Context) ([]jobs.State, error) { return nil, nil }
	s.Logger = slog.New(slog.NewJSONHandler(io.Discard, nil))
	s.Clocks.Acquired = time.Now().Add(time.Hour)
	if _, e := s.Read(context.Background()); e == nil {
		t.Fatal("future clock")
	}
}
