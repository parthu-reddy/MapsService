package identity

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// A photo is drawn anew and stored before the door answers, which may take 15 seconds. Everything else keeps its three.
func TestAFileGetsTheTimeThatTheDoorTakes(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	left := func(wrap func(http.Handler) http.Handler, body bool) (after time.Duration) {
		h := wrap(a.Guard(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
			_, _ = io.ReadAll(r.Body)
			until, _ := r.Context().Deadline()
			after = time.Until(until)
			if a.Account(r) == "" {
				t.Error("nobody to count the file with")
			}
		})))
		r := peerRequest(f, a, "POST", "/api/v1/chat/sessions/x/files", cookie)
		r.Header.Set("Origin", a.config.PublicOrigin)
		r.Header.Set("X-CSRF-Token", state.CSRF)
		if body {
			r.Body, r.ContentLength = io.NopCloser(strings.NewReader("photo")), -1
		}
		h.ServeHTTP(httptest.NewRecorder(), r)
		return after
	}
	plain := func(h http.Handler) http.Handler { return h }
	for _, one := range []struct {
		wrap func(http.Handler) http.Handler
		body bool
		want time.Duration
	}{{a.ForServicesFile, true, servicesFileLimit}, {a.ForServicesFile, false, servicesFileLimit}, {plain, true, javaOperationLimit}} {
		if got := left(one.wrap, one.body); got > one.want || got < one.want-time.Second {
			t.Error("time left", got, "want", one.want)
		}
	}
	if servicesFileLimit < 16*time.Second {
		t.Error("less than the door takes")
	}
}
