package identity

import (
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
)

const goodPass = "aGVhZA.Ym9keQ.c2ln"

// passFixture records whether a pass was asked for.
func passFixture(t *testing.T) (*javaFixture, *JavaAdapter, string, RelayState, *[]any) {
	t.Helper()
	f, a, _, cookie, state := adapterFixture(t)
	asked := &[]any{}
	base := f.handle
	f.handle = func(w http.ResponseWriter, r *http.Request, request map[string]any) bool {
		if strings.HasSuffix(r.URL.Path, "/validate") {
			*asked = append(*asked, request["pass_for"])
		}
		return base != nil && base(w, r, request)
	}
	return f, a, cookie, state, asked
}

func TestOnlyServicesRequestsAskForAPass(t *testing.T) {
	f, a, cookie, _, asked := passFixture(t)
	var pass string
	var err error
	handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { pass, err = a.ServicesPass(r) }))
	a.ForServices(handler).ServeHTTP(httptest.NewRecorder(), peerRequest(f, a, "GET", "/api/v1/chat/inbox", cookie))
	if err != nil || pass != goodPass || len(*asked) != 1 || (*asked)[0] != "services" {
		t.Fatal("a services request did not get its pass with one session check", err, len(*asked))
	}
	handler.ServeHTTP(httptest.NewRecorder(), peerRequest(f, a, "GET", "/api/v1/places", cookie))
	if !errors.Is(err, access.ErrUnavailable) || pass != "" || len(*asked) != 2 || (*asked)[1] != nil {
		t.Fatal("another request asked for a pass or got one", err, *asked)
	}
}

func TestASurpriseAboutThePassSpoilsTheAnswer(t *testing.T) {
	soon := func(d time.Duration) string { return time.Now().UTC().Add(d).Format(time.RFC3339Nano) }
	for name, tc := range map[string]struct {
		asked bool
		pass  any
		until any
		ok    bool
	}{
		"good":            {true, goodPass, soon(time.Minute), true},
		"not asked":       {false, goodPass, soon(time.Minute), false},
		"only an end":     {false, nil, soon(time.Minute), false},
		"none, not asked": {false, nil, nil, true},
		"missing":         {true, nil, nil, false},
		"no end":          {true, goodPass, nil, false},
		"not a pass":      {true, "two.parts", soon(time.Minute), false},
		"line break":      {true, goodPass + "\r\nX-User-Id: 1", soon(time.Minute), false},
		"too long":        {true, strings.Repeat("a", 4096) + ".b.c", soon(time.Minute), false},
		"over":            {true, goodPass, soon(-time.Second), false},
		"too long lived":  {true, goodPass, soon(2 * time.Minute), false},
		"end not a time":  {true, goodPass, "soon", false},
	} {
		t.Run(name, func(t *testing.T) {
			f, a, _, cookie, _ := adapterFixture(t)
			f.mutate = func(answer map[string]any) {
				delete(answer, "services_pass")
				delete(answer, "services_pass_expires_at")
				if tc.pass != nil {
					answer["services_pass"] = tc.pass
				}
				if tc.until != nil {
					answer["services_pass_expires_at"] = tc.until
				}
			}
			h := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }))
			if tc.asked {
				h = a.ForServices(h)
			}
			w := httptest.NewRecorder()
			h.ServeHTTP(w, peerRequest(f, a, "GET", "/api/v1/chat/inbox", cookie))
			if want := map[bool]int{true: 204, false: 503}[tc.ok]; w.Code != want {
				t.Fatal("answer", w.Code, "want", want)
			}
		})
	}
}

func TestASessionEndedDuringASlowUploadGivesNoPass(t *testing.T) {
	f, a, cookie, state, _ := passFixture(t)
	var err error
	h := a.ForServices(a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = io.ReadAll(r.Body)
		_, err = a.ServicesPass(r)
	})))
	send := func(during func()) {
		r := peerRequest(f, a, "POST", "/api/v1/chat/sessions", cookie)
		r.Header.Set("Origin", a.config.PublicOrigin)
		r.Header.Set("X-CSRF-Token", state.CSRF)
		done := false
		r.Body, r.ContentLength = &stepBody{chunks: []string{"{}"}, during: func() {
			if !done {
				done = true
				time.Sleep(1100 * time.Millisecond)
				during()
			}
		}}, -1
		h.ServeHTTP(httptest.NewRecorder(), r)
	}
	if send(func() {}); err != nil {
		t.Fatal("a slow upload lost its pass", err)
	}
	send(func() {
		f.handle = func(w http.ResponseWriter, r *http.Request, _ map[string]any) bool {
			w.WriteHeader(401)
			_, _ = w.Write([]byte(`{"version":1,"active":false,"code":"INACTIVE"}`))
			return true
		}
	})
	if !errors.Is(err, access.ErrUnauthenticated) {
		t.Fatal("a session that ended during the upload still gave a pass", err)
	}
}

func TestAPassThatIsNearlyOverIsNotSent(t *testing.T) {
	for left, want := range map[time.Duration]error{4 * time.Second: access.ErrUnavailable, 10 * time.Second: nil} {
		f, a, cookie, _, _ := passFixture(t)
		f.mutate = func(answer map[string]any) {
			answer["services_pass_expires_at"] = time.Now().UTC().Add(left).Format(time.RFC3339Nano)
		}
		err := errors.New("not called")
		h := a.ForServices(a.Guard(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) { _, err = a.ServicesPass(r) })))
		if h.ServeHTTP(httptest.NewRecorder(), peerRequest(f, a, "GET", "/api/v1/chat/inbox", cookie)); !errors.Is(err, want) {
			t.Error(left, "left gave", err)
		}
	}
}

func TestThePassIsNeverPrinted(t *testing.T) {
	text := goodPass
	p := Principal{subject: "s", pass: servicesPass{text: &text}}
	for _, form := range []string{"%v", "%+v", "%#v"} {
		if strings.Contains(fmt.Sprintf(form, p), goodPass) || strings.Contains(fmt.Sprintf(form, p.pass), goodPass) {
			t.Fatal("a printed principal shows the pass", form)
		}
	}
}
