package identity

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

const (
	passOfAnna  = "cGFzcy1vZi1hbm5hLWluLXRoZS1maXh0dXJlLTAwMDE"
	sessionAnna = "22222222-2222-4222-8222-222222222222"
	sessionNext = "33333333-3333-4333-8333-333333333333" // the same person after a new sign-in in the app
)

// identityFake answers as IdentityService does, for one shared session. It hands out
// credential-1, credential-2 and so on, each with its own end.
type identityFake struct {
	mu                                 sync.Mutex
	issued, renewed, logouts, validate int
	ended, failValidate, failLogout    bool
	ends                               map[string]time.Time
	asked                              map[string]any
	life                               time.Duration
	onRefresh                          func()
	session                            string
}

func signInFixture(t *testing.T) (*javaFixture, *JavaAdapter, *memoryRelays, *identityFake) {
	t.Helper()
	f, a, store, old, _ := adapterFixture(t)
	delete(store.rows, digest.Hex(old))
	fake := &identityFake{ends: map[string]time.Time{}, life: 15 * time.Minute, session: sessionAnna}
	refuse := func(w http.ResponseWriter, status int, code string) {
		w.WriteHeader(status)
		_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "active": false, "code": code})
	}
	f.handle = func(w http.ResponseWriter, r *http.Request, q map[string]any) bool {
		fake.mu.Lock()
		defer fake.mu.Unlock()
		operation := strings.TrimPrefix(r.URL.Path, "/internal/maps/v1/")
		issue := func() {
			credential := "credential-" + itoa(int64(fake.issued+fake.renewed))
			fake.ends[credential] = time.Now().UTC().Truncate(time.Second).Add(fake.life)
			_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "nonce": q["nonce"], "credential": credential})
		}
		switch operation {
		case "session":
			fake.asked = q
			if fake.ended || q["pass"] != passOfAnna {
				refuse(w, 401, "INACTIVE")
				return true
			}
			fake.issued++
			issue()
		case "refresh":
			if fake.ended {
				refuse(w, 401, "INACTIVE")
				return true
			}
			fake.renewed++
			if fake.onRefresh != nil {
				fake.mu.Unlock()
				fake.onRefresh()
				fake.mu.Lock()
			}
			issue()
		case "logout":
			fake.logouts++
			if fake.failLogout {
				refuse(w, 503, "UNAVAILABLE")
				return true
			}
			fake.ended = true
			_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "nonce": q["nonce"], "completed": true})
		case "validate":
			fake.validate++
			if fake.failValidate {
				refuse(w, 503, "UNAVAILABLE")
				return true
			}
			credential, _ := q["credential"].(string)
			end, known := fake.ends[credential]
			if fake.ended || !known {
				refuse(w, 401, "INACTIVE")
				return true
			}
			now := time.Now().UTC()
			_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "nonce": q["nonce"], "active": true, "authority": "https://identity.test", "audience": "maps-editor",
				"subject": "11111111-1111-4111-8111-111111111111", "session_id": fake.session, "issued_at": end.Add(-15 * time.Minute).Format(time.RFC3339Nano),
				"expires_at": end.Format(time.RFC3339Nano), "checked_at": now.Format(time.RFC3339Nano), "valid_until": now.Add(min(time.Second, end.Sub(now))).Format(time.RFC3339Nano),
				"authentication": map[string]any{"mfa": false, "methods": []string{"otp"}, "authenticated_at": end.Add(-24 * time.Hour).Format(time.RFC3339Nano)}})
		default:
			t.Error("unknown operation", operation)
			refuse(w, 404, "NOT_FOUND")
		}
		return true
	}
	return f, a, store, fake
}

// tab is one browser: its cookies, and what the page knows.
type tab struct {
	t       *testing.T
	f       *javaFixture
	a       *JavaAdapter
	cookies map[string]*http.Cookie
	view    SessionView
}

func newTab(t *testing.T, f *javaFixture, a *JavaAdapter) *tab {
	return &tab{t: t, f: f, a: a, cookies: map[string]*http.Cookie{}}
}

func (b *tab) send(method, operation, body, csrf string) *httptest.ResponseRecorder {
	b.t.Helper()
	r := peerRequest(b.f, b.a, method, "/api/v1/maps-session/"+operation, "")
	if body != "" {
		r.Body, r.ContentLength = io.NopCloser(strings.NewReader(body)), int64(len(body))
		r.Header.Set("Content-Type", "application/json")
	}
	for _, cookie := range b.cookies {
		r.AddCookie(cookie)
	}
	if method == "POST" {
		r.Header.Set("Origin", b.a.config.PublicOrigin)
		r.Header.Set("X-CSRF-Token", csrf)
	}
	w := httptest.NewRecorder()
	b.a.ServeHTTP(w, r)
	for _, cookie := range w.Result().Cookies() {
		if cookie.MaxAge < 0 {
			delete(b.cookies, cookie.Name)
		} else {
			b.cookies[cookie.Name] = cookie
		}
	}
	return w
}

func (b *tab) check() SessionView {
	b.t.Helper()
	w := b.send("GET", "session", "", "")
	b.view = SessionView{}
	if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &b.view) != nil {
		b.t.Fatalf("check answered %d", w.Code)
	}
	return b.view
}

func (b *tab) signIn() *httptest.ResponseRecorder {
	b.t.Helper()
	r := peerRequest(b.f, b.a, "GET", "/api/v1/maps-session/session", "") // without the cookie of a record: a visitor's values
	w := httptest.NewRecorder()
	b.a.ServeHTTP(w, r)
	var visitor SessionView
	if json.Unmarshal(w.Body.Bytes(), &visitor) != nil {
		b.t.Fatal("no values for a visitor")
	}
	for _, cookie := range w.Result().Cookies() {
		b.cookies[cookie.Name] = cookie
	}
	return b.send("POST", "login", `{"pass":"`+passOfAnna+`"}`, visitor.CSRF)
}

func (b *tab) record(store *memoryRelays) (RelayState, bool) {
	cookie := b.cookies[b.a.cookieName]
	if cookie == nil {
		return RelayState{}, false
	}
	state, ok, _ := store.Load(context.Background(), digest.Hex(cookie.Value))
	return state, ok
}

func (b *tab) must(w *httptest.ResponseRecorder, status int) {
	b.t.Helper()
	if w.Code != status {
		b.t.Fatalf("answered %d %s, want %d", w.Code, w.Body.String(), status)
	}
}

func TestMapsSignsInWithThePassOfTheApp(t *testing.T) {
	t.Run("S-028 Maps signs in with a pass, and neither pass nor credential is shown or logged", func(t *testing.T) {
		var log bytes.Buffer
		before := slog.Default()
		slog.SetDefault(slog.New(slog.NewJSONHandler(&log, nil)))
		defer slog.SetDefault(before)
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		visitor := b.check()
		value := b.cookies[a.loginCookieName]
		if visitor.Authenticated || value == nil || !value.HttpOnly || !value.Secure || value.SameSite != http.SameSiteStrictMode || value.MaxAge != 900 {
			t.Fatalf("the one-time value: %+v", value)
		}
		sum := sha256.Sum256([]byte(value.Value))
		if visitor.Challenge != base64.RawURLEncoding.EncodeToString(sum[:]) || visitor.CSRF == value.Value || visitor.CSRF == visitor.Challenge {
			t.Fatal("the page gets the SHA-256 of the one-time value, and never the value")
		}
		w := b.send("POST", "login", `{"pass":"`+passOfAnna+`"}`, visitor.CSRF)
		b.must(w, 200)
		if fake.asked["verifier"] != value.Value || fake.asked["publisher_password"] != nil || len(fake.asked) != 5 {
			t.Fatal("identity was asked something else")
		}
		session := b.cookies[a.cookieName]
		if session == nil || !session.HttpOnly || !session.Secure || session.Path != "/" || session.SameSite != http.SameSiteStrictMode || session.MaxAge < 880 || session.MaxAge > 900 {
			t.Fatalf("cookie %+v", session)
		}
		if b.cookies[a.loginCookieName] != nil {
			t.Fatal("the one-time value stayed")
		}
		if view := b.check(); !view.Authenticated || view.Challenge != "" || view.Subject == "" {
			t.Fatal("not signed in")
		}
		if state, ok := b.record(store); !ok || state.SessionID != sessionAnna {
			t.Fatal("the record does not name the app's session")
		}
		for _, secret := range []string{passOfAnna, "credential-1", value.Value, session.Value} {
			if strings.Contains(w.Body.String()+log.String(), secret) {
				t.Fatal("a secret was shown or logged")
			}
		}
	})
	t.Run("the publisher's password goes along with the pass", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		csrf := b.check().CSRF
		b.must(b.send("POST", "login", `{"pass":"`+passOfAnna+`","publisher_password":"short"}`, csrf), 400)
		b.must(b.send("POST", "login", `{"pass":"`+passOfAnna+`","publisher_password":"publisher-password-1"}`, csrf), 200)
		if fake.asked["publisher_password"] != "publisher-password-1" || fake.issued != 1 {
			t.Fatal("password lost")
		}
	})
	t.Run("what is no pass never reaches identity", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		csrf := b.check().CSRF
		for _, body := range []string{`{}`, `{"pass":""}`, `{"pass":"short"}`, `{"pass":"` + strings.Repeat("!", 43) + `"}`,
			`{"phone_number":"8999000001","otp":"123456"}`, `{"pass":"` + passOfAnna + `","otp":"123456"}`, `{"pass":"` + passOfAnna + `","replace_session_id":"` + sessionAnna + `"}`} {
			if w := b.send("POST", "login", body, csrf); w.Code < 400 || w.Code > 499 {
				t.Fatalf("%s answered %d", body, w.Code)
			}
		}
		if fake.asked != nil || f.calls.Load() != 0 {
			t.Fatal("identity was asked")
		}
	})
	t.Run("a login needs the one-time value, its token and the address of Maps", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		view := b.check()
		value := b.cookies[a.loginCookieName]
		body := `{"pass":"` + passOfAnna + `"}`
		b.must(b.send("POST", "login", body, value.Value), 403)
		b.must(b.send("POST", "login", body, view.Challenge), 403)
		delete(b.cookies, a.loginCookieName)
		b.must(b.send("POST", "login", body, view.CSRF), 403)
		r := peerRequest(f, a, "POST", "/api/v1/maps-session/login", "")
		r.Body, r.ContentLength = io.NopCloser(strings.NewReader(body)), int64(len(body))
		r.AddCookie(value)
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("Origin", "https://labouffe.test")
		r.Header.Set("X-CSRF-Token", view.CSRF)
		w := httptest.NewRecorder()
		a.ServeHTTP(w, r)
		b.must(w, 403)
		if fake.asked != nil {
			t.Fatal("identity was asked")
		}
	})
	t.Run("the old ways in are gone", func(t *testing.T) {
		f, a, _, _ := signInFixture(t)
		b := newTab(t, f, a)
		csrf := b.check().CSRF
		b.must(b.send("POST", "otp", `{"phone_number":"8999000001"}`, csrf), 404)
		b.must(b.send("POST", "activity", "", csrf), 404)
	})
	t.Run("a refused pass is a visitor, not an error of Maps", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		fake.ended = true
		b := newTab(t, f, a)
		b.must(b.signIn(), 401)
		if len(store.rows) != 0 || b.cookies[a.cookieName] != nil {
			t.Fatal("something was kept")
		}
	})
}

func TestMapsNeverEndsTheSharedSessionByItself(t *testing.T) {
	t.Run("S-029 A second sign-in deletes the old record, and the app's session lives", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		old := *b.cookies[a.cookieName]
		b.must(b.signIn(), 200)
		if old.Value == b.cookies[a.cookieName].Value || len(store.rows) != 1 {
			t.Fatalf("%d records", len(store.rows))
		}
		if _, ok := b.record(store); !ok {
			t.Fatal("the new record is missing")
		}
		a.reconcile(context.Background())
		if fake.logouts != 0 || fake.ended || !b.check().Authenticated {
			t.Fatal("replacing a record signed the person out")
		}
	})
	for name, setup := range map[string]struct {
		breaks func(*JavaAdapter, *memoryRelays, *identityFake)
		status int
	}{
		"S-030 The record cannot be stored after the pass was used": {func(a *JavaAdapter, store *memoryRelays, _ *identityFake) {
			a.store = &refusingRelays{memoryRelays: store, create: access.ErrUnavailable}
		}, 503},
		"S-030 No room for another record": {func(a *JavaAdapter, store *memoryRelays, _ *identityFake) {
			a.store = &refusingRelays{memoryRelays: store, create: access.ErrOverloaded}
		}, 429},
		"S-030 The first check after the pass fails": {func(_ *JavaAdapter, _ *memoryRelays, fake *identityFake) { fake.failValidate = true }, 503},
	} {
		t.Run(name, func(t *testing.T) {
			f, a, store, fake := signInFixture(t)
			b := newTab(t, f, a)
			b.must(b.signIn(), 200)
			kept, _ := b.record(store)
			setup.breaks(a, store, fake)
			b.must(b.signIn(), setup.status)
			a.reconcile(context.Background())
			if fake.logouts != 0 || fake.ended {
				t.Fatal("a failed sign-in ended the app's session")
			}
			if now, ok := b.record(store); !ok || now != kept || len(store.rows) != 1 {
				t.Fatal("a failed sign-in touched the record that was there")
			}
		})
	}
	t.Run("an old record that cannot be deleted does not fail the sign-in", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		a.store = &refusingRelays{memoryRelays: store, remove: access.ErrUnavailable}
		b.must(b.signIn(), 200)
		if fake.logouts != 0 || !b.check().Authenticated {
			t.Fatal("signed out")
		}
	})
}

// refusingRelays fails the named parts of the store, or does something before them.
type refusingRelays struct {
	*memoryRelays
	create, remove, load        error
	beforeCreate, beforeReplace func()
}

func (s *refusingRelays) Load(ctx context.Context, id string) (RelayState, bool, error) {
	if s.load != nil {
		return RelayState{}, false, s.load
	}
	return s.memoryRelays.Load(ctx, id)
}
func (s *refusingRelays) Replace(ctx context.Context, id, generation string, state RelayState) (bool, error) {
	if before := s.beforeReplace; before != nil {
		s.beforeReplace = nil
		before()
	}
	return s.memoryRelays.Replace(ctx, id, generation, state)
}

func (s *refusingRelays) Create(ctx context.Context, id string, state RelayState) error {
	if s.create != nil {
		return s.create
	}
	if before := s.beforeCreate; before != nil {
		s.beforeCreate = nil
		before()
	}
	return s.memoryRelays.Create(ctx, id, state)
}
func (s *refusingRelays) Remove(ctx context.Context, id, generation string) error {
	if s.remove != nil {
		return s.remove
	}
	return s.memoryRelays.Remove(ctx, id, generation)
}

func TestMapsStaysSignedInWhileThePageIsOpen(t *testing.T) {
	t.Run("S-031 The page stays open for an hour and is signed in all the time", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		fake.life = 4 * time.Minute // what is left of a credential when the page renews it
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		cookie, token := b.cookies[a.cookieName].Value, b.check().CSRF
		fake.life = 8 * time.Minute
		for i := 0; i < 6; i++ {
			before, _ := b.record(store)
			b.must(b.send("POST", "refresh", "", token), 200)
			after, ok := b.record(store)
			if !ok || after.Credential == before.Credential || after.Created != before.Created || after.SessionID != before.SessionID || after.CSRF != before.CSRF {
				t.Fatal("renewal changed more, or less, than the credential")
			}
			if age := b.cookies[a.cookieName].MaxAge; b.cookies[a.cookieName].Value != cookie || age < 440 || age > 480 {
				t.Fatalf("the cookie did not move with the record: %d s", age)
			}
			if view := b.check(); !view.Authenticated || view.ExpiresAt != after.CredentialExpires.Format(time.RFC3339Nano) {
				t.Fatal("signed out in between")
			}
		}
		if fake.renewed != 6 || fake.issued != 1 || fake.logouts != 0 {
			t.Fatalf("renewed %d issued %d logouts %d", fake.renewed, fake.issued, fake.logouts)
		}
		b.must(b.send("POST", "refresh", "", token), 429) // one person cannot use up identity's renewals
	})
	t.Run("a quiet page has no second end: only the credential's", func(t *testing.T) {
		f, a, _, _ := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		if expires, err := time.Parse(time.RFC3339Nano, b.check().ExpiresAt); err != nil || time.Until(expires) < 14*time.Minute {
			t.Fatal("the page is told an earlier end", expires)
		}
	})
	t.Run("S-032 Two tabs renew at once: one wins and the other goes on with the result", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		fake.life = 4 * time.Minute
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		second := newTab(t, f, a)
		second.cookies[a.cookieName] = b.cookies[a.cookieName]
		entered, both := make(chan struct{}, 2), make(chan struct{})
		fake.onRefresh = func() { entered <- struct{}{}; <-both }
		var group sync.WaitGroup
		answers := make([]*httptest.ResponseRecorder, 2)
		for i, each := range []*tab{b, second} {
			group.Add(1)
			go func() { defer group.Done(); answers[i] = each.send("POST", "refresh", "", token) }()
		}
		<-entered
		<-entered
		close(both)
		group.Wait()
		for _, answer := range answers {
			if answer.Code != 200 {
				t.Fatalf("a tab was told %d", answer.Code)
			}
		}
		state, _ := b.record(store)
		if fake.renewed != 2 || !b.check().Authenticated || !second.check().Authenticated || fake.ends[state.Credential].IsZero() || len(store.rows) != 1 {
			t.Fatal("the tabs do not share one record")
		}
	})
	t.Run("S-032 A tab that comes later finds the work done", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		b.must(b.send("POST", "refresh", "", b.check().CSRF), 200)
		if fake.renewed != 0 {
			t.Fatal("a fresh credential was renewed")
		}
	})
	t.Run("S-032 A tab that loses against a sign-out stays signed out", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		fake.life = 4 * time.Minute
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		other := newTab(t, f, a)
		other.cookies[a.cookieName] = b.cookies[a.cookieName]
		fake.onRefresh = func() { other.must(other.send("POST", "logout", "", token), 200) }
		fake.failLogout = true // the session still lives, so only the record can say no
		b.must(b.send("POST", "refresh", "", token), 401)
		if state, ok := b.record(store); ok && !state.PendingLogout {
			t.Fatal("a renewal undid the sign-out")
		}
	})
	t.Run("a renewal needs the record's token, and none follows a wish to sign out", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		fake.life = 4 * time.Minute
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		b.must(b.send("POST", "refresh", "", strings.Repeat("x", 43)), 403)
		b.cookies[a.intentCookieName] = &http.Cookie{Name: a.intentCookieName, Value: "1"}
		b.must(b.send("POST", "refresh", "", token), 401)
		if fake.renewed != 0 {
			t.Fatal("renewed")
		}
	})
	t.Run("S-033 After 20 minutes the record is over, and a pass brings the person back", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		a.now = func() time.Time { return time.Now().Add(20 * time.Minute) }
		asked := fake.validate
		// The gateway's certificate of the fixture lives an hour, so the peer stays trusted.
		if b.check().Authenticated {
			t.Fatal("signed in after the end")
		}
		if fake.validate != asked {
			t.Fatal("identity was asked about a record that is over")
		}
		b.must(b.send("POST", "refresh", "", token), 401)
		a.now = time.Now
		delete(b.cookies, a.cookieName) // the browser dropped it with its age
		b.must(b.signIn(), 200)
		if !b.check().Authenticated || fake.logouts != 0 {
			t.Fatal("not back")
		}
	})
	t.Run("S-038 Long work goes on for the same person while the page renews", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		fake.life = 4 * time.Minute
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			first, err := a.Resolve(r)
			if err != nil {
				t.Error(err)
				return
			}
			_, subject, _, _ := first.Authority()
			b.must(b.send("POST", "refresh", "", token), 200)
			time.Sleep(time.Second) // the decision of the request is over
			now, err := access.Current(r.Context(), first)
			if err != nil {
				t.Errorf("the work was stopped: %v", err)
				return
			}
			if _, who, _, _ := now.Authority(); who != subject {
				t.Error("another person")
			}
			w.WriteHeader(204)
		}))
		r := peerRequest(f, a, "GET", "/api/v1/resources/x/export", b.cookies[a.cookieName].Value)
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, r)
		b.must(w, 204)
		if fake.renewed != 1 {
			t.Fatal("no renewal happened")
		}
	})
}

func TestSigningOutOnEitherSite(t *testing.T) {
	t.Run("S-034 The app's session ends, and the next check on Maps says so", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		fake.ended = true
		if view := b.check(); view.Authenticated || view.Challenge == "" {
			t.Fatal("Maps did not notice, or cannot ask again")
		}
		r := peerRequest(f, a, "GET", "/api/v1/resources", b.cookies[a.cookieName].Value)
		if _, err := a.Resolve(r); !errors.Is(err, access.ErrUnauthenticated) {
			t.Fatal("still allowed", err)
		}
		_ = store
	})
	t.Run("S-035 Sign out on Maps ends the app's session", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		w := b.send("POST", "logout", "", b.check().CSRF)
		b.must(w, 200)
		if !fake.ended || fake.logouts != 1 || !strings.Contains(w.Body.String(), `"upstream_revoked":true`) || b.cookies[a.cookieName] != nil {
			t.Fatal("the app is still signed in", w.Body.String())
		}
		for _, state := range store.rows {
			if state.Credential != "" || !state.UpstreamRevoked {
				t.Fatal("the credential was kept")
			}
		}
		b.must(b.signIn(), 401)
	})
	t.Run("S-036 Identity is down: signed out on Maps at once, and the rest is repeated until it is confirmed", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		fake.failLogout = true
		w := b.send("POST", "logout", "", b.check().CSRF)
		b.must(w, 200)
		if !strings.Contains(w.Body.String(), `"local_invalidated":true`) || !strings.Contains(w.Body.String(), `"upstream_revoked":false`) || b.check().Authenticated {
			t.Fatal("wrong answer", w.Body.String())
		}
		// The app's session still lives, so a pass can be had. It must not undo the sign-out.
		if w = b.signIn(); w.Code != 409 || !strings.Contains(w.Body.String(), "SIGN_OUT_PENDING") {
			t.Fatalf("a pass undid the sign-out: %d", w.Code)
		}
		a.reconcile(context.Background())
		if fake.ended {
			t.Fatal("the fixture confirmed too early")
		}
		fake.failLogout = false
		a.reconcile(context.Background())
		if !fake.ended || fake.logouts != 4 {
			t.Fatalf("not repeated until confirmed: %d", fake.logouts)
		}
		for _, state := range store.rows {
			if !state.UpstreamRevoked {
				t.Fatal("the confirmation was not kept")
			}
		}
		// A new sign-in in the app is another session of the same person.
		fake.ended = false
		b.must(b.signIn(), 200)
		if !b.check().Authenticated {
			t.Fatal("kept out for ever")
		}
	})
}

// wish sets the mark of the page: the person pressed "Sign out" while this view was shown.
func (b *tab) wish(view SessionView) {
	b.cookies[b.a.intentCookieName] = &http.Cookie{Name: b.a.intentCookieName, Value: view.SignOutRef}
}

func (b *tab) refused(code string) {
	b.t.Helper()
	w := b.signIn()
	if w.Code != 409 || !strings.Contains(w.Body.String(), `"`+code+`"`) || b.cookies[b.a.cookieName] != nil {
		b.t.Fatalf("answered %d %s, want %s", w.Code, w.Body.String(), code)
	}
}

func TestASignOutHolds(t *testing.T) {
	t.Run("S-056 A sign-out that never arrived is done with the next pass, and nobody is signed in by it", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		view := b.check()
		if len(view.SignOutRef) != 43 || strings.Contains(view.SignOutRef, sessionAnna) {
			t.Fatal("the page cannot name the session")
		}
		b.wish(view)
		if b.check().Authenticated {
			t.Fatal("still signed in")
		}
		b.refused("SIGNED_OUT")
		if !fake.ended || fake.logouts != 1 || len(store.rows) != 1 {
			t.Fatal("the app is still signed in")
		}
		for _, state := range store.rows {
			if !state.UpstreamRevoked || state.Credential != "" {
				t.Fatal("the confirmation was not kept")
			}
		}
	})
	t.Run("S-056 The same after the record has ended, and with identity down at first", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		b.wish(b.check())
		delete(b.cookies, a.cookieName)
		clear(store.rows)
		fake.failLogout = true
		b.refused("SIGN_OUT_PENDING")
		if b.check().Authenticated || fake.ended {
			t.Fatal("wrong state")
		}
		fake.failLogout = false
		a.reconcile(context.Background())
		if !fake.ended {
			t.Fatal("not repeated")
		}
	})
	t.Run("S-055 A new sign-in in the app is not taken for the session that was left, and that one still ends", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		old, view := *b.cookies[a.cookieName], b.check()
		b.wish(view)
		fake.session = sessionNext
		b.must(b.signIn(), 200)
		if b.cookies[a.intentCookieName] != nil || !b.check().Authenticated || fake.logouts != 0 {
			t.Fatal("the new session was not taken")
		}
		if state := store.rows[digest.Hex(old.Value)]; !state.PendingLogout || state.SessionID != sessionAnna {
			t.Fatal("the sign-out of the old session was lost")
		}
	})
	t.Run("S-055 The mark of an old sign-out does not end the session that was started since", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		old, left := b.check(), b.cookies[a.cookieName]
		fake.session = sessionNext
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		b.wish(old) // a tab that slept still waits for its own sign-out
		b.must(b.send("GET", "logout-status", "", ""), 401)
		b.must(b.send("POST", "logout-proof", "", ""), 401)
		b.must(b.send("POST", "logout", "", token), 401)
		if fake.logouts != 0 {
			t.Fatal("the new session was ended")
		}
		delete(b.cookies, a.intentCookieName)
		if !b.check().Authenticated {
			t.Fatal("the new session is gone")
		}
		// The page's answer about the old one comes from its own record, where that is still there.
		fake.session = sessionAnna
		c := newTab(t, f, a)
		c.must(c.signIn(), 200)
		view := c.check()
		fake.failLogout = true
		c.must(c.send("POST", "logout", "", view.CSRF), 200)
		c.cookies[a.cookieName] = b.cookies[a.cookieName]
		c.wish(view)
		if w := c.send("GET", "logout-status", "", ""); w.Code != 200 || !strings.Contains(w.Body.String(), `"local_invalidated":true`) {
			t.Fatal("wrong record", w.Code, w.Body.String(), left != nil)
		}
	})
	t.Run("the cookie of a sign-out comes with it and goes with the next sign-in", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		b.wish(b.check())
		b.refused("SIGNED_OUT")
		if kept := b.cookies[a.logoutCookieName]; kept == nil || kept.MaxAge != 24*60*60 {
			t.Fatal("the page cannot ask about the sign-out")
		}
		fake.ended, fake.session = false, sessionNext
		b.must(b.signIn(), 200)
		if b.cookies[a.logoutCookieName] != nil {
			t.Fatal("the old sign-out is still asked about")
		}
	})
	t.Run("only the page of Maps gets the proof for a sign-out", func(t *testing.T) {
		f, a, _, _ := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		for _, origin := range []string{"https://evil.example", "https://labouffe.in", ""} {
			r := peerRequest(f, a, "POST", "/api/v1/maps-session/logout-proof", b.cookies[a.cookieName].Value)
			r.Header.Del("Origin")
			if origin != "" {
				r.Header.Set("Origin", origin)
			}
			w := httptest.NewRecorder()
			a.ServeHTTP(w, r)
			if w.Code != 403 || strings.Contains(w.Body.String(), "csrf") {
				t.Fatalf("%q answered %d", origin, w.Code)
			}
		}
		b.must(b.send("POST", "logout-proof", "", ""), 200)
	})
	t.Run("an unconfirmed sign-out is kept a day longer than its credential, a confirmed one is not", func(t *testing.T) {
		end := time.Now()
		state := RelayState{CredentialExpires: end, PendingLogout: true}
		if kept := retention(state); !kept.Equal(end.Add(24 * time.Hour)) {
			t.Fatal(kept)
		}
		state.UpstreamRevoked = true
		if kept := retention(state); !kept.Equal(end) {
			t.Fatal(kept)
		}
	})
	t.Run("a sign-out that is still repeated neither keeps a new session out nor gets lost by it", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		old := b.cookies[a.cookieName]
		fake.failLogout = true
		b.must(b.send("POST", "logout", "", b.check().CSRF), 200)
		fake.session = sessionNext
		b.cookies[a.cookieName] = old // the answer to the sign-out did not arrive
		b.must(b.signIn(), 200)
		if state, ok := store.rows[digest.Hex(old.Value)]; !ok || !state.PendingLogout || len(store.rows) != 2 {
			t.Fatal("the repetition was deleted")
		}
	})
	t.Run("the answer to a sign-out was lost, and the record alone keeps the pass out", func(t *testing.T) {
		f, a, _, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		old := b.cookies[a.cookieName]
		fake.failLogout = true
		b.must(b.send("POST", "logout", "", b.check().CSRF), 200)
		delete(b.cookies, a.logoutCookieName)
		b.cookies[a.cookieName] = old
		b.refused("SIGN_OUT_PENDING")
	})
	t.Run("nobody is let in while the records cannot be read", func(t *testing.T) {
		f, a, store, _ := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		a.store = &refusingRelays{memoryRelays: store, load: access.ErrUnavailable}
		b.must(b.signIn(), 503)
	})
	t.Run("a renewal at the same moment does not lose the sign-out", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		fake.life = 4 * time.Minute
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		other := newTab(t, f, a)
		other.cookies[a.cookieName] = b.cookies[a.cookieName]
		a.store = &refusingRelays{memoryRelays: store, beforeReplace: func() { other.must(other.send("POST", "refresh", "", token), 200) }}
		b.must(b.send("POST", "logout", "", token), 200)
		if fake.renewed != 1 || !fake.ended || other.check().Authenticated {
			t.Fatal("the sign-out was lost")
		}
	})
	t.Run("a sign-out while a sign-in is under way wins", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		other := newTab(t, f, a)
		other.cookies[a.cookieName] = b.cookies[a.cookieName]
		fake.failLogout = true
		a.store = &refusingRelays{memoryRelays: store, beforeCreate: func() { other.must(other.send("POST", "logout", "", token), 200) }}
		if w := b.signIn(); w.Code != 409 {
			t.Fatalf("signed in again: %d", w.Code)
		}
		if b.check().Authenticated || len(store.rows) != 1 {
			t.Fatal("a second record stayed")
		}
	})
	t.Run("a renewal never changes the person's session", func(t *testing.T) {
		f, a, store, fake := signInFixture(t)
		fake.life = 4 * time.Minute
		b := newTab(t, f, a)
		b.must(b.signIn(), 200)
		token := b.check().CSRF
		before, _ := b.record(store)
		fake.onRefresh = func() { fake.mu.Lock(); fake.session = sessionNext; fake.mu.Unlock() }
		b.must(b.send("POST", "refresh", "", token), 401)
		if after, _ := b.record(store); after != before {
			t.Fatal("the record was changed")
		}
	})
}
