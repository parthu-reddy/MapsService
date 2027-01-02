package identity

import (
	"context"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"encoding/base64"
	"encoding/hex"
	"errors"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/url"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type JavaAdapterConfig struct {
	Identity               JavaClientConfig   `json:"identity"`
	PublicOrigin           string             `json:"public_origin"`
	BasePath               string             `json:"base_path"`
	GatewayPeerURI         string             `json:"gateway_peer_uri"`
	RelayDSNFile           string             `json:"relay_dsn_file"`
	RelayKeyringFile       string             `json:"relay_keyring_file,omitempty"`
	RelayKeyFile           string             `json:"relay_key_file,omitempty"`
	Capacity               int                `json:"capacity"`
	ReviewedMachineExports bool               `json:"reviewed_machine_exports,omitempty"`
	Listener               JavaListenerConfig `json:"listener"`
}

type JavaListenerConfig struct {
	CertificateFile string `json:"certificate_file"`
	KeyFile         string `json:"key_file"`
	ClientCAFile    string `json:"client_ca_file"`
}

func (c JavaAdapterConfig) ListenerTLS() (*tls.Config, error) {
	key, err := protectedFile(c.Listener.KeyFile, 16384)
	if err != nil {
		return nil, err
	}
	defer func() {
		for i := range key {
			key[i] = 0
		}
	}()
	cert, err := publicCertificateFile(c.Listener.CertificateFile)
	if err != nil || len(cert) > 65536 {
		return nil, access.ErrUnavailable
	}
	pair, err := tls.X509KeyPair(cert, key)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	ca, err := publicCertificateFile(c.Listener.ClientCAFile)
	if err != nil || len(ca) > 65536 {
		return nil, access.ErrUnavailable
	}
	roots := x509.NewCertPool()
	if !roots.AppendCertsFromPEM(ca) {
		return nil, access.ErrUnavailable
	}
	return &tls.Config{MinVersion: tls.VersionTLS12, Certificates: []tls.Certificate{pair}, ClientAuth: tls.RequireAndVerifyClientCert, ClientCAs: roots}, nil
}

type JavaAdapter struct {
	config                             JavaAdapterConfig
	client                             *JavaClient
	store                              RelayStore
	pool                               *pgxpool.Pool
	cookieName, loginCookieName        string
	intentCookieName, logoutCookieName string
	now                                func() time.Time
	admitted                           chan struct{}
	uploads                            chan struct{}
}

func LoadJavaConfig(path string) (JavaAdapterConfig, error) {
	var c JavaAdapterConfig
	file, err := os.Open(path)
	if err != nil {
		return c, access.ErrUnavailable
	}
	defer file.Close()
	data, err := io.ReadAll(io.LimitReader(file, 65537))
	if err != nil || len(data) > 65536 || httpapi.StrictObject(data, &c) != nil {
		return c, access.ErrUnavailable
	}
	return c, c.validate()
}

func (c JavaAdapterConfig) validate() error {
	origin, err := url.Parse(c.PublicOrigin)
	peer, pe := url.Parse(c.GatewayPeerURI)
	if err != nil || pe != nil || origin.Scheme != "https" || origin.Host == "" || origin.User != nil || origin.Path != "" || origin.RawQuery != "" || origin.Fragment != "" ||
		(c.BasePath != "/" && c.BasePath != "/maps-service/") || !peer.IsAbs() || peer.Fragment != "" || peer.RawQuery != "" || len(c.GatewayPeerURI) > 256 ||
		c.RelayDSNFile == "" || (c.RelayKeyFile == "") == (c.RelayKeyringFile == "") || c.Capacity < 1 || c.Capacity > 10000 {
		return access.ErrUnavailable
	}
	return nil
}

func verifiedRelayDatabaseHost(host string, transport *tls.Config) bool {
	if strings.HasPrefix(host, "/") || net.ParseIP(host).IsLoopback() {
		return true
	}
	return transport != nil && !transport.InsecureSkipVerify && transport.ServerName != ""
}

func parseRelayDatabaseConfig(data []byte) (*pgxpool.Config, error) {
	text := strings.TrimSpace(string(data))
	target, err := url.Parse(text)
	if err != nil || (target.Scheme != "postgres" && target.Scheme != "postgresql") || target.Host == "" || target.User == nil || target.User.Username() == "" || target.Path == "" || target.Path == "/" || target.Fragment != "" {
		return nil, access.ErrUnavailable
	}
	config, err := pgxpool.ParseConfig(text)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	return config, nil
}

func NewJavaAdapter(ctx context.Context, c JavaAdapterConfig) (*JavaAdapter, error) {
	ctx, cancel := context.WithTimeout(ctx, javaCallLimit)
	defer cancel()
	if err := c.validate(); err != nil {
		return nil, err
	}
	client, err := NewJavaClient(c.Identity)
	if err != nil {
		return nil, err
	}
	dsn, err := protectedFile(c.RelayDSNFile, 8192)
	if err != nil {
		client.Close()
		return nil, err
	}
	pc, err := parseRelayDatabaseConfig(dsn)
	for i := range dsn {
		dsn[i] = 0
	}
	if err != nil {
		client.Close()
		return nil, access.ErrUnavailable
	}
	// Network DB transport is authenticated TLS. Local Unix sockets/loopback may
	// use the host's protected boundary; arbitrary private network plaintext is refused.
	if !verifiedRelayDatabaseHost(pc.ConnConfig.Host, pc.ConnConfig.TLSConfig) {
		client.Close()
		return nil, access.ErrUnavailable
	}
	for _, fallback := range pc.ConnConfig.Fallbacks {
		if !verifiedRelayDatabaseHost(fallback.Host, fallback.TLSConfig) {
			client.Close()
			return nil, access.ErrUnavailable
		}
	}
	pc.MaxConns, pc.MinConns = 4, 0
	pc.ConnConfig.ConnectTimeout = 300 * time.Millisecond
	if pc.ConnConfig.RuntimeParams == nil {
		pc.ConnConfig.RuntimeParams = make(map[string]string)
	}
	pc.ConnConfig.RuntimeParams["statement_timeout"] = "500"
	pc.ConnConfig.RuntimeParams["lock_timeout"] = "250"
	pc.ConnConfig.RuntimeParams["role"] = "maps_relay"
	pc.AfterConnect = func(ctx context.Context, c *pgx.Conn) error {
		var primary bool
		if c.QueryRow(ctx, `SELECT NOT pg_catalog.pg_is_in_recovery()`).Scan(&primary) != nil || !primary {
			return access.ErrUnavailable
		}
		return nil
	}
	database.ProtectPool(pc)
	pool, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		client.Close()
		return nil, access.ErrUnavailable
	}
	if _, err = database.CheckSchema(ctx, pool); err != nil {
		client.Close()
		pool.Close()
		return nil, access.ErrUnavailable
	}
	var store *PostgresRelayStore
	if c.RelayKeyringFile != "" {
		store, err = NewPostgresRelayStoreWithKeyring(pool, c.RelayKeyringFile, c.Capacity)
	} else {
		store, err = NewPostgresRelayStore(pool, c.RelayKeyFile, c.Capacity)
	}
	if err != nil {
		client.Close()
		pool.Close()
		return nil, err
	}
	adapter := newJavaAdapter(c, client, store)
	adapter.pool = pool
	return adapter, nil
}

func newJavaAdapter(c JavaAdapterConfig, client *JavaClient, store RelayStore) *JavaAdapter {
	suffix := sha256.Sum256([]byte(c.BasePath))
	name := hex.EncodeToString(suffix[:4])
	return &JavaAdapter{config: c, client: client, store: store, cookieName: "__Host-maps-" + name,
		loginCookieName: "__Host-maps-login-" + name, intentCookieName: "__Host-maps-signout-" + name, logoutCookieName: "__Host-maps-logout-" + name, now: time.Now, admitted: make(chan struct{}, 64), uploads: make(chan struct{}, maxUploads)}
}
func (a *JavaAdapter) Close() {
	a.client.Close()
	if a.pool != nil {
		a.pool.Close()
	}
}

func (a *JavaAdapter) peer(r *http.Request) bool {
	return a.trustedPeer(r, false)
}

func (a *JavaAdapter) trustedPeer(r *http.Request, machine bool) bool {
	if r.TLS == nil || len(r.TLS.VerifiedChains) == 0 || len(r.TLS.PeerCertificates) == 0 {
		return false
	}
	leaf := r.TLS.PeerCertificates[0]
	now := a.now()
	if now.Before(leaf.NotBefore) || !now.Before(leaf.NotAfter) {
		return false
	}
	if !machine && len(r.Header.Values("Authorization")) != 0 {
		return false
	}
	for _, h := range []string{"X-User-Id", "X-User-Roles", "X-User-Phone", "X-Session-Id", "X-Identity-Signature", "X-Issued-At", "X-Forwarded-Client-Cert"} {
		if len(r.Header.Values(h)) != 0 {
			return false
		}
	}
	query, err := url.ParseQuery(r.URL.RawQuery)
	if err != nil {
		return false
	}
	for name := range query {
		switch strings.ToLower(name) {
		case "token", "access_token", "id_token", "credential", "authorization":
			return false
		}
	}
	for _, uri := range r.TLS.PeerCertificates[0].URIs {
		if uri.String() == a.config.GatewayPeerURI {
			return true
		}
	}
	return false
}

type javaRequestKey struct{}

// javaWrappedKey marks a request already admitted by a non-machine wrap.
type javaWrappedKey struct{}
type javaRequestState struct {
	once      sync.Once
	principal Principal
	relay     RelayState
	id        string
	err       error
}

// Wrap creates a fresh unexported context for every request. The same once-bound
// decision is reused by Resolve/CSRF; another request or retry gets its own check.
func (a *JavaAdapter) Wrap(next http.Handler) http.Handler {
	return a.wrap(next, false)
}

// WrapMachineExports keeps the same authenticated Gateway and request budget.
// Only the mounted machine operation may pass an Authorization header.
func (a *JavaAdapter) WrapMachineExports(next http.Handler) http.Handler {
	if !a.MachineExportsEnabled() {
		return http.NotFoundHandler()
	}
	return a.wrap(next, true)
}

func (a *JavaAdapter) wrap(next http.Handler, machine bool) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// Nested composition (heavy admission around a guarded domain) shares the
		// outer request's peer check, identity slot, deadline and single identity
		// decision. A machine wrap never nests: it requires its own peer rules.
		if !machine && r.Context().Value(javaWrappedKey{}) != nil {
			next.ServeHTTP(w, r)
			return
		}
		started := time.Now()
		parent := r.Context()
		ctx := javaContext(parent)
		if javaCorrelation(ctx) == "" {
			a.fail(w, access.ErrUnavailable)
			return
		}
		w.Header().Set("X-Request-ID", javaCorrelation(ctx))
		r = r.WithContext(ctx)
		observed := &javaResponse{ResponseWriter: w}
		w = observed
		operation := "domain"
		if strings.HasPrefix(r.URL.Path, "/api/v1/maps-session/") {
			switch strings.TrimPrefix(r.URL.Path, "/api/v1/maps-session/") {
			case "login", "session", "logout-proof", "logout-status":
				operation = "session"
			case "refresh":
				operation = "refresh"
			case "logout":
				operation = "logout"
			}
		}
		defer func() {
			cause := "completed"
			if observed.status >= 400 {
				cause = "refused"
			}
			if observed.status == 429 {
				cause = "overloaded"
			}
			if observed.status >= 500 {
				cause = "dependency_unavailable"
			}
			if errors.Is(r.Context().Err(), context.DeadlineExceeded) || parent.Err() != nil {
				cause = javaCause(r.Context().Err())
			}
			javaDiagnostic(r.Context(), operation, "request", cause, started)
		}()

		if !a.trustedPeer(r, machine) {
			deny(w, 403)
			return
		}
		select {
		case a.admitted <- struct{}{}:
		default:
			a.fail(w, access.ErrOverloaded)
			return
		}
		slot := &identitySlot{admitted: a.admitted, held: true}
		defer slot.release()
		// A bodyless request has javaOperationLimit from now. A request with a
		// body has it from the end of its upload, which progressBody bounds by
		// progress (uploadIdle, uploadFloor); uploadBackstop bounds a body never
		// read to its end. Only requests with a body get a read deadline: one on a
		// bodyless request can interrupt the server's disconnect watcher on a
		// reused HTTP/1 connection.
		upload := r.Body != nil && r.Body != http.NoBody
		limit := operationLimit(r.Context())
		first := limit
		if upload {
			first = uploadBackstop + limit
		}
		deadline, cancel := httpapi.NewMovingDeadline(r.Context(), first)
		defer cancel()
		state := &javaRequestState{}
		var marked context.Context = deadline
		if !machine {
			marked = context.WithValue(deadline, javaWrappedKey{}, true)
		}
		r = r.WithContext(context.WithValue(marked, javaRequestKey{}, state))
		if upload {
			body := &progressBody{ReadCloser: r.Body, adapter: a, response: observed, control: http.NewResponseController(w),
				deadline: deadline, slot: slot, limit: limit, ctx: r.Context()}
			_ = body.control.SetReadDeadline(time.Now().Add(uploadIdle))
			defer body.abandon()
			r.Body = body
		}
		next.ServeHTTP(w, r)
	})
}

// Guard binds a trusted in-process domain adapter to one current request
// decision. It does not grant a Maps role or replace domain transaction checks.
// Explicit construction is required; the identity-only binary admits no editor
// or data release merely because a browser has signed in.
func (a *JavaAdapter) Guard(next http.Handler) http.Handler {
	return a.GuardWithBodyAdmission(next, nil)
}

// GuardBody applies the domain's declared wire-size limit before identity
// resolution without consuming the body. Streamed and decoded limits remain in
// the authorized domain handler.
func (a *JavaAdapter) GuardBody(next http.Handler, limit int64) http.Handler {
	return a.GuardWithBodyAdmission(next, func(w http.ResponseWriter, r *http.Request) bool {
		if r.ContentLength > limit {
			httpapi.Fail(w, r, http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "The request body is unavailable.")
			return false
		}
		return true
	})
}

// GuardWithBodyAdmission lets a domain refuse a request from its headers
// before current identity resolution. The callback must not read the body, so
// unauthenticated clients cannot make the edge buffer bytes. It does not grant access.
func (a *JavaAdapter) GuardWithBodyAdmission(next http.Handler, admit func(http.ResponseWriter, *http.Request) bool) http.Handler {
	return a.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Add("Vary", "Origin")
		if origins := r.Header.Values("Origin"); len(origins) > 0 && (len(origins) != 1 || origins[0] != a.config.PublicOrigin) {
			deny(w, http.StatusForbidden)
			return
		}
		if admit != nil && !admit(w, r) {
			return
		}
		p, err := a.Resolve(r)
		if err != nil {
			a.fail(w, err)
			return
		}
		if p.subject == "" {
			a.fail(w, access.ErrUnauthenticated)
			return
		}
		if r.Method != "GET" && r.Method != "HEAD" && !a.AuthorizeMutation(r) {
			deny(w, 403)
			return
		}
		next.ServeHTTP(w, r)
	}))
}

func (a *JavaAdapter) requestState(r *http.Request) *javaRequestState {
	if state, ok := r.Context().Value(javaRequestKey{}).(*javaRequestState); ok {
		return state
	}
	return nil
}

func strictCookie(r *http.Request, name string) (string, error) {
	value, count := "", 0
	for _, line := range r.Header.Values("Cookie") {
		if len(line) > 16384 {
			return "", access.ErrUnauthenticated
		}
		for _, pair := range strings.Split(line, ";") {
			key, text, ok := strings.Cut(strings.TrimSpace(pair), "=")
			if strings.TrimSpace(key) == name {
				count++
				if !ok || strings.TrimSpace(key) != key {
					return "", access.ErrUnauthenticated
				}
				value = text
			}
		}
	}
	if count == 0 {
		return "", nil
	}
	decoded, err := base64.RawURLEncoding.DecodeString(value)
	if count != 1 || err != nil || len(decoded) != 32 || base64.RawURLEncoding.EncodeToString(decoded) != value {
		return "", access.ErrUnauthenticated
	}
	return value, nil
}

// Resolve returns this request's decision, taken once and reused by every caller.
// A decision lives at most decisionLimit; work that outlasts it renews through
// access.Current, which keeps the same relay, subject and session.
func (a *JavaAdapter) Resolve(r *http.Request) (Principal, error) {
	r = r.WithContext(javaContext(r.Context()))
	state := a.requestState(r)
	if state == nil {
		return Principal{}, access.ErrUnavailable
	}
	a.resolveOnce(r, state)
	return state.principal.latest(), state.err
}

func (a *JavaAdapter) resolveOnce(r *http.Request, state *javaRequestState) {
	state.once.Do(func() {
		started, stage := time.Now(), "cookie"
		defer func() { javaDiagnostic(r.Context(), "resolve", stage, javaCause(state.err), started) }()
		if !a.peer(r) {
			state.err = access.ErrUnauthenticated
			return
		}
		if a.signOutIntent(r) {
			state.err = access.ErrUnauthenticated
			return
		}
		cookie, err := strictCookie(r, a.cookieName)
		if err != nil {
			state.err = err
			return
		}
		if cookie == "" {
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), javaCallLimit)
		defer cancel()
		state.id = digest.Hex(cookie)
		current, principal, err := a.currentRelay(ctx, state.id, &stage)
		if err != nil {
			state.err = err
			return
		}
		stage = "actor_admission"
		operation, limit := identityQuota(r)
		actorHash := sha256.Sum256([]byte(a.config.Identity.Authority + "\x00" + principal.subject))
		retry, err := a.store.AdmitActor(ctx, hex.EncodeToString(actorHash[:]), operation, limit)
		if err != nil {
			state.err = access.ErrUnavailable
			return
		}
		if retry > 0 {
			state.err = &identityRateLimitError{retryAfterSeconds: retry}
			return
		}
		if !a.now().Before(principal.expires) {
			state.err = access.ErrUnavailable
			return
		}
		state.relay = current
		state.principal = a.renewable(principal, state.id, current.SessionID)
	})
}

// MachineExportsEnabled is consumed only by the explicitly synthetic area composition.
func (a *JavaAdapter) MachineExportsEnabled() bool { return a.config.ReviewedMachineExports }

// InitiatingRelay returns a server-held locator for an already resolved request.
func (a *JavaAdapter) InitiatingRelay(r *http.Request) string {
	if state := a.requestState(r); state != nil && state.principal.subject != "" {
		return state.id
	}
	return ""
}

// ResolveJobInitiator obtains a fresh decision for the stored browser session.
// The caller must independently admit the worker and bind this decision to the job.
func (a *JavaAdapter) ResolveJobInitiator(ctx context.Context, id string) (_ Principal, err error) {
	started, stage := time.Now(), "admission"
	defer func() { javaDiagnostic(ctx, "delegate", stage, javaCause(err), started) }()
	if !a.MachineExportsEnabled() {
		return Principal{}, access.ErrNotFound
	}
	ctx, cancel := context.WithTimeout(ctx, javaCallLimit)
	defer cancel()
	current, principal, err := a.currentRelay(ctx, id, &stage)
	if err != nil {
		return Principal{}, err
	}
	return a.renewable(principal, id, current.SessionID), nil
}

func (a *JavaAdapter) currentRelay(ctx context.Context, id string, stage *string) (RelayState, Principal, error) {
	relay, principal, renewed, err := a.checkRelay(ctx, id, stage)
	if renewed {
		// The page renewed its credential during this check. That is no failure of the
		// session, so the new credential is checked instead, once.
		relay, principal, _, err = a.checkRelay(ctx, id, stage)
	}
	return relay, principal, err
}

// checkRelay reports renewed when the record got another credential while Java
// decided about the one that was read.
func (a *JavaAdapter) checkRelay(ctx context.Context, id string, stage *string) (_ RelayState, _ Principal, renewed bool, _ error) {
	*stage = "relay_load"
	relay, ok, err := a.store.Load(ctx, id)
	if err != nil {
		return RelayState{}, Principal{}, false, access.ErrUnavailable
	}
	if !ok || relay.PendingLogout || !a.now().Before(relay.CredentialExpires) {
		return RelayState{}, Principal{}, false, access.ErrUnauthenticated
	}
	*stage = "current_authority"
	decision, err := a.client.validate(ctx, relay.Credential)
	if err != nil {
		return RelayState{}, Principal{}, false, err
	}
	// No relay lock or DB checkout was held while Java performed its checks.
	*stage = "relay_recheck"
	current, exists, err := a.store.Load(ctx, id)
	if err != nil {
		return RelayState{}, Principal{}, false, access.ErrUnavailable
	}
	if !exists || current.PendingLogout || current.Subject != relay.Subject || current.SessionID != relay.SessionID ||
		decision.subject != relay.Subject || decision.sessionID != relay.SessionID || !a.now().Before(current.CredentialExpires) {
		return RelayState{}, Principal{}, false, access.ErrUnauthenticated
	}
	// This decision covers only the credential that was sent. Fail closed.
	if current.Credential != relay.Credential {
		return RelayState{}, Principal{}, true, access.ErrUnavailable
	}
	if !decision.credentialExpiry.Equal(current.CredentialExpires) {
		return RelayState{}, Principal{}, false, access.ErrUnauthenticated
	}
	expires := decision.expires
	if current.CredentialExpires.Before(expires) {
		expires = current.CredentialExpires
	}
	if deadline, ok := ctx.Deadline(); ok && deadline.Before(expires) {
		expires = deadline
	}
	if !a.now().Before(expires) {
		return RelayState{}, Principal{}, false, access.ErrUnavailable
	}
	return current, Principal{issuer: a.config.Identity.Authority, subject: current.Subject, mfa: decision.mfa, expires: expires, pass: decision.pass}, false, nil
}

func (a *JavaAdapter) localMutation(r *http.Request, csrf string) bool {
	return a.peer(r) && len(r.Header.Values("Origin")) == 1 && r.Header.Get("Origin") == a.config.PublicOrigin &&
		len(r.Header.Values("X-CSRF-Token")) == 1 && equal(csrf, r.Header.Get("X-CSRF-Token"))
}
func (a *JavaAdapter) AuthorizeMutation(r *http.Request) bool {
	principal, err := a.Resolve(r)
	if err != nil || principal.subject == "" {
		return false
	}
	if _, err = access.Current(r.Context(), principal); err != nil {
		return false
	}
	return a.localMutation(r, a.requestState(r).relay.CSRF)
}

func (a *JavaAdapter) setCookie(w http.ResponseWriter, name, value string, age int) {
	http.SetCookie(w, &http.Cookie{Name: name, Value: value, Path: "/", Secure: true, HttpOnly: true,
		SameSite: http.SameSiteStrictMode, MaxAge: age})
}
func (a *JavaAdapter) fail(w http.ResponseWriter, err error) {
	code := 503
	if errors.Is(err, access.ErrUnauthenticated) {
		code = 401
	}
	if errors.Is(err, access.ErrOverloaded) {
		code = 429
		retry := 1
		var limit *identityRateLimitError
		if errors.As(err, &limit) {
			retry = limit.retryAfterSeconds
		}
		w.Header().Set("Retry-After", strconv.Itoa(retry))
	}
	reason := "AUTHORITY_UNAVAILABLE"
	if code == 401 {
		reason = "SIGN_IN_REQUIRED"
	}
	if code == 429 {
		reason = "ADMISSION_EXCEEDED"
	}
	httpapi.JSON(w, code, map[string]string{"code": reason})
}

// ServeHTTP only owns the frozen browser lifecycle namespace. It does not expose
// the Java credential in a browser body, header, URL or redirect.
func (a *JavaAdapter) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	a.Wrap(http.HandlerFunc(a.serveHTTP)).ServeHTTP(w, r)
}
func (a *JavaAdapter) serveHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Referrer-Policy", "no-referrer")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	if r.URL.RawQuery != "" || r.URL.RawPath != "" {
		deny(w, 400)
		return
	}
	switch r.URL.Path {
	case "/api/v1/maps-session/session":
		a.session(w, r)
	case "/api/v1/maps-session/login":
		a.login(w, r)
	case "/api/v1/maps-session/logout-proof":
		a.logoutProof(w, r)
	case "/api/v1/maps-session/logout":
		a.logout(w, r)
	case "/api/v1/maps-session/logout-status":
		a.logoutStatus(w, r)
	case "/api/v1/maps-session/refresh":
		a.refresh(w, r)
	default:
		deny(w, 404)
	}
}

func (a *JavaAdapter) session(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" {
		deny(w, 405)
		return
	}
	p, err := a.Resolve(r)
	if err != nil && !errors.Is(err, access.ErrUnauthenticated) {
		a.fail(w, err)
		return
	}
	view := SessionView{Available: true, Authenticated: p.subject != "", Authority: a.config.Identity.Authority}
	if view.Authenticated {
		state := a.requestState(r).relay
		// Report the strength of the current Java decision, not of the original login.
		view.Subject, view.MFA, view.ExpiresAt, view.CSRF = state.Subject, p.mfa, state.CredentialExpires.UTC().Format(time.RFC3339Nano), state.CSRF
		view.SignOutRef = signOutRef(state.SessionID)
	} else {
		// Status is passive: a delayed denial must not delete a cookie installed
		// by a newer login. Only explicit lifecycle transitions clear that cookie.
		nonce, err := strictCookie(r, a.loginCookieName)
		if err != nil || nonce == "" {
			nonce, err = wireRandom()
		}
		if err != nil {
			a.fail(w, err)
			return
		}
		a.setCookie(w, a.loginCookieName, nonce, int(loginValueLife.Seconds()))
		view.CSRF, view.Challenge = visitorCSRF(nonce), loginChallenge(nonce)
	}
	httpapi.JSON(w, 200, view)
}

const (
	// loginValueLife is how long a visitor may take to sign in on the app's page and come back.
	loginValueLife = 15 * time.Minute
	// renewalDue: a credential with more life left than this was renewed by another tab just now.
	renewalDue = 10 * time.Minute
	// refreshesPerMinute bounds one person's renewals, whatever number of pages is open.
	refreshesPerMinute = 6
	// signOutKept: how long a sign-out is repeated while identity cannot be reached.
	signOutKept = 24 * time.Hour
	// relayCleanupLimit bounds deleting a replaced record after the sign-in is done.
	relayCleanupLimit = 500 * time.Millisecond
)

// The one-time value stays in its HttpOnly cookie. The page gets two values made from
// it: the challenge that the app binds the pass to, and the token against forged
// requests. Neither leads back to the value, so a script cannot use up a pass elsewhere.
func loginChallenge(value string) string { return derived(value) }
func visitorCSRF(value string) string    { return derived("csrf\x00" + value) }
func derived(text string) string {
	sum := sha256.Sum256([]byte(text))
	return base64.RawURLEncoding.EncodeToString(sum[:])
}

func randomText(value string) bool {
	decoded, err := base64.RawURLEncoding.DecodeString(value)
	return err == nil && len(decoded) == 32 && base64.RawURLEncoding.EncodeToString(decoded) == value
}

// login signs this browser in with a pass that the app gave to its page. The session
// behind it belongs to the app: whatever fails or is replaced here, it is not ended.
func (a *JavaAdapter) login(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" {
		deny(w, 405)
		return
	}
	verifier, err := strictCookie(r, a.loginCookieName)
	if err != nil || verifier == "" || !a.localMutation(r, visitorCSRF(verifier)) {
		deny(w, 403)
		return
	}
	var input struct {
		Pass              string  `json:"pass"`
		PublisherPassword *string `json:"publisher_password,omitempty"`
	}
	if !httpapi.DecodeObject(w, r, &input) {
		return
	}
	if !randomText(input.Pass) {
		deny(w, 400)
		return
	}
	fields := map[string]any{"pass": input.Pass, "verifier": verifier}
	if input.PublisherPassword != nil {
		password := *input.PublisherPassword
		if len(password) < 16 || len(password) > 72 || strings.ContainsFunc(password, func(r rune) bool { return r < '!' || r > '~' }) {
			deny(w, 400)
			return
		}
		fields["publisher_password"] = password
	}
	started := time.Now()
	stop := func(stage string, cause error) {
		slog.Warn("maps login not completed", "operation", "java_login", "stage", stage,
			"request_id", w.Header().Get("X-Request-ID"), "elapsed_ms", time.Since(started).Milliseconds(), "cause", relayCause(cause))
		a.fail(w, cause)
	}
	credential, err := a.client.issue(r.Context(), fields)
	if err != nil {
		stop("issue", err)
		return
	}
	decision, err := a.client.validate(r.Context(), credential)
	if err != nil {
		stop("validate", err)
		return
	}
	value, ending, err := a.signingOut(r, decision.sessionID)
	if err != nil {
		stop("relay_load", err)
		return
	}
	if value != "" {
		a.finishSignOut(w, r, value, ending, credential)
		return
	}
	cookie, e1 := wireRandom()
	csrf, e2 := wireRandom()
	generation, e3 := wireRandom()
	if e1 != nil || e2 != nil || e3 != nil {
		stop("entropy", access.ErrUnavailable)
		return
	}
	state := RelayState{Generation: generation, Credential: credential, CredentialExpires: decision.credentialExpiry,
		Subject: decision.subject, SessionID: decision.sessionID, CSRF: csrf, Created: a.now()}
	// The person signed out while this session's record was out of reach. The pass is used to end it.
	wished := a.signOutWish(r) == signOutRef(decision.sessionID)
	state.PendingLogout = wished
	if err := a.store.Create(r.Context(), digest.Hex(cookie), state); err != nil {
		stop("relay_create", err)
		return
	}
	overtaken := a.dropReplaced(r, decision.sessionID)
	if wished {
		a.finishSignOut(w, r, cookie, state, credential)
		return
	}
	if overtaken {
		// Another tab signed out while this sign-in was under way.
		if err := a.store.Remove(r.Context(), digest.Hex(cookie), generation); err != nil {
			stop("relay_remove", err)
			return
		}
		httpapi.JSON(w, 409, map[string]string{"code": "SIGN_OUT_PENDING"})
		return
	}
	a.setSessionCookie(w, cookie, state)
	a.setCookie(w, a.loginCookieName, "", -1)
	a.setCookie(w, a.intentCookieName, "", -1)
	a.setCookie(w, a.logoutCookieName, "", -1)
	httpapi.JSON(w, 200, map[string]bool{"signed_in": true})
}

// signingOut finds the record with which this browser asked to end this very session,
// while identity has not confirmed it. Until then a pass must not undo the sign-out.
func (a *JavaAdapter) signingOut(r *http.Request, session string) (string, RelayState, error) {
	for _, name := range []string{a.cookieName, a.logoutCookieName} {
		value, err := strictCookie(r, name)
		if err != nil || value == "" {
			continue // a value that is no record of ours names no sign-out
		}
		state, ok, err := a.store.Load(r.Context(), digest.Hex(value))
		if err != nil {
			return "", RelayState{}, access.ErrUnavailable
		}
		if ok && state.PendingLogout && !state.UpstreamRevoked && state.SessionID == session {
			return value, state, nil
		}
	}
	return "", RelayState{}, nil
}

// finishSignOut asks identity once more to end the session that the person signed out of,
// with the credential of the pass that was just used. What fails is left to the reconciler.
func (a *JavaAdapter) finishSignOut(w http.ResponseWriter, r *http.Request, value string, state RelayState, credential string) {
	a.setCookie(w, a.cookieName, "", -1)
	a.setCookie(w, a.loginCookieName, "", -1)
	a.setCookie(w, a.logoutCookieName, value, int(signOutKept.Seconds()))
	if a.client.lifecycle(r.Context(), "logout", map[string]any{"credential": credential}) != nil {
		httpapi.JSON(w, 409, map[string]string{"code": "SIGN_OUT_PENDING"})
		return
	}
	_ = a.confirmLogout(r.Context(), digest.Hex(value), state)
	httpapi.JSON(w, 409, map[string]string{"code": "SIGNED_OUT"})
}

// dropReplaced deletes the record that this browser had. It never tells identity: that
// would end the app's session (D9). A record that is being signed out stays for the
// reconciler, and so does one whose sign-out did not arrive here. One that cannot be
// deleted now has no cookie any more and ends by itself. It reports whether the person
// signed out of the given session in the meantime.
func (a *JavaAdapter) dropReplaced(r *http.Request, session string) bool {
	value, err := strictCookie(r, a.cookieName)
	if err != nil || value == "" {
		return false
	}
	started, id := time.Now(), digest.Hex(value)
	ctx, cancel := context.WithTimeout(context.WithoutCancel(r.Context()), relayCleanupLimit)
	defer cancel()
	old, ok, err := a.store.Load(ctx, id)
	if err == nil && ok && !old.PendingLogout {
		if old.SessionID != session && a.signOutWish(r) == signOutRef(old.SessionID) {
			_, err = a.markSignedOut(ctx, id, old)
		} else {
			err = a.store.Remove(ctx, id, old.Generation)
		}
	}
	if err != nil {
		slog.Warn("maps replaced record kept until it ends", "operation", "java_login", "stage", "relay_remove",
			"elapsed_ms", time.Since(started).Milliseconds(), "cause", relayCause(err))
	}
	return ok && old.PendingLogout && !old.UpstreamRevoked && old.SessionID == session
}

// The cookie ends with the record it names.
func (a *JavaAdapter) setSessionCookie(w http.ResponseWriter, value string, state RelayState) {
	a.setCookie(w, a.cookieName, value, max(1, int(state.CredentialExpires.Sub(a.now()).Seconds())))
}

func relayCause(err error) string {
	switch {
	case errors.Is(err, context.DeadlineExceeded):
		return "deadline"
	case errors.Is(err, context.Canceled):
		return "cancelled"
	case errors.Is(err, access.ErrOverloaded):
		return "capacity"
	case errors.Is(err, access.ErrUnauthenticated):
		return "unauthenticated"
	case errors.Is(err, access.ErrUnavailable):
		return "unavailable"
	}
	return "other"
}

func (a *JavaAdapter) logoutProof(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" || len(r.Header.Values("Origin")) != 1 || r.Header.Get("Origin") != a.config.PublicOrigin || !httpapi.EmptyBody(r) {
		deny(w, 403)
		return
	}
	_, state, _, err := a.logoutRelay(r)
	if err != nil {
		a.fail(w, err)
		return
	}
	httpapi.JSON(w, 200, map[string]string{"csrf": state.CSRF})
}

// signOutWish is the mark that the page sets when the person signs out, and keeps until
// that is confirmed. It names the session, so that a later sign-in is not taken for it.
func (a *JavaAdapter) signOutWish(r *http.Request) string {
	for _, c := range r.Cookies() {
		if c.Name == a.intentCookieName {
			return c.Value
		}
	}
	return ""
}
func (a *JavaAdapter) signOutIntent(r *http.Request) bool { return a.signOutWish(r) != "" }

// signOutRef names a session to the page without telling its id.
func signOutRef(session string) string { return derived("signout\x00" + session) }

// logoutRelay finds the record that the person signed out of. An old mark must not end
// the session that somebody has started since, so a mark with a name decides which it is.
func (a *JavaAdapter) logoutRelay(r *http.Request) (string, RelayState, string, error) {
	wish := a.signOutWish(r)
	for _, name := range []string{a.cookieName, a.logoutCookieName} {
		value, err := strictCookie(r, name)
		if err != nil {
			return "", RelayState{}, "", err
		}
		if value == "" {
			continue
		}
		state, ok, err := a.store.Load(r.Context(), digest.Hex(value))
		if err != nil {
			return "", RelayState{}, "", access.ErrUnavailable
		}
		if ok && (len(wish) != len(signOutRef("")) || wish == signOutRef(state.SessionID)) {
			return digest.Hex(value), state, value, nil
		}
	}
	return "", RelayState{}, "", access.ErrUnauthenticated
}
func (a *JavaAdapter) confirmLogout(ctx context.Context, id string, state RelayState) (err error) {
	started := time.Now()
	defer func() { javaDiagnostic(ctx, "logout", "relay_confirm", javaCause(err), started) }()
	expected := state.Generation
	next, err := wireRandom()
	if err != nil {
		return err
	}
	state.Generation, state.UpstreamRevoked, state.Credential = next, true, ""
	ok, err := a.store.Replace(ctx, id, expected, state)
	if err != nil {
		return err
	}
	if !ok {
		return access.ErrConflict
	}
	return nil
}

func (a *JavaAdapter) logoutStatus(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" {
		deny(w, 405)
		return
	}
	_, state, _, err := a.logoutRelay(r)
	if err != nil {
		a.fail(w, err)
		return
	}
	httpapi.JSON(w, 200, map[string]bool{"local_invalidated": state.PendingLogout, "upstream_revoked": state.UpstreamRevoked})
}

// markSignedOut closes the record. A renewal at the same moment changes the record under
// it; that must not lose the sign-out, so it goes on with the record as it is now.
func (a *JavaAdapter) markSignedOut(ctx context.Context, id string, state RelayState) (RelayState, error) {
	for range 3 {
		if state.PendingLogout {
			return state, nil
		}
		next, err := wireRandom()
		if err != nil {
			return state, err
		}
		closed := state
		closed.Generation, closed.PendingLogout = next, true
		ok, err := a.store.Replace(ctx, id, state.Generation, closed)
		if err != nil {
			return state, access.ErrUnavailable
		}
		if ok {
			return closed, nil
		}
		if state, ok, err = a.store.Load(ctx, id); err != nil {
			return state, access.ErrUnavailable
		}
		if !ok {
			return state, access.ErrUnauthenticated
		}
	}
	return state, access.ErrUnavailable
}

func (a *JavaAdapter) logout(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" || !httpapi.EmptyBody(r) {
		deny(w, 405)
		return
	}
	id, state, value, err := a.logoutRelay(r)
	if err != nil {
		a.fail(w, err)
		return
	}
	if !a.localMutation(r, state.CSRF) {
		deny(w, 403)
		return
	}
	if state, err = a.markSignedOut(r.Context(), id, state); err != nil {
		a.fail(w, err)
		return
	}
	a.setCookie(w, a.cookieName, "", -1)
	a.setCookie(w, a.loginCookieName, "", -1)
	a.setCookie(w, a.logoutCookieName, value, int(signOutKept.Seconds()))
	confirmed := state.UpstreamRevoked
	if !confirmed {
		confirmed = a.client.lifecycle(r.Context(), "logout", map[string]any{"credential": state.Credential}) == nil
	}
	if confirmed && !state.UpstreamRevoked {
		a.confirmLogout(r.Context(), id, state)
	}
	httpapi.JSON(w, 200, map[string]bool{"local_invalidated": true, "upstream_revoked": confirmed})
}
func identityQuota(r *http.Request) (string, int) {
	p := strings.TrimPrefix(r.URL.Path, "/maps-service")
	switch p {
	case "/api/v1/maps-session/session":
		return "status", 360
	case "/api/v1/maps-session/refresh":
		return "refresh", refreshesPerMinute
	}
	if strings.Contains(p, "/export") {
		return "export", 60
	}
	if p == "/api/v1/resource-jobs" || strings.Contains(p, "/resource-jobs/") {
		return "job", 60
	}
	if r.Method == "GET" || r.Method == "HEAD" {
		return "read", 2400
	}
	return "write", 60
}

// refresh moves the end of this browser's record: a new credential for the same
// session, and with it the time the row is kept and the age of the cookie.
func (a *JavaAdapter) refresh(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" || !httpapi.EmptyBody(r) {
		deny(w, 405)
		return
	}
	value, err := strictCookie(r, a.cookieName)
	if err != nil || value == "" || a.signOutIntent(r) {
		a.fail(w, access.ErrUnauthenticated)
		return
	}
	id := digest.Hex(value)
	current, ok, err := a.store.Load(r.Context(), id)
	if err != nil {
		a.fail(w, access.ErrUnavailable)
		return
	}
	if !ok || current.PendingLogout || !a.now().Before(current.CredentialExpires) {
		a.fail(w, access.ErrUnauthenticated)
		return
	}
	if !a.localMutation(r, current.CSRF) {
		deny(w, 403)
		return
	}
	renewed := func(state RelayState) {
		a.setSessionCookie(w, value, state)
		httpapi.JSON(w, 200, map[string]bool{"refreshed": true})
	}
	if current.CredentialExpires.Sub(a.now()) > renewalDue {
		renewed(current)
		return
	}
	actor := sha256.Sum256([]byte(a.config.Identity.Authority + "\x00" + current.Subject))
	retry, err := a.store.AdmitActor(r.Context(), hex.EncodeToString(actor[:]), "refresh", refreshesPerMinute)
	if err != nil {
		a.fail(w, err)
		return
	}
	if retry > 0 {
		a.fail(w, &identityRateLimitError{retryAfterSeconds: retry})
		return
	}
	credential, err := a.client.credentialOperation(r.Context(), "refresh", map[string]any{"credential": current.Credential})
	if err != nil {
		a.fail(w, err)
		return
	}
	decision, err := a.client.validate(r.Context(), credential)
	if err != nil {
		a.fail(w, err)
		return
	}
	if decision.subject != current.Subject || decision.sessionID != current.SessionID {
		a.fail(w, access.ErrUnauthenticated)
		return
	}
	next := current
	next.Credential, next.CredentialExpires = credential, decision.credentialExpiry
	if next.Generation, err = wireRandom(); err != nil {
		a.fail(w, err)
		return
	}
	ok, err = a.store.Replace(r.Context(), id, current.Generation, next)
	if err != nil {
		a.fail(w, access.ErrUnavailable)
		return
	}
	if ok {
		renewed(next)
		return
	}
	// Another tab was faster, or the person signed out. The record says which.
	latest, exists, err := a.store.Load(r.Context(), id)
	switch {
	case err != nil:
		a.fail(w, access.ErrUnavailable)
	case !exists || latest.PendingLogout:
		a.fail(w, access.ErrUnauthenticated)
	case latest.Credential == current.Credential || latest.Subject != current.Subject || latest.SessionID != current.SessionID:
		a.fail(w, access.ErrUnavailable)
	default:
		renewed(latest)
	}
}

// RunReconciler retries only session-specific pending logout, never domain writes.
// Database leases bound replica amplification; a restart cannot make a pending relay active.
// HeavyLimiter is the heavy-operation admission budget shared by every edge
// replica through the relay database. It satisfies mapadmission.Limiter.
func (a *JavaAdapter) HeavyLimiter() HeavyLimiter { return HeavyLimiter{a.store} }

type HeavyLimiter struct{ store RelayStore }

func (l HeavyLimiter) Admit(ctx context.Context, bucket string, limit int) (int, error) {
	return l.store.AdmitHeavy(ctx, bucket, limit)
}

func (a *JavaAdapter) RunReconciler(ctx context.Context) {
	ticker := time.NewTicker(5 * time.Second)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			work, cancel := context.WithTimeout(ctx, 9*time.Second)
			a.reconcile(work)
			cancel()
		}
	}
}

// One bounded leased batch; exposed only to the owned ticker and package tests.
func (a *JavaAdapter) reconcile(ctx context.Context) {
	ctx = javaContext(ctx)
	started := time.Now()
	pending, err := a.store.Pending(ctx, 4)
	javaDiagnostic(ctx, "reconcile", "pending_select", javaCause(err), started)
	if err != nil {
		return
	}
	for id, state := range pending {
		started := time.Now()
		err := a.client.lifecycle(ctx, "logout", map[string]any{"credential": state.Credential})
		javaDiagnostic(ctx, "reconcile", "reconcile_logout", javaCause(err), started)
		if err == nil {
			_ = a.confirmLogout(ctx, id, state)
		}
	}
}

type javaResponse struct {
	http.ResponseWriter
	status  int
	claimed bool
}

// claim lets the edge answer for the domain (an upload it refused). It applies
// only before the domain wrote a status; the domain's later writes are dropped.
func (w *javaResponse) claim(write func(http.ResponseWriter)) {
	if w.status != 0 || w.claimed {
		return
	}
	write(w)
	w.claimed = true
}

func (w *javaResponse) Unwrap() http.ResponseWriter { return w.ResponseWriter }
func (w *javaResponse) WriteHeader(status int) {
	if status >= 100 && status < 200 {
		w.ResponseWriter.WriteHeader(status)
		return
	}
	if w.status == 0 {
		w.status = status
		w.ResponseWriter.WriteHeader(status)
	}
}
func (w *javaResponse) Write(data []byte) (int, error) {
	if w.claimed {
		return len(data), nil
	}
	if w.status == 0 {
		w.WriteHeader(200)
	}
	return w.ResponseWriter.Write(data)
}
func (w *javaResponse) Flush() {
	if w.status == 0 {
		w.WriteHeader(200)
	}
	_ = http.NewResponseController(w.ResponseWriter).Flush()
}
