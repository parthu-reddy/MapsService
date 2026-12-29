package identity

import (
	"context"
	"crypto/rand"
	"crypto/rsa"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/go-jose/go-jose/v4"
	"mapsservice.local/maps/internal/platform/digest"
)

type fixture struct {
	b        *BFF
	provider *httptest.Server
	keys     map[string]*rsa.PrivateKey
	mu       sync.Mutex
	current  string
	now      time.Time
	calls    int
}

func newFixture(t *testing.T) *fixture {
	t.Helper()
	f := &fixture{keys: map[string]*rsa.PrivateKey{}, current: "old", now: time.Unix(1800000000, 0)}
	for _, name := range []string{"old", "new"} {
		key, e := rsa.GenerateKey(rand.Reader, 2048)
		if e != nil {
			t.Fatal(e)
		}
		f.keys[name] = key
	}
	f.provider = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/.well-known/openid-configuration":
			json.NewEncoder(w).Encode(map[string]any{"issuer": f.provider.URL, "authorization_endpoint": f.provider.URL + "/auth", "token_endpoint": f.provider.URL + "/token", "jwks_uri": f.provider.URL + "/keys", "code_challenge_methods_supported": []string{"S256"}})
		case "/keys":
			f.mu.Lock()
			defer f.mu.Unlock()
			f.calls++
			json.NewEncoder(w).Encode(jose.JSONWebKeySet{Keys: []jose.JSONWebKey{{Key: &f.keys["old"].PublicKey, KeyID: "old", Algorithm: "RS256", Use: "sig"}, {Key: &f.keys["new"].PublicKey, KeyID: "new", Algorithm: "RS256", Use: "sig"}}})
		default:
			w.WriteHeader(404)
		}
	}))
	t.Cleanup(f.provider.Close)
	d := t.TempDir()
	secret := filepath.Join(d, "secret")
	os.WriteFile(secret, []byte(random()), 0600)
	policy := filepath.Join(d, "policy.json")
	os.WriteFile(policy, []byte(`{"revoked_signing_keys":[],"privileged_subjects":["publisher"]}`), 0600)
	b, e := New(context.Background(), Config{Issuer: f.provider.URL, ClientID: "maps", ClientSecretFile: secret, PublicOrigin: "https://maps.invalid", BasePath: "/maps-service/", KeyPolicyFile: policy, AllowLoopbackProviderHTTP: true})
	if e != nil {
		t.Fatal(e)
	}
	b.now = func() time.Time { return f.now }
	f.b = b
	return f
}
func (f *fixture) claims() map[string]any {
	return map[string]any{"iss": f.provider.URL, "aud": "maps", "sub": "viewer", "iat": f.now.Unix(), "nbf": f.now.Unix(), "exp": f.now.Add(time.Hour).Unix(), "nonce": "nonce"}
}
func (f *fixture) sign(t *testing.T, claims map[string]any, alg jose.SignatureAlgorithm, kid string) string {
	t.Helper()
	var key any = f.keys["old"]
	if kid == "new" {
		key = f.keys["new"]
	}
	if alg == jose.HS256 {
		key = []byte(strings.Repeat("x", 32))
	}
	signer, e := jose.NewSigner(jose.SigningKey{Algorithm: alg, Key: key}, (&jose.SignerOptions{}).WithHeader("kid", kid).WithHeader("jku", "https://attacker.invalid/key"))
	if e != nil {
		t.Fatal(e)
	}
	raw, _ := json.Marshal(claims)
	signed, e := signer.Sign(raw)
	if e != nil {
		t.Fatal(e)
	}
	value, e := signed.CompactSerialize()
	if e != nil {
		t.Fatal(e)
	}
	return value
}
func perform(b *BFF, method, path string, cookies []*http.Cookie, headers map[string]string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(method, "https://maps.invalid"+path, nil)
	for _, c := range cookies {
		r.AddCookie(c)
	}
	for k, v := range headers {
		r.Header.Set(k, v)
	}
	w := httptest.NewRecorder()
	b.ServeHTTP(w, r)
	return w
}
func TestVerifiedIDTokenPolicy(t *testing.T) {
	f := newFixture(t)
	for _, c := range []struct {
		name   string
		mutate func(map[string]any)
		valid  bool
	}{
		{"positive", func(c map[string]any) {}, true},
		{"wrong_issuer", func(c map[string]any) { c["iss"] = "https://elsewhere.invalid" }, false},
		{"wrong_audience", func(c map[string]any) { c["aud"] = "other" }, false},
		{"expired", func(c map[string]any) { c["exp"] = f.now.Unix() - 1 }, false},
		{"expiry_exact", func(c map[string]any) { c["exp"] = f.now.Unix() }, false},
		{"expiry_plus_one", func(c map[string]any) { c["exp"] = f.now.Unix() + 1 }, true},
		{"nbf_before", func(c map[string]any) { c["nbf"] = f.now.Unix() - 1 }, true},
		{"nbf_exact", func(c map[string]any) { c["nbf"] = f.now.Unix() }, true},
		{"nbf_plus_one", func(c map[string]any) { c["nbf"] = f.now.Unix() + 1 }, false},
		{"iat_future", func(c map[string]any) { c["iat"] = f.now.Unix() + 1 }, false},
		{"iat_missing", func(c map[string]any) { delete(c, "iat") }, false},
		{"nonce_missing", func(c map[string]any) { delete(c, "nonce") }, false},
		{"nonce_wrong", func(c map[string]any) { c["nonce"] = "different" }, false},
		{"multi_aud_no_azp", func(c map[string]any) { c["aud"] = []string{"maps", "other"} }, false},
		{"azp_wrong", func(c map[string]any) { c["azp"] = "other" }, false},
		{"multi_aud_exact_azp", func(c map[string]any) { c["aud"] = []string{"maps", "other"}; c["azp"] = "maps" }, true},
		{"empty_subject", func(c map[string]any) { c["sub"] = "" }, false},
		{"privileged_password_only", func(c map[string]any) { c["sub"] = "publisher"; c["amr"] = []string{"pwd"} }, false},
		{"privileged_otp_only", func(c map[string]any) { c["sub"] = "publisher"; c["amr"] = []string{"otp"} }, false},
		{"privileged_mfa", func(c map[string]any) { c["sub"] = "publisher"; c["amr"] = []string{"pwd", "otp"} }, true},
	} {
		t.Run(c.name, func(t *testing.T) {
			claims := f.claims()
			c.mutate(claims)
			_, e := f.b.verify(context.Background(), f.sign(t, claims, jose.RS256, "old"), "nonce")
			if (e == nil) != c.valid {
				t.Fatalf("valid=%v error=%v", c.valid, e)
			}
		})
	}
}
func TestKeyAlgorithmAndRevocation(t *testing.T) {
	f := newFixture(t)
	for _, x := range []struct {
		alg   jose.SignatureAlgorithm
		kid   string
		valid bool
	}{{jose.RS256, "old", true}, {jose.RS256, "new", true}, {jose.RS256, "unknown", false}, {jose.HS256, "old", false}} {
		_, err := f.b.verify(context.Background(), f.sign(t, f.claims(), x.alg, x.kid), "nonce")
		if (err == nil) != x.valid {
			t.Fatal("signature policy", x.alg, x.kid)
		}
	}
	os.WriteFile(f.b.config.KeyPolicyFile, []byte(`{"revoked_signing_keys":["old"],"privileged_subjects":[]}`), 0600)
	if _, err := f.b.verify(context.Background(), f.sign(t, f.claims(), jose.RS256, "old"), "nonce"); err == nil {
		t.Fatal("revoked signer accepted")
	}
	if _, err := f.b.verify(context.Background(), f.sign(t, f.claims(), jose.RS256, "new"), "nonce"); err != nil {
		t.Fatal(err)
	}
}
func TestLoginBindingAndRedirectAdmission(t *testing.T) {
	f := newFixture(t)
	b := f.b
	for _, path := range []string{"/api/v1/auth/login?return=https://attacker.invalid", "/api/v1/auth/login?redirect_uri=%2f%2fevil.invalid"} {
		if w := perform(b, "POST", path, nil, map[string]string{"Origin": b.config.PublicOrigin}); w.Code != 400 {
			t.Fatal(w.Code)
		}
	}
	if w := perform(b, "POST", "/api/v1/auth/login", nil, map[string]string{"Origin": "https://evil.invalid"}); w.Code != 403 {
		t.Fatal(w.Code)
	}
	w := perform(b, "POST", "/api/v1/auth/login", nil, map[string]string{"Origin": b.config.PublicOrigin})
	if w.Code != 303 {
		t.Fatal(w.Code)
	}
	u, _ := url.Parse(w.Header().Get("Location"))
	q := u.Query()
	if q.Get("code_challenge_method") != "S256" || q.Get("nonce") == "" || q.Get("redirect_uri") != "https://maps.invalid/maps-service/api/v1/auth/callback" {
		t.Fatal("unsafe authorization parameters")
	}
	c := w.Result().Cookies()[0]
	if !c.Secure || !c.HttpOnly || c.SameSite != http.SameSiteLaxMode || c.Path != "/maps-service/" || c.Domain != "" {
		t.Fatal("cookie policy")
	}
	state := q.Get("state")
	before := len(b.pending)
	for _, query := range []string{"state=" + state + "&code=canary", "state=unknown&code=canary", "code=canary", "state=" + state + "&state=" + state + "&code=canary"} {
		w = perform(b, "GET", "/api/v1/auth/callback?"+query, nil, nil)
		if w.Code < 400 || len(b.pending) != before {
			t.Fatal("foreign callback altered transaction")
		}
		if strings.Contains(w.Body.String(), "canary") {
			t.Fatal("code reflected")
		}
	}
	f.now = f.now.Add(LoginTTL)
	w = perform(b, "GET", "/api/v1/auth/callback?state="+state+"&code=canary", []*http.Cookie{c}, nil)
	if w.Code != 401 || len(b.pending) != 0 {
		t.Fatal("expired state accepted")
	}
}
func TestSessionExpiryLogoutAndPolicyFailure(t *testing.T) {
	f := newFixture(t)
	b := f.b
	id := random()
	b.sessions[digest.Hex(id)] = session{subject: "viewer", kid: "old", csrf: "csrf-proof", created: f.now, expires: f.now.Add(SessionTTL), lastRead: f.now}
	cookies := []*http.Cookie{{Name: sessionCookie, Value: id}}
	w := perform(b, "GET", "/api/v1/auth/session", cookies, nil)
	if !strings.Contains(w.Body.String(), `"authenticated":true`) {
		t.Fatal(w.Body.String())
	}
	for _, headers := range []map[string]string{{"Origin": b.config.PublicOrigin}, {"Origin": "https://evil.invalid", "X-CSRF-Token": "csrf-proof"}, {"Origin": b.config.PublicOrigin, "X-CSRF-Token": "wrong"}} {
		if w = perform(b, "POST", "/api/v1/auth/logout", cookies, headers); w.Code != 403 {
			t.Fatal("logout CSRF")
		}
	}
	w = perform(b, "POST", "/api/v1/auth/logout", cookies, map[string]string{"Origin": b.config.PublicOrigin, "X-CSRF-Token": "csrf-proof"})
	if w.Code != 204 {
		t.Fatal(w.Code)
	}
	w = perform(b, "GET", "/api/v1/auth/session", cookies, nil)
	if strings.Contains(w.Body.String(), `"authenticated":true`) {
		t.Fatal("logout replay")
	}
	for _, delta := range []time.Duration{IdleTTL - 1, IdleTTL, SessionTTL} {
		b.sessions[digest.Hex(id)] = session{subject: "viewer", kid: "old", created: f.now, expires: f.now.Add(SessionTTL), lastRead: f.now}
		start := f.now
		f.now = f.now.Add(delta)
		_, ok, _ := b.current(httptest.NewRequest("GET", "https://maps.invalid", nil))
		_ = ok
		w = perform(b, "GET", "/api/v1/auth/session", cookies, nil)
		want := delta < IdleTTL
		if strings.Contains(w.Body.String(), `"authenticated":true`) != want {
			t.Fatal("expiry boundary", delta)
		}
		f.now = start
	}
	os.Remove(b.config.KeyPolicyFile)
	if w = perform(b, "GET", "/api/v1/auth/session", cookies, nil); w.Code != 503 {
		t.Fatal("policy unavailable did not fail closed")
	}
}
func TestBoundedState(t *testing.T) {
	f := newFixture(t)
	b := f.b
	for i := 0; i < maxPending; i++ {
		b.pending[random()] = transaction{expires: f.now.Add(LoginTTL)}
	}
	if w := perform(b, "POST", "/api/v1/auth/login", nil, map[string]string{"Origin": b.config.PublicOrigin}); w.Code != 503 {
		t.Fatal("pending quota")
	}
	f.now = f.now.Add(LoginTTL)
	if w := perform(b, "POST", "/api/v1/auth/login", nil, map[string]string{"Origin": b.config.PublicOrigin}); w.Code != 303 || len(b.pending) != 1 {
		t.Fatal("expiry does not reclaim quota")
	}
}
func TestStrictConfiguration(t *testing.T) {
	f := newFixture(t)
	for _, change := range []func(*Config){func(c *Config) { c.PublicOrigin = "http://maps.invalid" }, func(c *Config) { c.PublicOrigin = "https://maps.invalid/path" }, func(c *Config) { c.Issuer = "http://public.invalid" }, func(c *Config) { c.BasePath = "//evil/" }, func(c *Config) { c.BasePath = "/../" }} {
		c := f.b.config
		change(&c)
		if c.validate() == nil {
			t.Fatal("unsafe config accepted")
		}
	}
}

func TestConfiguredProviderOutageRetriesFailClosed(t *testing.T) {
	f := newFixture(t)
	attempts := 0
	h := &configuredHandler{config: f.b.config, connect: func(context.Context, Config) (*BFF, error) {
		attempts++
		if attempts == 1 {
			return nil, os.ErrNotExist
		}
		return f.b, nil
	}}
	call := func() *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "https://maps.invalid/api/v1/auth/session", nil))
		return w
	}
	first, second := call().Code, call().Code
	if first != 503 || second != 503 || attempts != 1 {
		t.Fatal("provider retry throttle/fail-closed policy")
	}
	h.retryAt = time.Now().Add(-time.Second)
	w := call()
	if w.Code != 200 || !strings.Contains(w.Body.String(), `"available":true`) || strings.Contains(w.Body.String(), `"authenticated":true`) || attempts != 2 {
		t.Fatal("provider recovery")
	}
}
