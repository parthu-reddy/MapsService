package areapublication

import (
	"mapsservice.local/maps/internal/access"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

type guardIdentity struct{}

func (guardIdentity) Authority() (string, string, bool, time.Time) {
	return "fixture", "publisher", true, time.Now().Add(time.Hour)
}
func TestPublicationTransportRejectsUntrustedMalformedCommandsBeforeStorage(t *testing.T) {
	const id = "12345678-1234-4123-8123-123456789abc"
	h := Handler(Service{}, func(*http.Request) access.Identity { return guardIdentity{} })
	for _, c := range []struct {
		method, path, body, tag, media string
		want                           int
	}{
		{"POST", "/api/v1/areas/" + id + "/publish", "{}", "", "application/json", 428},
		{"POST", "/api/v1/areas/" + id + "/publish", "{}", "*", "application/json", 400},
		{"POST", "/api/v1/areas/" + id + "/publish", "null", `"area:` + id + `:1"`, "application/json", 400},
		{"POST", "/api/v1/areas/" + id + "/publish", `{"visibility":"public"}`, `"area:` + id + `:1"`, "application/json", 400},
		{"POST", "/api/v1/areas/" + id + "/withdraw", strings.Repeat(" ", 257), `"area:` + id + `:1"`, "application/json", 413},
		{"POST", "/api/v1/areas/" + id + "/withdraw", "{}", `"area:` + id + `:1"`, "text/plain", 415},
		{"GET", "/api/v1/areas/" + id + "/publication?after=forged", "", "", "", 400},
		{"GET", "/api/v1/areas/" + id + "/publication?after=x&after=y", "", "", "", 400},
		{"GET", "/api/v1/areas/" + id + "/publication?owner=me", "", "", "", 400},
		{"PUT", "/api/v1/areas/" + id + "/publication", "", "", "", 405},
	} {
		r := httptest.NewRequest(c.method, c.path, strings.NewReader(c.body))
		r.Header.Set("If-Match", c.tag)
		r.Header.Set("Content-Type", c.media)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != c.want || w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("X-Content-Type-Options") != "nosniff" {
			t.Fatal(c.path, w.Code, w.Body.String())
		}
	}
	unauth := Handler(Service{}, nil)
	r := httptest.NewRequest("POST", "/api/v1/areas/"+id+"/publish", strings.NewReader("{}"))
	r.Header.Set("X-User-Role", "publisher")
	r.Header.Set("Authorization", "forged")
	w := httptest.NewRecorder()
	unauth.ServeHTTP(w, r)
	if w.Code != 401 {
		t.Fatal("caller headers created identity", w.Code)
	}
}
