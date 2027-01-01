package identity_test

import (
	"bytes"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"mapsservice.local/maps/internal/identity"
)

// slowly sends its bytes in about half a second.
type slowly struct{ left *bytes.Reader }

func (s slowly) Read(p []byte) (int, error) {
	time.Sleep(30 * time.Millisecond)
	return s.left.Read(p[:min(len(p), 64<<10)])
}

// The edge's own server stops writing after 4 seconds, and the edge of any other request 5 seconds after its body. A photo whose door takes longer still gets its answer.
func TestAFileOutlastsTheTimesOfTheServer(t *testing.T) {
	t.Parallel()
	fx := identity.NewEdgeFixture(t)
	h := fx.Adapter.ForServicesFile(fx.Adapter.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		body, err := io.ReadAll(r.Body)
		if err != nil || len(body) != 1<<20 {
			t.Error("the file did not arrive", len(body), err)
		}
		time.Sleep(5500 * time.Millisecond)
		_, _ = io.WriteString(w, "stored")
	})))
	sample := fx.Request("POST", "/x", fx.Cookie)
	server := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		r.TLS = sample.TLS
		h.ServeHTTP(w, r)
	}))
	server.Config.ReadHeaderTimeout, server.Config.ReadTimeout, server.Config.WriteTimeout = 2*time.Second, 3*time.Second, 4*time.Second
	server.Start()
	defer server.Close()
	r, _ := http.NewRequest("POST", server.URL+"/api/v1/chat/sessions/x/files", slowly{bytes.NewReader(make([]byte, 1<<20))})
	r.Header = sample.Header.Clone()
	r.Header.Set("Origin", "https://maps.test")
	r.Header.Set("X-CSRF-Token", fx.CSRF)
	response, err := http.DefaultClient.Do(r)
	if err != nil {
		t.Fatal(err)
	}
	defer response.Body.Close()
	if said, _ := io.ReadAll(response.Body); response.StatusCode != 200 || string(said) != "stored" {
		t.Fatal(response.StatusCode, string(said))
	}
}
