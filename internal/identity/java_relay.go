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
			case "otp":
				operation = "otp"
			case "login", "session", "logout-proof", "logout-status":
				operation = "session"
			case "refresh":
				operation = "refresh"
			case "activity":
				operation = "resolve"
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
	*stage = "relay_load"
	relay, ok, err := a.store.Load(ctx, id)
	if err != nil {
		return RelayState{}, Principal{}, access.ErrUnavailable
	}
	if !ok || relay.PendingLogout || !a.now().Before(relay.Expires) || !a.now().Before(relay.LastActivity.Add(5*time.Minute)) {
		return RelayState{}, Principal{}, access.ErrUnauthenticated
	}
	*stage = "current_authority"
	decision, err := a.client.validate(ctx, relay.Credential)
	if err != nil {
		return RelayState{}, Principal{}, err
	}
	// No relay lock or DB checkout was held while Java performed its checks.
	*stage = "relay_recheck"
	current, exists, err := a.store.Load(ctx, id)
	if err != nil {
		return RelayState{}, Principal{}, access.ErrUnavailable
	}
	if !exists || current.PendingLogout || current.Subject != relay.Subject || current.SessionID != relay.SessionID ||
		decision.subject != relay.Subject || decision.sessionID != relay.SessionID || !a.now().Before(current.Expires) || !a.now().Before(current.LastActivity.Add(5*time.Minute)) {
		return RelayState{}, Principal{}, access.ErrUnauthenticated
	}
	// Activity moves only the idle clock and generation, so this decision still
	// covers the current credential. A concurrent credential refresh invalidates
	// this snapshot, not the browser session: fail closed here and let a fresh
	// check recover.
	if current.Credential != relay.Credential {
		return RelayState{}, Principal{}, access.ErrUnavailable
	}
	if !decision.credentialExpiry.Equal(current.CredentialExpires) {
		return RelayState{}, Principal{}, access.ErrUnauthenticated
	}
	expires := decision.expires
	for _, limit := range []time.Time{current.Expires, current.LastActivity.Add(5 * time.Minute)} {
		if limit.Before(expires) {
			expires = limit
		}
	}
	if deadline, ok := ctx.Deadline(); ok && deadline.Before(expires) {
		expires = deadline
	}
	if !a.now().Before(expires) {
		return RelayState{}, Principal{}, access.ErrUnavailable
	}
	return current, Principal{issuer: a.config.Identity.Authority, subject: current.Subject, mfa: decision.mfa, expires: expires, pass: decision.pass}, nil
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
	var limit *SessionLimitError
	if errors.As(err, &limit) {
		httpapi.JSON(w, 409, map[string]any{"code": "SESSION_LIMIT", "sessions": limit.Sessions})
		return
	}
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
	if errors.Is(err, errSessionChoiceUnavailable) {
		code, reason = 404, "SESSION_CHOICE_UNAVAILABLE"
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
	case "/api/v1/maps-session/otp", "/api/v1/maps-session/login":
		a.login(w, r)
	case "/api/v1/maps-session/logout-proof":
		a.logoutProof(w, r)
	case "/api/v1/maps-session/logout":
		a.logout(w, r)
	case "/api/v1/maps-session/logout-status":
		a.logoutStatus(w, r)
	case "/api/v1/maps-session/refresh":
		a.refresh(w, r)
	case "/api/v1/maps-session/activity":
		a.activity(w, r)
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
		expiry := state.Expires
		if state.CredentialExpires.Before(expiry) {
			expiry = state.CredentialExpires
		}
		if idle := state.LastActivity.Add(5 * time.Minute); idle.Before(expiry) {
			expiry = idle
		}
		// Report the strength of the current Java decision, not of the original login.
		view.Subject, view.MFA, view.ExpiresAt, view.CSRF = state.Subject, p.mfa, expiry.UTC().Format(time.RFC3339Nano), state.CSRF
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
		a.setCookie(w, a.loginCookieName, nonce, 300)
		view.CSRF = nonce
	}
	httpapi.JSON(w, 200, view)
}

func (a *JavaAdapter) login(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" {
		deny(w, 405)
		return
	}
	nonce, err := strictCookie(r, a.loginCookieName)
	if err != nil || nonce == "" || !a.localMutation(r, nonce) {
		deny(w, 403)
		return
	}
	var input struct {
		Phone             string  `json:"phone_number"`
		OTP               string  `json:"otp,omitempty"`
		Device            string  `json:"device_info,omitempty"`
		OS                string  `json:"os,omitempty"`
		Browser           string  `json:"browser,omitempty"`
		Replace           string  `json:"replace_session_id,omitempty"`
		PublisherPassword *string `json:"publisher_password,omitempty"`
	}
	if !httpapi.DecodeObject(w, r, &input) {
		return
	}
	if len(input.Phone) != 10 || strings.Trim(input.Phone, "0123456789") != "" {
		deny(w, 400)
		return
	}
	if r.URL.Path == "/api/v1/maps-session/otp" {
		if input.OTP != "" || input.Replace != "" || input.Device != "" || input.OS != "" || input.Browser != "" || input.PublisherPassword != nil {
			deny(w, 400)
			return
		}
		if err := a.client.lifecycle(r.Context(), "otp", map[string]any{"phone_number": input.Phone}); err != nil {
			a.fail(w, err)
			return
		}
		httpapi.JSON(w, 200, map[string]bool{"sent": true})
		return
	}
	if len(input.OTP) != 6 || strings.Trim(input.OTP, "0123456789") != "" || len(input.Device) > 200 || len(input.OS) > 80 || len(input.Browser) > 80 ||
		(input.Replace != "" && !canonicalUUID.MatchString(input.Replace)) {
		deny(w, 400)
		return
	}
	oldCookie, err := strictCookie(r, a.cookieName)
	if err != nil {
		deny(w, 409)
		return
	}
	fields := map[string]any{"phone_number": input.Phone, "otp": input.OTP, "device_info": input.Device, "os": input.OS, "browser": input.Browser}
	if input.Replace != "" {
		fields["replace_session_id"] = input.Replace
	}
	if input.PublisherPassword != nil {
		password := *input.PublisherPassword
		if len(password) < 16 || len(password) > 72 || strings.ContainsFunc(password, func(r rune) bool { return r < '!' || r > '~' }) {
			deny(w, 400)
			return
		}
		fields["publisher_password"] = password
	}
	started := time.Now()
	credential, err := a.client.issue(r.Context(), fields)
	if err != nil {
		a.fail(w, err)
		return
	}
	// From here the OTP is spent and Java holds a live person session. Every exit
	// that does not deliver a cookie must also release that session.
	decision, err := a.client.validate(r.Context(), credential)
	if err != nil {
		a.abandonLogin(w, r, started, "validate", credential, err)
		a.fail(w, err)
		return
	}
	cookie, e1 := wireRandom()
	csrf, e2 := wireRandom()
	generation, e3 := wireRandom()
	if e1 != nil || e2 != nil || e3 != nil {
		a.abandonLogin(w, r, started, "entropy", credential, access.ErrUnavailable)
		a.fail(w, access.ErrUnavailable)
		return
	}
	now := a.now()
	expiry := now.Add(15 * time.Minute)
	if decision.credentialExpiry.Before(expiry) {
		expiry = decision.credentialExpiry
	}
	state := RelayState{Generation: generation, Credential: credential, CredentialExpires: decision.credentialExpiry,
		Subject: decision.subject, SessionID: decision.sessionID, CSRF: csrf, Created: now, Expires: expiry, LastActivity: now}
	if err := a.store.Create(r.Context(), digest.Hex(cookie), state); err != nil {
		a.abandonLogin(w, r, started, "relay_create", credential, err)
		a.fail(w, err)
		return
	}
	// The replaced relay is retired only once the new one exists, so a failed login
	// leaves the browser's current session exactly as it was.
	if err := a.retireReplacedRelay(r.Context(), oldCookie); err != nil {
		cleanup, cancel := context.WithTimeout(context.WithoutCancel(r.Context()), javaAbandonLimit)
		_ = a.store.Remove(cleanup, digest.Hex(cookie), generation)
		cancel()
		a.abandonLogin(w, r, started, "retire_replaced_relay", credential, err)
		a.fail(w, access.ErrUnavailable)
		return
	}
	a.setCookie(w, a.cookieName, cookie, int(expiry.Sub(now).Seconds()))
	a.setCookie(w, a.loginCookieName, "", -1)
	a.setCookie(w, a.intentCookieName, "", -1)
	a.setCookie(w, a.logoutCookieName, "", -1)
	httpapi.JSON(w, 200, map[string]bool{"signed_in": true})
}

const (
	// javaAbandonLimit bounds releasing an issued session after a failed login.
	javaAbandonLimit = 500 * time.Millisecond
	// abandonedRelayIdentity fills the required fields of a revoke-only row, whose
	// subject may be unknown when Java could not validate the credential.
	abandonedRelayIdentity = "00000000-0000-4000-8000-000000000000"
)

// retireReplacedRelay queues the old relay for revoke. Activity in another tab can
// win the compare-and-swap, so one lost race reloads rather than failing the login.
func (a *JavaAdapter) retireReplacedRelay(ctx context.Context, cookie string) error {
	if cookie == "" {
		return nil
	}
	id := digest.Hex(cookie)
	for attempt := 0; attempt < 2; attempt++ {
		old, exists, err := a.store.Load(ctx, id)
		if err != nil {
			return err
		}
		if !exists || old.PendingLogout {
			return nil
		}
		expected := old.Generation
		if old.Generation, err = wireRandom(); err != nil {
			return err
		}
		old.PendingLogout = true
		ok, err := a.store.Replace(ctx, id, expected, old)
		if err != nil {
			return err
		}
		if ok {
			return nil
		}
	}
	return access.ErrUnavailable
}

// abandonLogin releases a Java session whose cookie will never be delivered, which
// would otherwise hold one of the person's session slots until it expires. The
// request deadline may already be spent, so this has its own short budget.
func (a *JavaAdapter) abandonLogin(w http.ResponseWriter, r *http.Request, started time.Time, stage, credential string, cause error) {
	ctx, cancel := context.WithTimeout(context.WithoutCancel(r.Context()), javaAbandonLimit)
	defer cancel()
	outcome := "revoked"
	if a.client.lifecycle(ctx, "logout", map[string]any{"credential": credential}) != nil {
		outcome = "revoke_queued"
		if a.queueRevoke(ctx, credential) != nil {
			outcome = "revoke_lost"
		}
	}
	slog.Warn("maps login abandoned", "operation", "java_login", "stage", stage, "outcome", outcome,
		"request_id", w.Header().Get("X-Request-ID"), "elapsed_ms", time.Since(started).Milliseconds(), "cause", relayCause(cause))
}

// queueRevoke stores a pending row for RunReconciler. Its key is random and no
// cookie names it, so it can never authenticate a browser.
func (a *JavaAdapter) queueRevoke(ctx context.Context, credential string) error {
	key, e1 := wireRandom()
	generation, e2 := wireRandom()
	csrf, e3 := wireRandom()
	if e1 != nil || e2 != nil || e3 != nil {
		return access.ErrUnavailable
	}
	now := a.now()
	expiry := now.Add(15 * time.Minute)
	return a.store.Create(ctx, digest.Hex(key), RelayState{Generation: generation, Credential: credential, CredentialExpires: expiry,
		Subject: abandonedRelayIdentity, SessionID: abandonedRelayIdentity, CSRF: csrf, Created: now, Expires: expiry, LastActivity: now, PendingLogout: true})
}

func relayCause(err error) string {
	var limit *SessionLimitError
	switch {
	case errors.Is(err, context.DeadlineExceeded):
		return "deadline"
	case errors.Is(err, context.Canceled):
		return "cancelled"
	case errors.Is(err, access.ErrOverloaded):
		return "capacity"
	case errors.As(err, &limit):
		return "session_limit"
	case errors.Is(err, access.ErrUnauthenticated):
		return "unauthenticated"
	case errors.Is(err, access.ErrUnavailable):
		return "unavailable"
	}
	return "other"
}

func (a *JavaAdapter) localRelay(r *http.Request) (string, RelayState, error) {
	value, err := strictCookie(r, a.cookieName)
	if err != nil || value == "" {
		return "", RelayState{}, access.ErrUnauthenticated
	}
	id := digest.Hex(value)
	state, ok, err := a.store.Load(r.Context(), id)
	if err != nil {
		return "", RelayState{}, access.ErrUnavailable
	}
	if !ok {
		return "", RelayState{}, access.ErrUnauthenticated
	}
	return id, state, nil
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
func (a *JavaAdapter) signOutIntent(r *http.Request) bool {
	for _, c := range r.Cookies() {
		if c.Name == a.intentCookieName && c.Value == "1" {
			return true
		}
	}
	return false
}
func (a *JavaAdapter) logoutRelay(r *http.Request) (string, RelayState, string, error) {
	value, err := strictCookie(r, a.cookieName)
	if err != nil {
		return "", RelayState{}, "", err
	}
	if value == "" {
		value, err = strictCookie(r, a.logoutCookieName)
	}
	if err != nil || value == "" {
		return "", RelayState{}, "", access.ErrUnauthenticated
	}
	state, ok, err := a.store.Load(r.Context(), digest.Hex(value))
	if err != nil {
		return "", RelayState{}, "", access.ErrUnavailable
	}
	if !ok {
		return "", RelayState{}, "", access.ErrUnauthenticated
	}
	return digest.Hex(value), state, value, nil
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
	if !state.PendingLogout {
		next, err := wireRandom()
		if err != nil {
			a.fail(w, err)
			return
		}
		old := state.Generation
		state.Generation = next
		state.PendingLogout = true
		ok, err := a.store.Replace(r.Context(), id, old, state)
		if err != nil || !ok {
			a.fail(w, access.ErrUnavailable)
			return
		}
	}
	a.setCookie(w, a.cookieName, "", -1)
	a.setCookie(w, a.loginCookieName, "", -1)
	a.setCookie(w, a.logoutCookieName, value, 3600)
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
	case "/api/v1/maps-session/activity":
		return "activity", 12
	case "/api/v1/maps-session/refresh":
		return "refresh", 6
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

func (a *JavaAdapter) refresh(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" || !httpapi.EmptyBody(r) {
		deny(w, 405)
		return
	}
	id, current, err := a.localRelay(r)
	if err != nil {
		a.fail(w, err)
		return
	}
	if current.PendingLogout || !a.now().Before(current.Expires) || !a.now().Before(current.LastActivity.Add(5*time.Minute)) {
		a.fail(w, access.ErrUnauthenticated)
		return
	}
	if !a.localMutation(r, current.CSRF) {
		deny(w, 403)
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
	actor := sha256.Sum256([]byte(a.config.Identity.Authority + "\x00" + current.Subject))
	retry, err := a.store.AdmitActor(r.Context(), hex.EncodeToString(actor[:]), "refresh", 6)
	if err != nil {
		a.fail(w, err)
		return
	}
	if retry > 0 {
		a.fail(w, &identityRateLimitError{retryAfterSeconds: retry})
		return
	}
	next := current
	next.Credential = credential
	next.CredentialExpires = decision.credentialExpiry
	next.Generation, err = wireRandom()
	if err != nil {
		a.fail(w, err)
		return
	}
	// Refresh changes credentials/generation only; it cannot extend absolute or idle clocks.
	ok, err := a.store.Replace(r.Context(), id, current.Generation, next)
	if err != nil || !ok {
		a.fail(w, access.ErrUnavailable)
		return
	}
	httpapi.JSON(w, 200, map[string]bool{"refreshed": true})
}
func (a *JavaAdapter) activity(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" || !httpapi.EmptyBody(r) {
		deny(w, 405)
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
	current := a.requestState(r)
	if !a.localMutation(r, current.relay.CSRF) {
		deny(w, 403)
		return
	}
	// Another tab's activity can win the compare-and-swap. That is not a failure of
	// this session, so one lost race reloads and applies this activity to the winner.
	started := time.Now()
	next, id, cause := current.relay, current.id, error(access.ErrUnavailable)
	for attempt := 0; attempt < 2; attempt++ {
		expected := next.Generation
		next.LastActivity = a.now()
		if next.Generation, err = wireRandom(); err != nil {
			cause = err
			break
		}
		ok, err := a.store.Replace(r.Context(), id, expected, next)
		if err != nil {
			cause = err
			break
		}
		if ok {
			httpapi.JSON(w, 200, map[string]bool{"active": true})
			return
		}
		latest, exists, err := a.store.Load(r.Context(), id)
		if err != nil {
			cause = err
			break
		}
		if !exists || latest.PendingLogout || latest.Credential != current.relay.Credential {
			a.fail(w, access.ErrUnauthenticated)
			return
		}
		next = latest
	}
	slog.Warn("maps activity not recorded", "operation", "java_activity", "stage", "relay_replace",
		"request_id", w.Header().Get("X-Request-ID"), "elapsed_ms", time.Since(started).Milliseconds(), "cause", relayCause(cause))
	a.fail(w, access.ErrUnavailable)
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
