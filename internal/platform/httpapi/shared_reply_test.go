package httpapi

import (
	"net/http/httptest"
	"testing"
)

func TestReplyIsNeverCachedAndAFailureHasOneName(t *testing.T) {
	w := httptest.NewRecorder()
	Reply(w, map[string]int{"a": 1})
	if h := w.Header(); w.Code != 200 || h.Get("Cache-Control") != "no-store" || h.Get("Content-Type") != "application/json" || w.Body.String() != "{\"a\":1}\n" {
		t.Fatal(w.Code, h, w.Body)
	}
	for _, c := range []struct {
		code   string
		status int
		want   string
	}{{"NO_ROUTE", 503, "NO_ROUTE"}, {"", 429, "capacity_busy"}, {"", 500, "dependency_unavailable"}, {"", 503, "dependency_unavailable"}, {"", 499, "request_rejected"}} {
		if got := StatusCause(c.code, c.status); got != c.want {
			t.Errorf("%q %d: %s", c.code, c.status, got)
		}
	}
}
