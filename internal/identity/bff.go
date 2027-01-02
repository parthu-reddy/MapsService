package identity

import (
	"context"
	"crypto/rand"
	"crypto/subtle"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/url"
	"os"
	"strings"
	"sync"
	"time"

	"github.com/coreos/go-oidc/v3/oidc"
	"golang.org/x/oauth2"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const (
	sessionCookie = "__Secure-maps_session"
	loginCookie   = "__Secure-maps_login"
	SessionTTL    = 15 * time.Minute
	IdleTTL       = 5 * time.Minute
	LoginTTL      = 5 * time.Minute
	maxSessions   = 1024
	maxPending    = 256
)

type transaction struct {
	binding, oldSession, verifier, nonce string
	expires                              time.Time
}
type session struct {
	subject, kid, csrf         string
	mfa                        bool
	created, expires, lastRead time.Time
}
type BFF struct {
	// AccountActive is trusted wiring set before serving a domain adapter.
	// Nil supports identity-only deployments; domain transactions still check authority.
	AccountActive func(context.Context, Principal) (bool, error)
	controlsOnce  sync.Once
	controlled    http.Handler
	controls      *httpapi.Controls
	config        Config
	oauth         oauth2.Config
	verifier      *oidc.IDTokenVerifier
	client        *http.Client
	now           func() time.Time
	mu            sync.Mutex
	pending       map[string]transaction
	sessions      map[string]session
}

// New discovers only the operator-configured issuer. No URL from a JWT/header
// or a browser request participates in discovery or key retrieval.
func New(ctx context.Context, c Config) (*BFF, error) {
	if err := c.validate(); err != nil {
		return nil, err
	}
	secret, err := os.ReadFile(c.ClientSecretFile)
	if err != nil || len(secret) < 16 || len(secret) > 4096 {
		return nil, errors.New("identity secret unavailable")
	}
	if _, err = c.policy(); err != nil {
		return nil, err
	}
	client := &http.Client{Timeout: 5 * time.Second, CheckRedirect: func(req *http.Request, via []*http.Request) error { return http.ErrUseLastResponse }}
	ctx = oidc.ClientContext(ctx, client)
	p, err := oidc.NewProvider(ctx, c.Issuer)
	if err != nil {
		return nil, errors.New("identity discovery unavailable")
	}
	var discovery struct {
		PKCE []string `json:"code_challenge_methods_supported"`
		JWKS string   `json:"jwks_uri"`
	}
	if p.Claims(&discovery) != nil || !contains(discovery.PKCE, "S256") {
		return nil, errors.New("identity provider requires S256 support")
	}
	// Endpoints must stay within the configured issuer's origin. Intentional
	// multi-origin providers require a separately reviewed explicit allowlist.
	issuer, _ := url.Parse(c.Issuer)
	for _, endpoint := range []string{p.Endpoint().AuthURL, p.Endpoint().TokenURL, discovery.JWKS} {
		u, e := url.Parse(endpoint)
		if e != nil || u.Scheme != issuer.Scheme || u.Host != issuer.Host || u.User != nil || u.Fragment != "" {
			return nil, errors.New("untrusted identity endpoint")
		}
	}
	b := &BFF{config: c, client: client, now: time.Now, pending: map[string]transaction{}, sessions: map[string]session{}}
	b.oauth = oauth2.Config{ClientID: c.ClientID, ClientSecret: strings.TrimSpace(string(secret)), RedirectURL: c.PublicOrigin + c.BasePath + "api/v1/auth/callback", Endpoint: p.Endpoint(), Scopes: []string{oidc.ScopeOpenID}}
	b.oauth.Endpoint.AuthStyle = oauth2.AuthStyleInHeader
	b.verifier = p.Verifier(&oidc.Config{ClientID: c.ClientID, SupportedSigningAlgs: []string{oidc.RS256}, Now: func() time.Time { return b.now() }})
	return b, nil
}

func random() string {
	var bytes [32]byte
	if _, e := rand.Read(bytes[:]); e != nil {
		panic("entropy unavailable")
	}
	return base64.RawURLEncoding.EncodeToString(bytes[:])
}

func equal(a, b string) bool {
	return a != "" && b != "" && subtle.ConstantTimeCompare([]byte(a), []byte(b)) == 1
}
func (b *BFF) cookie(w http.ResponseWriter, name, value string, age int) {
	http.SetCookie(w, &http.Cookie{Name: name, Value: value, Path: b.config.BasePath, MaxAge: age, Secure: true, HttpOnly: true, SameSite: http.SameSiteLaxMode})
}
func cookie(r *http.Request, name string) string {
	var value string
	count := 0
	for _, c := range r.Cookies() {
		if c.Name == name {
			value = c.Value
			count++
		}
	}
	if count != 1 || len(value) != 43 {
		return ""
	}
	return value
}
func deny(w http.ResponseWriter, status int) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_, _ = io.WriteString(w, `{"error":"Authentication could not be completed."}`)
}
func (b *BFF) prune() {
	now := b.now()
	for k, t := range b.pending {
		if !now.Before(t.expires) {
			delete(b.pending, k)
		}
	}
	for k, s := range b.sessions {
		if !now.Before(s.expires) || !now.Before(s.lastRead.Add(IdleTTL)) {
			delete(b.sessions, k)
		}
	}
}

// Register receives the internal API path after the trusted proxy strips the
// configured base. Forwarded/Host headers never select callback destinations.
func (b *BFF) Register(mux *http.ServeMux) {
	mux.HandleFunc("/api/v1/auth/login", b.login)
	mux.HandleFunc("/api/v1/auth/callback", b.callback)
	mux.HandleFunc("/api/v1/auth/session", b.Session)
	mux.HandleFunc("/api/v1/auth/logout", b.logout)
}

func (b *BFF) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	b.controlsOnce.Do(func() {
		b.controls = httpapi.NewControls(httpapi.DefaultControlPolicy(b.config.PublicOrigin))
		b.controlled = b.controls.Wrap(http.HandlerFunc(b.serveHTTP))
	})
	b.controlled.ServeHTTP(w, r)
}
func (b *BFF) serveHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Referrer-Policy", "no-referrer")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	mux := http.NewServeMux()
	b.Register(mux)
	mux.ServeHTTP(w, r)
}

func (b *BFF) sameOrigin(r *http.Request) bool {
	return r.Header.Get("Origin") == b.config.PublicOrigin
}
func (b *BFF) login(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" {
		deny(w, 405)
		return
	}
	if !b.sameOrigin(r) || r.URL.RawQuery != "" || r.ContentLength > 0 {
		deny(w, 400)
		return
	}
	if _, err := b.config.policy(); err != nil {
		deny(w, 503)
		return
	}
	state, binding, nonce := random(), random(), random()
	t := transaction{digest.Hex(binding), digest.Hex(cookie(r, sessionCookie)), oauth2.GenerateVerifier(), nonce, b.now().Add(LoginTTL)}
	b.mu.Lock()
	b.prune()
	// A stale cookie (idle/absolute expiry, disable or process restart) is not
	// an authenticated session binding. Clear it before starting a fresh login.
	// A live binding still must survive unchanged through the callback.
	if _, live := b.sessions[t.oldSession]; !live {
		t.oldSession = digest.Hex("")
		b.cookie(w, sessionCookie, "", -1)
	}
	if len(b.pending) >= maxPending {
		b.mu.Unlock()
		deny(w, 503)
		return
	}
	// A new deliberate login replaces that browser's outstanding transaction.
	prior := digest.Hex(cookie(r, loginCookie))
	for key, value := range b.pending {
		if value.binding == prior {
			delete(b.pending, key)
		}
	}
	b.pending[digest.Hex(state)] = t
	b.mu.Unlock()
	b.cookie(w, loginCookie, binding, int(LoginTTL.Seconds()))
	location := b.oauth.AuthCodeURL(state, oauth2.S256ChallengeOption(t.verifier), oidc.Nonce(nonce), oauth2.SetAuthURLParam("prompt", "login"), oauth2.SetAuthURLParam("response_mode", "query"))
	http.Redirect(w, r, location, http.StatusSeeOther)
}

func (b *BFF) callback(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" || len(r.URL.RawQuery) > 8192 {
		deny(w, 400)
		return
	}
	q, err := url.ParseQuery(r.URL.RawQuery)
	if err != nil {
		deny(w, 400)
		return
	}
	for key, values := range q {
		if len(values) != 1 || !contains([]string{"state", "code", "iss", "session_state", "error", "error_description"}, key) {
			deny(w, 400)
			return
		}
	}
	state := q.Get("state")
	if len(state) != 43 {
		deny(w, 401)
		return
	}
	b.mu.Lock()
	b.prune()
	t, ok := b.pending[digest.Hex(state)]
	// A callback from another browser cannot destroy the legitimate transaction.
	if !ok || !equal(t.binding, digest.Hex(cookie(r, loginCookie))) {
		b.mu.Unlock()
		deny(w, 401)
		return
	}
	delete(b.pending, digest.Hex(state))
	b.mu.Unlock()
	b.cookie(w, loginCookie, "", -1)
	if q.Get("error") != "" || q.Get("code") == "" || q.Get("iss") != "" && q.Get("iss") != b.config.Issuer || !equal(t.oldSession, digest.Hex(cookie(r, sessionCookie))) {
		deny(w, 401)
		return
	}
	ctx, cancel := context.WithTimeout(oidc.ClientContext(r.Context(), b.client), 5*time.Second)
	defer cancel()
	token, err := b.oauth.Exchange(ctx, q.Get("code"), oauth2.VerifierOption(t.verifier))
	if err != nil {
		deny(w, 401)
		return
	}
	raw, _ := token.Extra("id_token").(string)
	s, err := b.verify(ctx, raw, t.nonce)
	if err != nil {
		deny(w, 401)
		return
	}
	b.mu.Lock()
	defer b.mu.Unlock()
	b.prune()
	// Serialise final subject/session comparison, rotation and duplicate commits.
	oldID := digest.Hex(cookie(r, sessionCookie))
	old, exists := b.sessions[oldID]
	if t.oldSession != digest.Hex("") && !exists {
		deny(w, 401)
		return
	}
	if exists && old.subject != s.subject {
		deny(w, 409)
		return
	}
	if len(b.sessions) >= maxSessions {
		deny(w, 503)
		return
	}
	delete(b.sessions, oldID)
	id := random()
	b.sessions[digest.Hex(id)] = s
	b.cookie(w, sessionCookie, id, int(s.expires.Sub(b.now()).Seconds()))
	http.Redirect(w, r, b.config.PublicOrigin+b.config.BasePath, http.StatusSeeOther)
}

func (b *BFF) verify(ctx context.Context, raw, nonce string) (session, error) {
	bad := errors.New("invalid identity")
	if len(raw) > 16384 {
		return session{}, bad
	}
	parts := strings.Split(raw, ".")
	if len(parts) != 3 {
		return session{}, bad
	}
	data, err := base64.RawURLEncoding.DecodeString(parts[0])
	if err != nil {
		return session{}, bad
	}
	var header struct {
		Alg string `json:"alg"`
		Kid string `json:"kid"`
	}
	if json.Unmarshal(data, &header) != nil || header.Alg != "RS256" || header.Kid == "" {
		return session{}, bad
	}
	policy, err := b.config.policy()
	if err != nil || contains(policy.RevokedSigningKeys, header.Kid) {
		return session{}, bad
	}
	id, err := b.verifier.Verify(ctx, raw)
	if err != nil {
		return session{}, bad
	}
	var claims struct {
		AMR []string `json:"amr"`
		NBf int64    `json:"nbf"`
		AZP string   `json:"azp"`
		IAT int64    `json:"iat"`
	}
	if id.Claims(&claims) != nil || id.Subject == "" || len(id.Subject) > 256 || !equal(id.Nonce, nonce) || claims.AZP != "" && claims.AZP != b.config.ClientID || len(id.Audience) > 1 && claims.AZP != b.config.ClientID {
		return session{}, bad
	}
	now := b.now()
	// Deliberately no grace window: exp exclusive, nbf/iat inclusive. The pinned
	// library's generic nbf leeway is tightened here for the application contract.
	if !now.Before(id.Expiry) || claims.NBf > now.Unix() || claims.IAT <= 0 || claims.IAT > now.Unix() {
		return session{}, bad
	}
	mfa := contains(claims.AMR, "otp") && contains(claims.AMR, "pwd")
	if contains(policy.PrivilegedSubjects, id.Subject) && !mfa {
		return session{}, bad
	}
	expires := now.Add(SessionTTL)
	if id.Expiry.Before(expires) {
		expires = id.Expiry
	}
	return session{subject: id.Subject, kid: header.Kid, csrf: random(), mfa: mfa, created: now, expires: expires, lastRead: now}, nil
}

type SessionView struct {
	Authority     string `json:"authority,omitempty"`
	Available     bool   `json:"available"`
	Authenticated bool   `json:"authenticated"`
	Subject       string `json:"subject,omitempty"`
	MFA           bool   `json:"mfa"`
	ExpiresAt     string `json:"expires_at,omitempty"`
	CSRF          string `json:"csrf,omitempty"`
	Challenge     string `json:"challenge,omitempty"`
	SignOutRef    string `json:"sign_out_ref,omitempty"`
}

func (b *BFF) current(r *http.Request) (session, bool, error) {
	p, err := b.config.policy()
	if err != nil {
		return session{}, false, err
	}
	id := digest.Hex(cookie(r, sessionCookie))
	b.mu.Lock()
	defer b.mu.Unlock()
	b.prune()
	s, ok := b.sessions[id]
	if ok && (contains(p.RevokedSigningKeys, s.kid) || contains(p.PrivilegedSubjects, s.subject) && !s.mfa) {
		delete(b.sessions, id)
		ok = false
	}
	if ok && b.AccountActive != nil {
		ctx, cancel := context.WithTimeout(r.Context(), 3*time.Second)
		active, err := b.AccountActive(ctx, Principal{issuer: b.config.Issuer, subject: s.subject, mfa: s.mfa, expires: s.expires})
		cancel()
		if err != nil {
			return session{}, false, errors.New("account authority unavailable")
		}
		if !active {
			delete(b.sessions, id)
			ok = false
		}
	}
	if ok {
		s.lastRead = b.now()
		b.sessions[id] = s
	}
	return s, ok, nil
}

func (b *BFF) Session(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Referrer-Policy", "no-referrer")
	if r.Method != "GET" || r.URL.RawQuery != "" {
		deny(w, 400)
		return
	}
	s, ok, err := b.current(r)
	if err != nil {
		deny(w, 503)
		return
	}
	v := SessionView{Available: true, Authenticated: ok}
	if ok {
		v.Subject = s.subject
		v.MFA = s.mfa
		v.ExpiresAt = s.expires.UTC().Format(time.RFC3339)
		v.CSRF = s.csrf
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(v)
}

func (b *BFF) logout(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" {
		deny(w, 405)
		return
	}
	if !b.sameOrigin(r) || r.URL.RawQuery != "" || r.ContentLength > 0 {
		deny(w, 403)
		return
	}
	s, ok, err := b.current(r)
	if err != nil {
		deny(w, 503)
		return
	}
	if !ok || !equal(s.csrf, r.Header.Get("X-CSRF-Token")) {
		deny(w, 403)
		return
	}
	b.mu.Lock()
	delete(b.sessions, digest.Hex(cookie(r, sessionCookie)))
	b.mu.Unlock()
	b.cookie(w, sessionCookie, "", -1)
	b.cookie(w, loginCookie, "", -1)
	w.WriteHeader(204)
}
