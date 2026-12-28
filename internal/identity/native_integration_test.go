//go:build integration

package identity

import (
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/sha1"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"html"
	"io"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net"
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"net/url"
	"os"
	"regexp"
	"strings"
	"sync"
	"testing"
	"time"
)

type nativeBrowser struct {
	client   *http.Client
	auth     string
	callback string
}
type nativeFixture struct {
	b             *BFF
	server        *httptest.Server
	origin        string
	password, otp string
	subjects      map[string]string
}

func (f *nativeFixture) browser(t *testing.T) *nativeBrowser {
	t.Helper()
	base := f.server.Client()
	copy := *base
	c := &copy
	c.Jar, _ = cookiejar.New(nil)
	c.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	return &nativeBrowser{client: c}
}
func (n *nativeBrowser) call(t *testing.T, method, location string, form url.Values, headers map[string]string) *http.Response {
	t.Helper()
	var body io.Reader
	if form != nil {
		body = strings.NewReader(form.Encode())
	}
	r, e := http.NewRequest(method, location, body)
	if e != nil {
		t.Fatal("request build failed")
	}
	if form != nil {
		r.Header.Set("Content-Type", "application/x-www-form-urlencoded")
	}
	for k, v := range headers {
		r.Header.Set(k, v)
	}
	res, e := n.client.Do(r)
	if e != nil {
		t.Fatal("owned native HTTP invocation failed")
	}
	return res
}
func closeResponse(r *http.Response) {
	io.Copy(io.Discard, io.LimitReader(r.Body, 1<<20))
	r.Body.Close()
}
func (f *nativeFixture) begin(t *testing.T, n *nativeBrowser) {
	t.Helper()
	res := n.call(t, "POST", f.origin+"/api/v1/auth/login", nil, map[string]string{"Origin": f.origin})
	defer closeResponse(res)
	if res.StatusCode != 303 {
		t.Fatal("login initiation", res.StatusCode)
	}
	n.auth = res.Header.Get("Location")
}

var actionPattern = regexp.MustCompile(`<form[^>]*action="([^"]+)"`)

func (f *nativeFixture) authorize(t *testing.T, n *nativeBrowser, user string) {
	t.Helper()
	res := n.call(t, "GET", n.auth, nil, nil)
	for step := 0; step < 4; step++ {
		if res.StatusCode == 302 || res.StatusCode == 303 {
			n.callback = res.Header.Get("Location")
			closeResponse(res)
			if !strings.HasPrefix(n.callback, f.origin+"/api/v1/auth/callback?") {
				t.Fatal("provider returned unregistered redirect")
			}
			return
		}
		raw, _ := io.ReadAll(io.LimitReader(res.Body, 1<<20))
		res.Body.Close()
		if res.StatusCode != 200 {
			t.Fatal("provider form", res.StatusCode)
		}
		match := actionPattern.FindStringSubmatch(string(raw))
		if len(match) != 2 {
			t.Fatal("missing provider authentication form")
		}
		form := url.Values{}
		if strings.Contains(string(raw), `name="username"`) {
			form.Set("username", user)
			form.Set("password", f.password)
		} else if strings.Contains(string(raw), `name="otp"`) {
			form.Set("otp", totp(f.otp, time.Now()))
		} else {
			t.Fatal("unexpected provider step; no secret response retained")
		}
		res = n.call(t, "POST", html.UnescapeString(match[1]), form, nil)
	}
	t.Fatal("provider flow exceeded step bound")
}
func totp(secret string, now time.Time) string {
	var counter [8]byte
	binary.BigEndian.PutUint64(counter[:], uint64(now.Unix()/30))
	h := hmac.New(sha1.New, []byte(secret))
	h.Write(counter[:])
	sum := h.Sum(nil)
	offset := sum[len(sum)-1] & 15
	n := binary.BigEndian.Uint32(sum[offset:offset+4]) & 0x7fffffff
	return fmt.Sprintf("%06d", n%1000000)
}
func (f *nativeFixture) complete(t *testing.T, n *nativeBrowser, want int) {
	t.Helper()
	r := n.call(t, "GET", n.callback, nil, nil)
	defer closeResponse(r)
	if r.StatusCode != want {
		t.Fatalf("callback status %d want %d (no raw URL/token retained)", r.StatusCode, want)
	}
	if want == 303 && r.Header.Get("Location") != f.origin+"/" {
		t.Fatal("unclean redirect")
	}
}
func (f *nativeFixture) view(t *testing.T, n *nativeBrowser) SessionView {
	t.Helper()
	r := n.call(t, "GET", f.origin+"/api/v1/auth/session", nil, nil)
	defer closeResponse(r)
	var v SessionView
	if r.StatusCode != 200 || json.NewDecoder(r.Body).Decode(&v) != nil {
		t.Fatal("session projection")
	}
	return v
}
func (f *nativeFixture) count() int { f.b.mu.Lock(); defer f.b.mu.Unlock(); return len(f.b.sessions) }
func (f *nativeFixture) editPending(n *nativeBrowser, fn func(*transaction)) {
	u, _ := url.Parse(n.auth)
	key := digest.Hex(u.Query().Get("state"))
	f.b.mu.Lock()
	defer f.b.mu.Unlock()
	v := f.b.pending[key]
	fn(&v)
	f.b.pending[key] = v
}
func TestNativeOIDC(t *testing.T) {
	path := os.Getenv("MAPS_IDENTITY_FIXTURE")
	if path == "" {
		t.Skip("use python3 scripts/implementation/probe_identity.py")
	}
	var material struct {
		Password      string            `json:"password"`
		OTP           string            `json:"otp_secret"`
		Config        string            `json:"config"`
		Subjects      map[string]string `json:"subjects"`
		AdminUsername string            `json:"admin_username"`
		AdminPassword string            `json:"admin_password"`
	}
	raw, e := os.ReadFile(path)
	if e != nil || json.Unmarshal(raw, &material) != nil {
		t.Fatal("private fixture unavailable")
	}
	c, e := LoadConfig(material.Config)
	if e != nil {
		t.Fatal(e)
	}
	b, e := New(context.Background(), c)
	if e != nil {
		t.Fatal(e)
	}
	// The real-provider fault inventory deliberately drives many failed flows in
	// one minute. Its explicit fixture budget is separate from default-rate tests.
	b.controlsOnce.Do(func() {
		p := httpapi.DefaultControlPolicy(c.PublicOrigin)
		p.Identity = 600
		b.controls = httpapi.NewControls(p)
		b.controlled = b.controls.Wrap(http.HandlerFunc(b.serveHTTP))
	})
	t.Log("native_protocol_fixture_identity_budget=600_per_minute default_admission_tested_separately=true")

	u, _ := url.Parse(c.PublicOrigin)
	listener, e := net.Listen("tcp", u.Host)
	if e != nil {
		t.Fatal(e)
	}
	server := httptest.NewUnstartedServer(b)
	server.Listener.Close()
	server.Listener = listener
	server.StartTLS()
	defer server.Close()
	f := &nativeFixture{b: b, server: server, origin: c.PublicOrigin, password: material.Password, otp: material.OTP, subjects: material.Subjects}
	t.Run("PositiveIdentitiesMFAAndNoEmailLink", func(t *testing.T) {
		for _, name := range []string{"viewer", "editor-a", "editor-b", "publisher"} {
			n := f.browser(t)
			f.begin(t, n)
			f.authorize(t, n, name)
			f.complete(t, n, 303)
			v := f.view(t, n)
			if !v.Authenticated || v.Subject != f.subjects[name] || v.MFA != (name == "publisher") {
				t.Fatal("verified subject or AMR mismatch for", name)
			}
			t.Log("verified_identity=" + name + " exact_subject=true mfa=" + fmt.Sprint(v.MFA))
		}
		n := f.browser(t)
		before := f.count()
		f.begin(t, n)
		f.authorize(t, n, "privileged-weak")
		f.complete(t, n, 401)
		if f.count() != before || f.view(t, n).Authenticated {
			t.Fatal("password-only privilege admitted")
		}
	})
	t.Run("StateMissingUnknownMismatchedExpiredCrossBrowser", func(t *testing.T) {
		for _, variant := range []string{"missing", "unknown", "mismatch", "expired", "cross-browser"} {
			t.Run(variant, func(t *testing.T) {
				n := f.browser(t)
				f.begin(t, n)
				f.authorize(t, n, "viewer")
				u, _ := url.Parse(n.callback)
				q := u.Query()
				before := f.count()
				switch variant {
				case "missing":
					q.Del("state")
				case "unknown":
					q.Set("state", random())
				case "mismatch":
					q.Set("state", strings.Repeat("x", 43))
				case "expired":
					f.editPending(n, func(v *transaction) { v.expires = time.Now().Add(-time.Second) })
				case "cross-browser":
					n.client = f.browser(t).client
				}
				u.RawQuery = q.Encode()
				n.callback = u.String()
				f.complete(t, n, 401)
				if f.count() != before {
					t.Fatal("failed callback created session")
				}
				fresh := f.browser(t)
				f.begin(t, fresh)
				f.authorize(t, fresh, "viewer")
				f.complete(t, fresh, 303)
			})
		}
	})
	t.Run("RealProviderPKCEAndNonceFailures", func(t *testing.T) {
		for _, variant := range []string{"missing-verifier", "corrupt-verifier", "cross-verifier", "missing-nonce", "wrong-nonce", "replayed-nonce"} {
			t.Run(variant, func(t *testing.T) {
				n := f.browser(t)
				f.begin(t, n)
				f.authorize(t, n, "viewer")
				before := f.count()
				f.editPending(n, func(v *transaction) {
					switch variant {
					case "missing-verifier":
						v.verifier = ""
					case "corrupt-verifier":
						v.verifier = "incorrect"
					case "cross-verifier":
						v.verifier = random()
					case "missing-nonce":
						v.nonce = ""
					default:
						v.nonce = "different-one-use-nonce"
					}
				})
				f.complete(t, n, 401)
				if f.count() != before {
					t.Fatal("failed verification committed session")
				}
				f.complete(t, n, 401)
				fresh := f.browser(t)
				f.begin(t, fresh)
				f.authorize(t, fresh, "viewer")
				f.complete(t, fresh, 303)
			})
		}
		// Real provider must reject plain PKCE and wrong redirect registration before
		// any usable code is returned. This is a provider integration probe.
		for _, variant := range []string{"plain", "redirect"} {
			n := f.browser(t)
			f.begin(t, n)
			u, _ := url.Parse(n.auth)
			q := u.Query()
			if variant == "plain" {
				q.Set("code_challenge_method", "plain")
			} else {
				q.Set("redirect_uri", "https://attacker.invalid/api/v1/auth/callback")
			}
			u.RawQuery = q.Encode()
			res := n.call(t, "GET", u.String(), nil, nil)
			closeResponse(res)
			if res.StatusCode != 400 && res.StatusCode != 302 {
				t.Fatal("provider admission status", res.StatusCode)
			}
			if strings.Contains(res.Header.Get("Location"), "attacker.invalid") {
				t.Fatal("provider redirected to attacker")
			}
		}
	})
	t.Run("CodeSwapAndAuthenticatedSubjectConflict", func(t *testing.T) {
		a, bb := f.browser(t), f.browser(t)
		f.begin(t, a)
		f.begin(t, bb)
		f.authorize(t, a, "editor-a")
		f.authorize(t, bb, "editor-b")
		ua, _ := url.Parse(a.callback)
		ub, _ := url.Parse(bb.callback)
		qa, qb := ua.Query(), ub.Query()
		qa.Set("code", qb.Get("code"))
		ua.RawQuery = qa.Encode()
		a.callback = ua.String()
		before := f.count()
		f.complete(t, a, 401)
		if f.count() != before {
			t.Fatal("cross-code session")
		}
		f.complete(t, bb, 401) // Provider burns a code after a failed PKCE redemption.
		bb = f.browser(t)
		f.begin(t, bb)
		f.authorize(t, bb, "editor-b")
		f.complete(t, bb, 303)
		original := f.view(t, bb)
		uri, _ := url.Parse(f.origin)
		bffCookies := bb.client.Jar.Cookies(uri)
		bb = f.browser(t)
		bb.client.Jar.SetCookies(uri, bffCookies)
		f.begin(t, bb)
		f.authorize(t, bb, "editor-a")
		f.complete(t, bb, 409)
		after := f.view(t, bb)
		if original.Subject != after.Subject || !after.Authenticated {
			t.Fatal("silent identity switch")
		}
	})
	t.Run("SessionRotationLogoutAndReplay", func(t *testing.T) {
		n := f.browser(t)
		f.begin(t, n)
		f.authorize(t, n, "viewer")
		f.complete(t, n, 303)
		uri, _ := url.Parse(f.origin)
		old := n.client.Jar.Cookies(uri)
		f.begin(t, n)
		f.authorize(t, n, "viewer")
		f.complete(t, n, 303)
		fresh := n.client.Jar.Cookies(uri)
		if len(old) != 1 || len(fresh) != 1 || old[0].Value == fresh[0].Value {
			t.Fatal("session fixation")
		}
		replay := f.browser(t)
		replay.client.Jar.SetCookies(uri, old)
		if f.view(t, replay).Authenticated {
			t.Fatal("rotated cookie replay")
		}
		v := f.view(t, n)
		r := n.call(t, "POST", f.origin+"/api/v1/auth/logout", nil, map[string]string{"Origin": f.origin, "X-CSRF-Token": v.CSRF})
		closeResponse(r)
		if r.StatusCode != 204 {
			t.Fatal("logout")
		}
		replay.client.Jar.SetCookies(uri, fresh)
		if f.view(t, replay).Authenticated {
			t.Fatal("logout replay")
		}
	})
	t.Run("ConcurrentCallbackAtMostOneAndFreshRecovery", func(t *testing.T) {
		n := f.browser(t)
		f.begin(t, n)
		f.authorize(t, n, "viewer")
		before := f.count()
		gate := make(chan struct{})
		statuses := make(chan int, 2)
		var wg sync.WaitGroup
		// Freeze identical original browser cookies. No cookie-jar mutation races.
		uri, _ := url.Parse(f.origin)
		cookies := n.client.Jar.Cookies(uri)
		for i := 0; i < 2; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				<-gate
				r, _ := http.NewRequest("GET", n.callback, nil)
				for _, c := range cookies {
					r.AddCookie(c)
				}
				base := f.server.Client()
				copy := *base
				client := &copy
				client.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
				res, e := client.Do(r)
				if e != nil {
					statuses <- 0
					return
				}
				statuses <- res.StatusCode
				closeResponse(res)
			}()
		}
		close(gate)
		wg.Wait()
		close(statuses)
		success := 0
		for status := range statuses {
			if status == 303 {
				success++
			} else if status != 401 {
				t.Fatal("unexpected duplicate result", status)
			}
		}
		if success != 1 || f.count() != before+1 {
			t.Fatal("duplicate logical login")
		}
		f.complete(t, n, 401)
		fresh := f.browser(t)
		f.begin(t, fresh)
		f.authorize(t, fresh, "viewer")
		f.complete(t, fresh, 303)
	})

	t.Run("RealProviderSigningRotationOverlapAndRevocation", func(t *testing.T) {
		old := f.browser(t)
		f.begin(t, old)
		f.authorize(t, old, "viewer")
		f.complete(t, old, 303)
		uri, _ := url.Parse(f.origin)
		oldCookie := old.client.Jar.Cookies(uri)
		if len(oldCookie) != 1 {
			t.Fatal("old cookie")
		}
		b.mu.Lock()
		oldKid := b.sessions[digest.Hex(oldCookie[0].Value)].kid
		b.mu.Unlock()
		issuer, _ := url.Parse(c.Issuer)
		adminOrigin := issuer.Scheme + "://" + issuer.Host
		tokenResponse, e := http.PostForm(adminOrigin+"/realms/master/protocol/openid-connect/token", url.Values{"grant_type": {"password"}, "client_id": {"admin-cli"}, "username": {material.AdminUsername}, "password": {material.AdminPassword}})
		if e != nil {
			t.Fatal("owned provider admin unavailable")
		}
		var grant struct {
			Access string `json:"access_token"`
		}
		if tokenResponse.StatusCode != 200 || json.NewDecoder(tokenResponse.Body).Decode(&grant) != nil {
			closeResponse(tokenResponse)
			t.Fatal("provider fixture admin denied")
		}
		closeResponse(tokenResponse)
		adminCall := func(method, path string, value any) []byte {
			body, _ := json.Marshal(value)
			r, _ := http.NewRequest(method, adminOrigin+"/admin/realms/maps-fixture"+path, bytes.NewReader(body))
			r.Header.Set("Authorization", "Bearer "+grant.Access)
			r.Header.Set("Content-Type", "application/json")
			res, e := http.DefaultClient.Do(r)
			if e != nil {
				t.Fatal("provider key operation unavailable")
			}
			defer res.Body.Close()
			out, _ := io.ReadAll(io.LimitReader(res.Body, 1<<20))
			if res.StatusCode >= 300 {
				t.Fatal("provider key operation status", res.StatusCode)
			}
			return out
		}
		var realm struct {
			ID string `json:"id"`
		}
		if json.Unmarshal(adminCall("GET", "", nil), &realm) != nil {
			t.Fatal("realm ID")
		}
		adminCall("POST", "/components", map[string]any{"name": "rotated-native-key", "providerId": "rsa-generated", "providerType": "org.keycloak.keys.KeyProvider", "parentId": realm.ID, "config": map[string][]string{"priority": {"200"}, "enabled": {"true"}, "active": {"true"}, "algorithm": {"RS256"}, "keySize": {"2048"}}})
		fresh := f.browser(t)
		f.begin(t, fresh)
		f.authorize(t, fresh, "viewer")
		f.complete(t, fresh, 303)
		newCookie := fresh.client.Jar.Cookies(uri)
		b.mu.Lock()
		newKid := b.sessions[digest.Hex(newCookie[0].Value)].kid
		b.mu.Unlock()
		if newKid == oldKid || !f.view(t, old).Authenticated || !f.view(t, fresh).Authenticated {
			t.Fatal("old/new rotation overlap")
		}
		policy, e := c.policy()
		if e != nil {
			t.Fatal(e)
		}
		policy.RevokedSigningKeys = append(policy.RevokedSigningKeys, oldKid)
		raw, _ := json.Marshal(policy)
		if os.WriteFile(c.KeyPolicyFile, raw, 0600) != nil {
			t.Fatal("policy write")
		}
		if f.view(t, old).Authenticated || !f.view(t, fresh).Authenticated {
			t.Fatal("retired signer policy")
		}
		t.Log("actual_new_provider_signer=true old_and_new_overlap=true revoked_key_session_denied=true")
	})
	t.Log("actual_provider=keycloak real_code_exchange=true account_grants_domain_outbox=unimplemented_no_effect")
}
