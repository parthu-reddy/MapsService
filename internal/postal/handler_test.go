package postal

import (
	"encoding/json"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
)

func TestPublicInputAndUnavailableStates(t *testing.T) {
	cases := []struct {
		url, method string
		status      int
		code        string
	}{
		{"/api/v1/countries/IN/postal-codes/012345", "GET", 503, "DATA_RELEASE_UNAVAILABLE"},
		{"/api/v1/countries/IN/postal-codes/12345", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/countries/IN/postal-codes/１２３４５６", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/countries/IN/postal-codes/12345a/geometry", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/countries/US/postal-codes/123456", "GET", 404, "UNSUPPORTED_COUNTRY"},
		{"/api/v1/countries/IN/postal-codes/123456?release_id=a&release_id=b", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/countries/IN/postal-codes/123456?%zz=1", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/countries/IN/postal-codes/123456?include_geometry=true", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/countries/IN/postal-codes/123456", "POST", 405, "METHOD_NOT_ALLOWED"},
		{"/api/v1/countries/IN/postal-codes/at-point?lon=1&lat=2", "GET", 503, "DATA_RELEASE_UNAVAILABLE"},
		{"/api/v1/postal-codes/at-point?lon=1&lat=2", "GET", 503, "DATA_RELEASE_UNAVAILABLE"},
		{"/api/v1/postal-codes/at-point?lon=NaN&lat=2", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/postal-codes/at-point?lon=180.01&lat=2", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/postal-codes/at-point?lon=1&lat=90.01", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/postal-codes/at-point?lon=1&lon=2&lat=2", "GET", 400, "MALFORMED_REQUEST"},
		{"/api/v1/postal-codes/at-point?lon=1", "GET", 400, "MALFORMED_REQUEST"},
	}
	h := Handler(nil)
	for _, c := range cases {
		t.Run(c.url, func(t *testing.T) {
			w := httptest.NewRecorder()
			h.ServeHTTP(w, httptest.NewRequest(c.method, c.url, nil))
			var v struct {
				Error struct {
					Code string `json:"code"`
				} `json:"error"`
			}
			_ = json.Unmarshal(w.Body.Bytes(), &v)
			if w.Code != c.status || v.Error.Code != c.code {
				t.Fatalf("%d %s", w.Code, w.Body.String())
			}
		})
	}
}
func TestResponseBudgetIsAtomic(t *testing.T) {
	for _, n := range []int{OutputLimit - 3, OutputLimit - 2, OutputLimit - 1} {
		w := httptest.NewRecorder()
		respond(w, httptest.NewRequest("GET", "/", nil), strings.Repeat("x", n), nil, false)
		want := 200
		if n+2 > OutputLimit {
			want = 422
		}
		if w.Code != want {
			t.Fatalf("encoded bytes=%d status=%d", n+2, w.Code)
		}
		if want == 422 && !strings.Contains(w.Body.String(), "TOO_COMPLEX") {
			t.Fatal("missing typed remedy")
		}
	}
}
func TestConfiguredGuards(t *testing.T) {
	t.Setenv("MAPS_POSTAL_DSN_FILE", "")
	t.Setenv("MAPS_POSTAL_RELEASE_ID", "")
	s, cleanup, e := Configured()
	cleanup()
	if s != nil || e != nil {
		t.Fatal("absent config")
	}
	t.Setenv("MAPS_POSTAL_RELEASE_ID", "123")
	if _, _, e = Configured(); e == nil {
		t.Fatal("partial configuration accepted")
	}
}

func TestPrivateTLSConfiguration(t *testing.T) {
	file := t.TempDir() + "/reader"
	t.Setenv("MAPS_POSTAL_DSN_FILE", file)
	t.Setenv("MAPS_POSTAL_RELEASE_ID", "00000000-0000-4000-8000-000000000701")
	for _, mode := range []string{"disable", "require", "prefer"} {
		if e := os.WriteFile(file, []byte("postgres://reader@localhost/maps?sslmode="+mode), 0600); e != nil {
			t.Fatal(e)
		}
		if _, _, e := Configured(); e == nil {
			t.Fatal("unverified TLS accepted " + mode)
		}
	}
	if e := os.WriteFile(file, []byte("postgres://reader@localhost/maps?sslmode=verify-full"), 0600); e != nil {
		t.Fatal(e)
	}
	s, cleanup, e := Configured()
	if e != nil || s == nil {
		t.Fatal("verified lazy pool rejected")
	}
	cleanup()
	if e = os.Chmod(file, 0644); e != nil {
		t.Fatal(e)
	}
	if _, _, e = Configured(); e == nil {
		t.Fatal("public DSN file accepted")
	}
	link := file + "-link"
	if e = os.Symlink(file, link); e != nil {
		t.Fatal(e)
	}
	t.Setenv("MAPS_POSTAL_DSN_FILE", link)
	if _, _, e = Configured(); e == nil {
		t.Fatal("symlink DSN file accepted")
	}
}
