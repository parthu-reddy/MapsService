package identity_test

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/businessplaces"
	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
)

// What the services paths let through, behind the real Java guard. There is no door here, so a request that passes every
// check ends in 503 SERVICES_UNAVAILABLE; what the door gets is tested in internal/marketplace.
const servicesPassed = http.StatusServiceUnavailable

var servicesPaths = []struct {
	pattern string
	limit   int64
	public  bool
	query   string // the names that the page sends
}{
	{"GET /api/v1/marketplace/categories", 0, true, "q lang"},
	{"POST /api/v1/marketplace/providers/search", 16384, true, ""},
	{"GET /api/v1/marketplace/providers/{id}", 0, true, ""},
	{"GET /api/v1/marketplace/providers/{id}/slots", 0, false, "offering from days"},
	{"POST /api/v1/marketplace/providers/{id}/reach", 16384, false, ""},
	{"GET /api/v1/marketplace/providers/{id}/photos", 0, false, ""},
	{"POST /api/v1/marketplace/photos/{id}/reports", 16384, false, ""},
	{"POST /api/v1/marketplace/service-wishes", 16384, false, ""},
	{"POST /api/v1/marketplace/enquiries", 16384, false, ""},
	{"GET /api/v1/marketplace/bookings", 0, false, "past page"},
	{"POST /api/v1/marketplace/bookings", 16384, false, ""},
	{"GET /api/v1/marketplace/bookings/{id}", 0, false, ""},
	{"POST /api/v1/marketplace/bookings/{id}/confirm", 16384, false, ""},
	{"POST /api/v1/marketplace/bookings/{id}/cancel", 16384, false, ""},
	{"POST /api/v1/marketplace/bookings/{id}/reschedule", 16384, false, ""},
	{"POST /api/v1/marketplace/bookings/{id}/answer-suggestion", 16384, false, ""},
	{"POST /api/v1/marketplace/bookings/{id}/problem", 16384, false, ""},
	{"POST /api/v1/marketplace/bookings/{id}/objection", 16384, false, ""},
	{"POST /api/v1/chat/sessions", 16384, false, ""},
	{"GET /api/v1/chat/inbox", 0, false, "before beforeId"},
	{"GET /api/v1/chat/sessions/{id}/history", 0, false, "after before limit"},
	{"POST /api/v1/chat/sessions/{id}/messages", 16384, false, ""},
	{"POST /api/v1/chat/sessions/{id}/read", 16384, false, ""},
	{"POST /api/v1/chat/sessions/{id}/files", 6291456, false, "clientMessageId"},
	{"GET /api/v1/chat/sessions/{id}/files/{id}", 0, false, ""},
	{"POST /api/v1/chat/sessions/{id}/block", 16384, false, ""},
	{"POST /api/v1/chat/sessions/{id}/unblock", 0, false, ""},
	{"POST /api/v1/chat/sessions/{id}/reports", 16384, false, ""},
}

func TestServicesPathsLetOnlyTheRightPersonThrough(t *testing.T) {
	fx := identity.NewEdgeFixture(t)
	h := edge.HandlerWithServices(fx.Adapter, nil, nil, http.NotFoundHandler())
	for _, one := range servicesPaths {
		t.Run(one.pattern, func(t *testing.T) {
			method, path := concrete(one.pattern)
			ask := func(cookie string, change func(*http.Request)) (*httptest.ResponseRecorder, int32) {
				r := fx.Request(method, path, cookie)
				if method == http.MethodPost {
					r.Header.Set("Origin", "https://maps.test")
					r.Header.Set("X-CSRF-Token", fx.CSRF)
				}
				if change != nil {
					change(r)
				}
				before, w := fx.AuthorityCalls(), httptest.NewRecorder()
				h.ServeHTTP(w, r)
				if w.Header().Get("Cache-Control") != "private, no-store" {
					t.Error("the answer may be kept by a cache", w.Header().Get("Cache-Control"))
				}
				return w, fx.AuthorityCalls() - before
			}
			anonymous, calls := ask("", nil)
			if want := map[bool]int{true: servicesPassed, false: http.StatusUnauthorized}[one.public]; anonymous.Code != want || calls != 0 {
				t.Error("anonymous", anonymous.Code, "want", want, "session checks", calls)
			}
			if w, calls := ask("", func(r *http.Request) { r.TLS = nil }); w.Code != http.StatusForbidden || calls != 0 {
				t.Error("somebody who is not the gateway", w.Code, calls)
			}
			for _, name := range strings.Fields(one.query) {
				if w, _ := ask(fx.Cookie, func(r *http.Request) { r.URL.RawQuery = name + "=1" }); w.Code != servicesPassed {
					t.Error("the name", name, "is refused", w.Code)
				}
			}
			if w, _ := ask(fx.Cookie, func(r *http.Request) { r.URL.RawQuery = "other=1" }); w.Code != http.StatusBadRequest {
				t.Error("a name that does not belong there", w.Code)
			}
			large := func(r *http.Request) {
				r.Body, r.ContentLength = io.NopCloser(strings.NewReader("x")), one.limit+1
			}
			if w, calls := ask(fx.Cookie, large); w.Code != http.StatusRequestEntityTooLarge || calls != 0 {
				t.Error("too large a body", w.Code, calls)
			}
			if one.public {
				return
			}
			if w, calls := ask(fx.Cookie, func(r *http.Request) { r.Header.Set("Origin", "https://attacker.test") }); w.Code != http.StatusForbidden || calls != 0 {
				t.Error("another site", w.Code, calls)
			}
			if w, calls := ask(fx.Cookie, nil); w.Code != servicesPassed || calls != 1 {
				t.Error("somebody who is signed in", w.Code, calls)
			}
			if method == http.MethodPost {
				if w, _ := ask(fx.Cookie, func(r *http.Request) { r.Header.Del("X-CSRF-Token") }); w.Code != http.StatusForbidden {
					t.Error("a command without its token", w.Code)
				}
			}
		})
	}
}

func TestOurPlacesExistOnlyWithADoor(t *testing.T) {
	fx := identity.NewEdgeFixture(t)
	ask := func(h http.Handler, method string, peer bool) int {
		r := fx.Request(method, "/api/v1/marketplace/map-places?q=ravi", "")
		if !peer {
			r.TLS = nil
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w.Code
	}
	closed := edge.HandlerWithServices(fx.Adapter, nil, nil, http.NotFoundHandler())
	open := edge.HandlerWithServices(fx.Adapter, nil, businessplaces.New(nil, nil), http.NotFoundHandler())
	for _, one := range []struct {
		h      http.Handler
		method string
		peer   bool
		want   int
	}{{closed, "GET", true, 404}, {open, "GET", true, 503}, {open, "POST", true, 404}, {open, "GET", false, 403}} {
		if got := ask(one.h, one.method, one.peer); got != one.want {
			t.Error(one.method, one.peer, got, "want", one.want)
		}
	}
}
