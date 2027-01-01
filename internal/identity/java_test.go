package identity

import (
	"context"
	"crypto/aes"
	"crypto/cipher"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/json"
	"encoding/pem"
	"errors"
	"io"
	"math/big"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/hop"
)

type javaFixture struct {
	client      *JavaClient
	server      *httptest.Server
	gateway     *x509.Certificate
	exp         time.Time
	calls       atomic.Int32
	mutate      func(map[string]any)
	handle      func(http.ResponseWriter, *http.Request, map[string]any) bool
	held        chan struct{}
	release     chan struct{}
	unavailable atomic.Bool
}

func javaTLS(t *testing.T) (*javaFixture, JavaClientConfig) {
	t.Helper()
	dir := t.TempDir()
	caKey, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	caTemplate := &x509.Certificate{SerialNumber: big.NewInt(1), Subject: pkix.Name{CommonName: "owned fixture CA"},
		NotBefore: time.Now().Add(-time.Hour), NotAfter: time.Now().Add(time.Hour), IsCA: true, BasicConstraintsValid: true, KeyUsage: x509.KeyUsageCertSign | x509.KeyUsageDigitalSignature}
	der, err := x509.CreateCertificate(rand.Reader, caTemplate, caTemplate, &caKey.PublicKey, caKey)
	if err != nil {
		t.Fatal(err)
	}
	ca, _ := x509.ParseCertificate(der)
	if err = os.WriteFile(filepath.Join(dir, "ca.pem"), pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der}), 0600); err != nil {
		t.Fatal(err)
	}
	makeLeaf := func(name string, serial int64, usage x509.ExtKeyUsage, uri string) (tls.Certificate, *x509.Certificate) {
		key, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
		template := &x509.Certificate{SerialNumber: big.NewInt(serial), Subject: pkix.Name{CommonName: name}, NotBefore: time.Now().Add(-time.Hour), NotAfter: time.Now().Add(time.Hour),
			KeyUsage: x509.KeyUsageDigitalSignature, ExtKeyUsage: []x509.ExtKeyUsage{usage}, DNSNames: []string{"localhost"}, IPAddresses: []net.IP{net.ParseIP("127.0.0.1")}}
		if uri != "" {
			u, _ := url.Parse(uri)
			template.URIs = []*url.URL{u}
		}
		leaf, err := x509.CreateCertificate(rand.Reader, template, ca, &key.PublicKey, caKey)
		if err != nil {
			t.Fatal(err)
		}
		private, _ := x509.MarshalPKCS8PrivateKey(key)
		certPEM := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: leaf})
		keyPEM := pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: private})
		if os.WriteFile(filepath.Join(dir, name+".pem"), certPEM, 0600) != nil || os.WriteFile(filepath.Join(dir, name+"-key.pem"), keyPEM, 0600) != nil {
			t.Fatal("fixture TLS files")
		}
		pair, err := tls.X509KeyPair(certPEM, keyPEM)
		if err != nil {
			t.Fatal(err)
		}
		parsed, _ := x509.ParseCertificate(leaf)
		return pair, parsed
	}
	serverCert, _ := makeLeaf("server", 2, x509.ExtKeyUsageServerAuth, "")
	_, gateway := makeLeaf("client", 3, x509.ExtKeyUsageClientAuth, "spiffe://gateway/maps")
	f := &javaFixture{gateway: gateway, exp: time.Now().UTC().Truncate(time.Second).Add(14 * time.Minute)}
	f.server = httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		f.calls.Add(1)
		if len(r.TLS.VerifiedChains) == 0 {
			t.Error("missing actual client TLS authority")
		}
		w.Header().Set("Content-Type", "application/json")
		if f.unavailable.Load() {
			w.WriteHeader(503)
			_, _ = w.Write([]byte(`{"version":1,"active":false,"code":"UNAVAILABLE"}`))
			return
		}
		if r.URL.Path == "/internal/maps/v1/ready" && r.Method == http.MethodGet {
			if r.ContentLength != 0 || r.Header.Get("Authorization") != "" || r.Header.Get("Cookie") != "" {
				t.Error("readiness probe sent a body or credential")
			}
			_, _ = w.Write([]byte(`{"version":1,"ready":true}`))
			return
		}
		var request map[string]any
		if json.NewDecoder(r.Body).Decode(&request) != nil {
			w.WriteHeader(400)
			return
		}
		if f.handle != nil && f.handle(w, r, request) {
			return
		}
		if r.URL.Path == "/internal/maps/v1/logout" || r.URL.Path == "/internal/maps/v1/otp" {
			_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "nonce": request["nonce"], "completed": true})
			return
		}
		if request["credential"] == "held" && f.held != nil {
			select {
			case f.held <- struct{}{}:
			default:
			}
			select {
			case <-f.release:
			case <-r.Context().Done():
				return
			}
		}
		now := time.Now().UTC()
		subject := "11111111-1111-4111-8111-111111111111"
		sid := "22222222-2222-4222-8222-222222222222"
		if request["credential"] == "actor-b" {
			subject = "33333333-3333-4333-8333-333333333333"
			sid = "44444444-4444-4444-8444-444444444444"
		}
		result := map[string]any{"version": 1, "nonce": request["nonce"], "active": true, "authority": "https://identity.test", "audience": "maps-editor",
			"subject": subject, "session_id": sid, "issued_at": f.exp.Add(-15 * time.Minute).Format(time.RFC3339Nano), "expires_at": f.exp.Format(time.RFC3339Nano),
			"checked_at": now.Format(time.RFC3339Nano), "valid_until": now.Add(time.Second).Format(time.RFC3339Nano),
			"authentication": map[string]any{"mfa": false, "methods": []string{"otp"}, "authenticated_at": f.exp.Add(-16 * time.Minute).Format(time.RFC3339Nano)}}
		if request["pass_for"] == "services" { // only then, as MapsCurrentSessionService does
			result["services_pass"], result["services_pass_expires_at"] = goodPass, now.Add(time.Minute).Format(time.RFC3339Nano)
		}
		if f.mutate != nil {
			f.mutate(result)
		}
		_ = json.NewEncoder(w).Encode(result)
	}))
	pool := x509.NewCertPool()
	pool.AddCert(ca)
	f.server.TLS = &tls.Config{Certificates: []tls.Certificate{serverCert}, ClientCAs: pool, ClientAuth: tls.RequireAndVerifyClientCert, MinVersion: tls.VersionTLS12}
	f.server.StartTLS()
	t.Cleanup(f.server.Close)
	c := JavaClientConfig{URL: f.server.URL, Authority: "https://identity.test", Audience: "maps-editor", CAFile: filepath.Join(dir, "ca.pem"), CertificateFile: filepath.Join(dir, "client.pem"), KeyFile: filepath.Join(dir, "client-key.pem")}
	f.client, err = NewJavaClient(c)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(f.client.Close)
	return f, c
}

type memoryRelays struct {
	mu          sync.Mutex
	rows        map[string]RelayState
	quotas      map[string]int
	unavailable bool
}

func newMemoryRelays() *memoryRelays {
	return &memoryRelays{rows: map[string]RelayState{}, quotas: map[string]int{}}
}
func (s *memoryRelays) Load(_ context.Context, id string) (RelayState, bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.unavailable {
		return RelayState{}, false, access.ErrUnavailable
	}
	v, ok := s.rows[id]
	return v, ok, nil
}
func (s *memoryRelays) Create(_ context.Context, id string, state RelayState) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, ok := s.rows[id]; ok {
		return access.ErrConflict
	}
	s.rows[id] = state
	return nil
}
func (s *memoryRelays) Replace(_ context.Context, id, expected string, state RelayState) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	v, ok := s.rows[id]
	if !ok || v.Generation != expected {
		return false, nil
	}
	s.rows[id] = state
	return true, nil
}
func (s *memoryRelays) Remove(_ context.Context, id, expected string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if v, ok := s.rows[id]; ok && v.Generation == expected {
		delete(s.rows, id)
	}
	return nil
}
func (s *memoryRelays) Pending(_ context.Context, _ int) (map[string]RelayState, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.unavailable {
		return nil, access.ErrUnavailable
	}
	out := map[string]RelayState{}
	for id, v := range s.rows {
		if v.PendingLogout && !v.UpstreamRevoked {
			out[id] = v
		}
	}
	return out, nil
}
func (s *memoryRelays) AdmitHeavy(ctx context.Context, bucket string, limit int) (int, error) {
	return s.AdmitActor(ctx, bucket, "heavy", limit)
}
func (s *memoryRelays) AdmitActor(_ context.Context, actor, op string, limit int) (int, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := actor + ":" + op
	if s.quotas[k] >= limit {
		return 60, nil
	}
	s.quotas[k]++
	return 0, nil
}

func adapterFixture(t *testing.T) (*javaFixture, *JavaAdapter, *memoryRelays, string, RelayState) {
	f, c := javaTLS(t)
	store := newMemoryRelays()
	a := newJavaAdapter(JavaAdapterConfig{Identity: c, PublicOrigin: "https://maps.test", BasePath: "/", GatewayPeerURI: "spiffe://gateway/maps"}, f.client, store)
	value, _ := wireRandom()
	gen, _ := wireRandom()
	csrf, _ := wireRandom()
	now := time.Now().UTC()
	state := RelayState{Generation: gen, Credential: "actor-a", CredentialExpires: f.exp, Subject: "11111111-1111-4111-8111-111111111111", SessionID: "22222222-2222-4222-8222-222222222222", CSRF: csrf, Created: now, Expires: now.Add(15 * time.Minute), LastActivity: now}
	_ = store.Create(context.Background(), digest.Hex(value), state)
	return f, a, store, value, state
}
func peerRequest(f *javaFixture, a *JavaAdapter, method, path, cookie string) *http.Request {
	r := httptest.NewRequest(method, "https://maps.test"+path, nil)
	r = r.WithContext(context.WithValue(r.Context(), javaRequestKey{}, &javaRequestState{}))
	r.TLS = &tls.ConnectionState{PeerCertificates: []*x509.Certificate{f.gateway}, VerifiedChains: [][]*x509.Certificate{{f.gateway}}}
	if cookie != "" {
		r.Header.Set("Cookie", a.cookieName+"="+cookie)
	}
	return r
}

func TestJavaResolveRequiresAnOwnedRequestBoundary(t *testing.T) {
	f, a, _, cookie, _ := adapterFixture(t)
	r := peerRequest(f, a, "GET", "/api/v1/resources", cookie).WithContext(context.Background())
	if _, err := a.Resolve(r); !errors.Is(err, access.ErrUnavailable) || f.calls.Load() != 0 {
		t.Fatal("unwrapped request established authority")
	}
}

func TestJavaRelayDatabaseSelectionCannotFallBackToAmbientDefaults(t *testing.T) {
	t.Setenv("PGHOST", "ambient-do-not-use.invalid")
	t.Setenv("PGUSER", "ambient")
	t.Setenv("PGDATABASE", "ambient")
	for _, input := range []string{"", " ", "host=localhost dbname=maps", "postgres://localhost/maps", "postgres://runtime@localhost", "postgres://runtime@localhost/", "https://runtime@database/maps", "postgres://runtime@database/maps#fragment"} {
		if _, err := parseRelayDatabaseConfig([]byte(input)); !errors.Is(err, access.ErrUnavailable) {
			t.Fatal("implicit/ambiguous database target admitted")
		}
	}
	config, err := parseRelayDatabaseConfig([]byte("postgres://runtime@127.0.0.1/maps?sslmode=disable"))
	if err != nil || config.ConnConfig.Host != "127.0.0.1" || config.ConnConfig.User != "runtime" || config.ConnConfig.Database != "maps" {
		t.Fatal("explicit target changed")
	}
	if verifiedRelayDatabaseHost("database.test", nil) || verifiedRelayDatabaseHost("database.test", &tls.Config{InsecureSkipVerify: true}) || !verifiedRelayDatabaseHost("database.test", &tls.Config{ServerName: "database.test"}) {
		t.Fatal("network database verification boundary")
	}
}

func TestJavaClientAdmissionHasNoHiddenTransportQueue(t *testing.T) {
	f, _ := javaTLS(t)
	f.held = make(chan struct{}, 16)
	f.release = make(chan struct{})
	var group sync.WaitGroup
	for i := 0; i < 16; i++ {
		group.Add(1)
		go func() { defer group.Done(); _, _ = f.client.validate(context.Background(), "held") }()
	}
	for i := 0; i < 16; i++ {
		select {
		case <-f.held:
		case <-time.After(time.Second):
			close(f.release)
			group.Wait()
			t.Fatal("bounded calls did not enter actual TLS authority")
		}
	}
	started := time.Now()
	_, err := f.client.validate(context.Background(), "actor-a")
	if !errors.Is(err, access.ErrOverloaded) || time.Since(started) > 200*time.Millisecond || f.calls.Load() != 16 {
		close(f.release)
		group.Wait()
		t.Fatal("excess validation queued or reached authority")
	}
	close(f.release)
	group.Wait()
}

func TestJavaRequestAdmissionCountsCancelledHandlersUntilTheyExit(t *testing.T) {
	f, a, _, _, _ := adapterFixture(t)
	entered := make(chan struct{}, 64)
	release := make(chan struct{})
	var group sync.WaitGroup
	handler := a.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { entered <- struct{}{}; <-release }))
	parent, cancel := context.WithCancel(context.Background())
	defer cancel()
	for i := 0; i < 64; i++ {
		group.Add(1)
		go func() {
			defer group.Done()
			handler.ServeHTTP(httptest.NewRecorder(), peerRequest(f, a, "GET", "/api/v1/resources", "").WithContext(parent))
		}()
	}
	for i := 0; i < 64; i++ {
		select {
		case <-entered:
		case <-time.After(time.Second):
			close(release)
			group.Wait()
			t.Fatal("bounded request admission")
		}
	}
	cancel()
	response := httptest.NewRecorder()
	done := make(chan struct{})
	go func() { handler.ServeHTTP(response, peerRequest(f, a, "GET", "/api/v1/resources", "")); close(done) }()
	select {
	case <-done:
		if response.Code != 429 {
			t.Error("capacity was released before callback exit")
		}
	case <-time.After(time.Second):
		t.Error("excess request queued")
	}
	close(release)
	group.Wait()
	<-done
}

func TestJavaClientStrictCurrentDecision(t *testing.T) {
	f, _ := javaTLS(t)
	d, err := f.client.validate(context.Background(), "actor-a")
	if err != nil || d.subject != "11111111-1111-4111-8111-111111111111" || d.mfa || !d.expires.After(time.Now()) {
		t.Fatal("current TLS result", err)
	}
	publisher := func(v map[string]any) {
		v["authentication"] = map[string]any{
			"mfa": true, "methods": []string{"otp", "password"},
			"authenticated_at": f.exp.Add(-15*time.Minute - time.Second).Format(time.RFC3339Nano),
		}
	}
	f.mutate = publisher
	if d, err := f.client.validate(context.Background(), "publisher"); err != nil || !d.mfa {
		t.Fatal("fresh, bound two-factor decision refused", err)
	}
	for name, mutate := range map[string]func(map[string]any){
		"stale-mfa": func(v map[string]any) {
			publisher(v)
			v["authentication"].(map[string]any)["authenticated_at"] = time.Now().Add(-6 * time.Minute).UTC().Format(time.RFC3339Nano)
		},
		"wrong-factor": func(v map[string]any) {
			publisher(v)
			v["authentication"].(map[string]any)["methods"] = []string{"otp", "otp"}
		},
		"wrong-nonce": func(v map[string]any) { v["nonce"] = "unrelated" }, "wrong-audience": func(v map[string]any) { v["audience"] = "other" },
		"wrong-authority": func(v map[string]any) { v["authority"] = "https://other.test" }, "unknown-field": func(v map[string]any) { v["roles"] = []string{"ADMIN"} },
		"stale": func(v map[string]any) {
			v["checked_at"] = time.Now().Add(-2 * time.Second).UTC().Format(time.RFC3339Nano)
		},
		"missing-active": func(v map[string]any) { delete(v, "active") }, "null-active": func(v map[string]any) { v["active"] = nil },
		"unverified-mfa": func(v map[string]any) { v["authentication"].(map[string]any)["mfa"] = true },
		"not-uuid":       func(v map[string]any) { v["subject"] = "SERVICE" },
	} {
		t.Run(name, func(t *testing.T) {
			f.mutate = mutate
			if _, err = f.client.validate(context.Background(), "actor-a"); !errors.Is(err, access.ErrUnavailable) {
				t.Fatal("untrusted result accepted", err)
			}
		})
	}
}

func TestJavaDomainGuardReusesCurrentDecisionAndRejectsBeforeDomainWork(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	calls := 0
	handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls++
		p, err := a.Resolve(r)
		if err != nil || p.subject != state.Subject {
			t.Error("principal not bound")
		}
		w.WriteHeader(204)
	}))
	request := peerRequest(f, a, "POST", "/api/v1/resources", cookie)
	request.Header.Set("Origin", a.config.PublicOrigin)
	request.Header.Set("X-CSRF-Token", state.CSRF)
	before := f.calls.Load()
	w := httptest.NewRecorder()
	handler.ServeHTTP(w, request)
	if w.Code != 204 || calls != 1 || f.calls.Load() != before+1 {
		t.Fatal("current decision repeated or domain bypassed")
	}
	request = peerRequest(f, a, "POST", "/api/v1/resources", cookie)
	request.Header.Set("Origin", "https://foreign.test")
	request.Header.Set("X-CSRF-Token", state.CSRF)
	w = httptest.NewRecorder()
	handler.ServeHTTP(w, request)
	if w.Code != 403 || calls != 1 {
		t.Fatal("cross-origin domain mutation")
	}
	f.unavailable.Store(true)
	w = httptest.NewRecorder()
	handler.ServeHTTP(w, peerRequest(f, a, "GET", "/api/v1/resources", cookie))
	if w.Code != 503 || calls != 1 {
		t.Fatal("unavailable authority reached domain")
	}
}

func TestJavaEdgeListenerRequiresActualGatewayClientTLS(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	directory := filepath.Dir(a.config.Identity.CertificateFile)
	config := a.config
	config.Listener = JavaListenerConfig{CertificateFile: filepath.Join(directory, "server.pem"), KeyFile: filepath.Join(directory, "server-key.pem"), ClientCAFile: a.config.Identity.CAFile}
	transport, err := config.ListenerTLS()
	if err != nil {
		t.Fatal("listener TLS configuration")
	}
	edge := httptest.NewUnstartedServer(a)
	edge.TLS = transport
	edge.StartTLS()
	defer edge.Close()
	request, err := http.NewRequest("GET", edge.URL+"/api/v1/maps-session/session", nil)
	if err != nil {
		t.Fatal(err)
	}
	request.AddCookie(&http.Cookie{Name: a.cookieName, Value: cookie})
	response, err := f.client.http.Do(request)
	if err != nil {
		t.Fatal("actual gateway TLS refused")
	}
	defer response.Body.Close()
	var value SessionView
	if json.NewDecoder(response.Body).Decode(&value) != nil || response.StatusCode != 200 || !value.Authenticated || value.Subject != state.Subject {
		t.Fatal("actual peer did not reach current authority")
	}
	trust := f.client.http.Transport.(*hop.Transport).Base.(*http.Transport).TLSClientConfig.Clone()
	trust.Certificates = nil
	untrustedTransport := &http.Transport{TLSClientConfig: trust}
	defer untrustedTransport.CloseIdleConnections()
	untrusted := &http.Client{Transport: untrustedTransport, Timeout: time.Second}
	if reply, err := untrusted.Get(edge.URL + "/api/v1/maps-session/session"); err == nil {
		reply.Body.Close()
		t.Fatal("missing client certificate admitted")
	}
	request, _ = http.NewRequest("GET", edge.URL+"/api/v1/maps-session/session", nil)
	request.Header.Set("X-User-Id", state.Subject)
	response, err = f.client.http.Do(request)
	if err != nil {
		t.Fatal("owned TLS request")
	}
	defer response.Body.Close()
	if response.StatusCode != 403 {
		t.Fatal("legacy authority admitted over trusted transport")
	}
}
func TestJavaResolveSharesOneCurrentDecisionAndKeepsPassiveActivityReadOnly(t *testing.T) {
	f, a, store, cookie, original := adapterFixture(t)
	r := peerRequest(f, a, "POST", "/api/v1/resources", cookie)
	r.Header.Set("Origin", a.config.PublicOrigin)
	r.Header.Set("X-CSRF-Token", original.CSRF)
	p, err := a.Resolve(r)
	if err != nil || p.subject == "" || !a.AuthorizeMutation(r) {
		t.Fatal("current principal/CSRF", err)
	}
	if f.calls.Load() != 1 {
		t.Fatal("duplicate Java validation", f.calls.Load())
	}
	current, _, _ := store.Load(context.Background(), digest.Hex(cookie))
	if !current.LastActivity.Equal(original.LastActivity) {
		t.Fatal("passive validation touched idle clock")
	}
	r = peerRequest(f, a, "GET", "/api/v1/resources", cookie)
	if _, err = a.Resolve(r); err != nil {
		t.Fatal(err)
	}
	if f.calls.Load() != 2 {
		t.Fatal("positive decision cached across requests")
	}
}

// stepBody runs during each body read before returning the next chunk.
// pace runs before each new chunk; the rest of a chunk larger than the
// caller's buffer is returned by the next reads without pacing.
type stepBody struct {
	chunks []string
	during func()
	pace   func()
	rest   string
}

func (b *stepBody) Read(p []byte) (int, error) {
	if b.during != nil {
		b.during()
	}
	if b.rest == "" {
		if b.pace != nil {
			b.pace()
		}
		if len(b.chunks) == 0 {
			return 0, io.EOF
		}
		b.rest, b.chunks = b.chunks[0], b.chunks[1:]
	}
	n := copy(p, b.rest)
	b.rest = b.rest[n:]
	return n, nil
}
func (b *stepBody) Close() error { return nil }

// A Java decision lives at most one second, so a slow upload, lock wait or write
// outlasts it. access.Current then takes one fresh decision for the same relay,
// shared by every copy of the principal, without charging the actor quota again.
// An ended session stays 401 and an unreachable Java stays 503 (ErrUnavailable).
// Separate from the one-decision test: it covers the renewal contract.
func TestJavaDecisionRenewsThroughAccessCurrent(t *testing.T) {
	type outcome struct {
		first, renewed, again, resolved access.Identity
		errs                            [3]error
		calls                           int32
		quota                           int
	}
	run := func(t *testing.T, change func(*javaFixture, *memoryRelays, string)) outcome {
		f, a, store, cookie, state := adapterFixture(t)
		var got outcome
		handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			first, err := a.Resolve(r)
			got.first, got.errs[0] = first, err
			if change != nil {
				time.Sleep(1100 * time.Millisecond)
				change(f, store, cookie)
			}
			got.renewed, got.errs[1] = access.Current(r.Context(), first)
			got.again, got.errs[2] = access.Current(r.Context(), first)
			got.resolved, _ = a.Resolve(r)
			w.WriteHeader(http.StatusNoContent)
		}))
		r := peerRequest(f, a, "POST", "/api/v1/resources", cookie)
		r.Header.Set("Origin", a.config.PublicOrigin)
		r.Header.Set("X-CSRF-Token", state.CSRF)
		handler.ServeHTTP(httptest.NewRecorder(), r)
		got.calls = f.calls.Load()
		for _, n := range store.quotas {
			got.quota += n
		}
		return got
	}
	expiry := func(p access.Identity) time.Time {
		if p == nil {
			return time.Time{}
		}
		_, _, _, e := p.Authority()
		return e
	}
	t.Run("a current decision is reused", func(t *testing.T) {
		t.Parallel()
		got := run(t, nil)
		if got.calls != 1 || got.quota != 1 || got.errs != [3]error{} || got.renewed != got.first || got.again != got.first {
			t.Fatalf("calls=%d quota=%d errs=%v", got.calls, got.quota, got.errs)
		}
	})
	t.Run("an expired decision is renewed once for the same actor", func(t *testing.T) {
		t.Parallel()
		got := run(t, func(*javaFixture, *memoryRelays, string) {})
		if got.calls != 2 || got.quota != 1 || got.errs != [3]error{} {
			t.Fatalf("calls=%d quota=%d errs=%v, want exactly one renewal and one quota charge", got.calls, got.quota, got.errs)
		}
		_, firstSubject, _, _ := got.first.Authority()
		_, renewedSubject, _, _ := got.renewed.Authority()
		if time.Now().Before(expiry(got.first)) || !time.Now().Before(expiry(got.renewed)) || renewedSubject != firstSubject {
			t.Fatalf("first expires %v, renewed %v at %v: the work needs an unexpired decision for the same subject", expiry(got.first), expiry(got.renewed), time.Now())
		}
		if !expiry(got.again).Equal(expiry(got.renewed)) || !expiry(got.resolved).Equal(expiry(got.renewed)) {
			t.Fatal("a copy of the expired principal renewed again or Resolve kept the expired decision")
		}
	})
	t.Run("a session that ended stays unauthenticated", func(t *testing.T) {
		t.Parallel()
		got := run(t, func(_ *javaFixture, store *memoryRelays, cookie string) {
			row := store.rows[digest.Hex(cookie)]
			row.PendingLogout = true
			store.rows[digest.Hex(cookie)] = row
		})
		if got.errs[0] != nil || !errors.Is(got.errs[1], access.ErrUnauthenticated) || got.renewed != nil {
			t.Fatalf("errs=%v, want the renewal refused as unauthenticated", got.errs)
		}
	})
	t.Run("an unreachable Java is unavailable, not a sign-in", func(t *testing.T) {
		t.Parallel()
		got := run(t, func(f *javaFixture, _ *memoryRelays, _ string) { f.unavailable.Store(true) })
		if got.errs[0] != nil || !errors.Is(got.errs[1], access.ErrUnavailable) || errors.Is(got.errs[1], access.ErrUnauthenticated) || got.renewed != nil {
			t.Fatalf("errs=%v, want ErrUnavailable so the client sees 503", got.errs)
		}
	})
	t.Run("a principal without a relay cannot renew", func(t *testing.T) {
		t.Parallel()
		expired := Principal{issuer: "https://issuer.test", subject: "s", expires: time.Now().Add(-time.Second)}
		if _, err := access.Current(context.Background(), expired); !errors.Is(err, access.ErrUnauthenticated) {
			t.Fatalf("err=%v", err)
		}
	})
}

func TestJavaAlternatingActorsNeverShareRequestAuthority(t *testing.T) {
	f, a, store, cookieA, stateA := adapterFixture(t)
	cookieB, _ := wireRandom()
	stateB := stateA
	stateB.Credential = "actor-b"
	stateB.Subject = "33333333-3333-4333-8333-333333333333"
	stateB.SessionID = "44444444-4444-4444-8444-444444444444"
	if err := store.Create(context.Background(), digest.Hex(cookieB), stateB); err != nil {
		t.Fatal(err)
	}
	handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		p, err := a.Resolve(r)
		if err != nil {
			t.Error(err)
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		w.Header().Set("X-Test-Subject", p.subject)
		w.WriteHeader(http.StatusNoContent)
	}))
	before := f.calls.Load()
	for i, step := range []struct {
		cookie, subject string
	}{{cookieA, stateA.Subject}, {cookieB, stateB.Subject}, {cookieA, stateA.Subject}} {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, peerRequest(f, a, "GET", "/api/v1/resources/same", step.cookie))
		if w.Code != http.StatusNoContent || w.Header().Get("X-Test-Subject") != step.subject {
			t.Fatalf("step %d returned status=%d subject=%q, want %q", i, w.Code, w.Header().Get("X-Test-Subject"), step.subject)
		}
		if got := f.calls.Load() - before; got != int32(i+1) {
			t.Fatalf("step %d used %d total Java decisions, want %d", i, got, i+1)
		}
	}
}

func TestJavaHeldActorDoesNotBlockOtherActorOrLogoutAndLateResultCannotRecreateRelay(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	f.held = make(chan struct{}, 1)
	f.release = make(chan struct{})
	state.Credential = "held"
	store.rows[digest.Hex(cookie)] = state
	result := make(chan error, 1)
	go func() { _, err := a.Resolve(peerRequest(f, a, "GET", "/api/v1/resources", cookie)); result <- err }()
	select {
	case <-f.held:
	case <-time.After(time.Second):
		t.Fatal("A did not enter Java")
	}
	otherCookie, _ := wireRandom()
	other := state
	other.Credential = "actor-b"
	other.Subject = "33333333-3333-4333-8333-333333333333"
	other.SessionID = "44444444-4444-4444-8444-444444444444"
	if err := store.Create(context.Background(), digest.Hex(otherCookie), other); err != nil {
		t.Fatal(err)
	}
	p, err := a.Resolve(peerRequest(f, a, "GET", "/api/v1/resources", otherCookie))
	if err != nil || p.subject != other.Subject {
		t.Fatal("B blocked behind A", err)
	}
	logout := peerRequest(f, a, "POST", "/api/v1/maps-session/logout", cookie)
	logout.Header.Set("Origin", a.config.PublicOrigin)
	logout.Header.Set("X-CSRF-Token", state.CSRF)
	w := httptest.NewRecorder()
	a.ServeHTTP(w, logout)
	if w.Code != 200 {
		t.Fatal("logout blocked behind held validation", w.Code)
	}
	close(f.release)
	if err = <-result; !errors.Is(err, access.ErrUnauthenticated) {
		t.Fatal("late result became authority", err)
	}
	if final, ok, _ := store.Load(context.Background(), digest.Hex(cookie)); ok && !final.PendingLogout {
		t.Fatal("late validation recreated active authority")
	}
}

// Exercise the existing TLS/store fixtures; no parallel validation fixture is needed.
func TestJavaConcurrentActivityDoesNotInvalidateBrowserCookie(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	entered, release := make(chan struct{}), make(chan struct{})
	var calls atomic.Int32
	f.mutate = func(_ map[string]any) {
		if calls.Add(1) == 1 {
			close(entered)
			<-release
		}
	}
	poll := httptest.NewRecorder()
	done := make(chan struct{})
	go func() {
		defer close(done)
		a.ServeHTTP(poll, peerRequest(f, a, "GET", "/api/v1/maps-session/session", cookie))
	}()
	select {
	case <-entered:
	case <-time.After(time.Second):
		close(release)
		<-done
		t.Fatal("status did not reach validation")
	}
	activity := peerRequest(f, a, "POST", "/api/v1/maps-session/activity", cookie)
	activity.Header.Set("Origin", a.config.PublicOrigin)
	activity.Header.Set("X-CSRF-Token", state.CSRF)
	result := httptest.NewRecorder()
	a.ServeHTTP(result, activity)
	close(release)
	<-done
	if result.Code != 200 {
		t.Fatalf("activity status %d", result.Code)
	}
	current, exists, err := store.Load(context.Background(), digest.Hex(cookie))
	if err != nil || !exists || current.PendingLogout {
		t.Fatal("session should remain live")
	}
	// Activity moved only the idle clock, so the decision still covers this credential.
	var polled SessionView
	if poll.Code != 200 || json.Unmarshal(poll.Body.Bytes(), &polled) != nil || !polled.Authenticated {
		t.Fatalf("concurrent activity interrupted status: %d", poll.Code)
	}
	for _, c := range poll.Result().Cookies() {
		if c.Name == a.cookieName {
			t.Fatal("passive check modified active cookie")
		}
	}
}

func TestJavaConcurrentCredentialRefreshInvalidatesOnlyTheStaleDecision(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	var calls atomic.Int32
	f.mutate = func(_ map[string]any) {
		if calls.Add(1) == 1 {
			refreshed := state
			refreshed.Credential = "actor-a-refreshed"
			refreshed.Generation, _ = wireRandom()
			if ok, err := store.Replace(context.Background(), digest.Hex(cookie), state.Generation, refreshed); err != nil || !ok {
				t.Error("fixture refresh")
			}
		}
	}
	stale := httptest.NewRecorder()
	a.ServeHTTP(stale, peerRequest(f, a, "GET", "/api/v1/maps-session/session", cookie))
	if stale.Code != 503 {
		t.Fatalf("decision for a replaced credential should be unavailable, got %d", stale.Code)
	}
	fresh := httptest.NewRecorder()
	a.ServeHTTP(fresh, peerRequest(f, a, "GET", "/api/v1/maps-session/session", cookie))
	var view SessionView
	if fresh.Code != 200 || json.Unmarshal(fresh.Body.Bytes(), &view) != nil || !view.Authenticated {
		t.Fatal("fresh status did not recover")
	}
}

// losesRace makes the first Replace lose its compare-and-swap, as a second tab would.
type losesRace struct {
	*memoryRelays
	remaining atomic.Int32
	failures  atomic.Int32
	before    func()
}

func (s *losesRace) Replace(ctx context.Context, id, expected string, state RelayState) (bool, error) {
	if s.failures.Add(-1) >= 0 {
		return false, access.ErrUnavailable
	}
	if s.remaining.Add(-1) >= 0 {
		if s.before != nil {
			s.before()
		}
		return false, nil
	}
	return s.memoryRelays.Replace(ctx, id, expected, state)
}

func TestJavaActivityLosingARaceReappliesToTheWinner(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	racing := &losesRace{memoryRelays: store}
	racing.remaining.Store(1)
	a.store = racing
	request := func() *httptest.ResponseRecorder {
		r := peerRequest(f, a, "POST", "/api/v1/maps-session/activity", cookie)
		r.Header.Set("Origin", a.config.PublicOrigin)
		r.Header.Set("X-CSRF-Token", state.CSRF)
		w := httptest.NewRecorder()
		a.ServeHTTP(w, r)
		return w
	}
	if w := request(); w.Code != 200 {
		t.Fatalf("a lost activity race failed the session: %d", w.Code)
	}
	current, _, _ := store.Load(context.Background(), digest.Hex(cookie))
	if current.Generation == state.Generation || !current.LastActivity.After(state.LastActivity) {
		t.Fatal("activity was not recorded after the race")
	}
	// A race lost to sign-out must not resurrect the session.
	racing.remaining.Store(1)
	racing.before = func() {
		pending := current
		pending.PendingLogout = true
		pending.Generation, _ = wireRandom()
		_, _ = store.Replace(context.Background(), digest.Hex(cookie), current.Generation, pending)
	}
	if w := request(); w.Code != 401 {
		t.Fatalf("activity after sign-out returned %d", w.Code)
	}
	if after, _, _ := store.Load(context.Background(), digest.Hex(cookie)); !after.PendingLogout {
		t.Fatal("activity cleared pending sign-out")
	}
}

type loginProbe struct {
	issued, logouts atomic.Int32
	revoked         atomic.Value
	failLogout      atomic.Bool
	failValidate    atomic.Bool
}

// loginFixture answers the session issue and logout operations of the Java fixture.
func loginFixture(f *javaFixture) *loginProbe {
	probe := &loginProbe{}
	f.handle = func(w http.ResponseWriter, r *http.Request, q map[string]any) bool {
		switch r.URL.Path {
		case "/internal/maps/v1/session":
			probe.issued.Add(1)
			_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "nonce": q["nonce"], "credential": "actor-a"})
			return true
		case "/internal/maps/v1/logout":
			probe.logouts.Add(1)
			if credential, ok := q["credential"].(string); ok {
				probe.revoked.Store(credential)
			}
			if probe.failLogout.Load() {
				w.WriteHeader(503)
				_, _ = w.Write([]byte(`{"version":1,"code":"UNAVAILABLE"}`))
				return true
			}
		default:
			if probe.failValidate.Load() {
				w.WriteHeader(503)
				_, _ = w.Write([]byte(`{"version":1,"active":false,"code":"UNAVAILABLE"}`))
				return true
			}
		}
		return false
	}
	return probe
}

func postLogin(f *javaFixture, a *JavaAdapter, oldCookie string) *httptest.ResponseRecorder {
	nonce, _ := wireRandom()
	r := peerRequest(f, a, "POST", "/api/v1/maps-session/login", "")
	body := `{"phone_number":"8999123456","otp":"123456"}`
	r.Body = io.NopCloser(strings.NewReader(body))
	r.ContentLength = int64(len(body))
	r.Header.Set("Origin", a.config.PublicOrigin)
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("X-CSRF-Token", nonce)
	r.Header.Set("Cookie", a.loginCookieName+"="+nonce+"; "+a.cookieName+"="+oldCookie)
	w := httptest.NewRecorder()
	a.ServeHTTP(w, r)
	return w
}

func TestJavaLoginRetiresTheReplacedRelayOnlyAfterCreatingTheNewOne(t *testing.T) {
	f, a, store, oldCookie, _ := adapterFixture(t)
	probe := loginFixture(f)
	w := postLogin(f, a, oldCookie)
	if w.Code != 200 || probe.issued.Load() != 1 || probe.logouts.Load() != 0 {
		t.Fatalf("login status %d issued %d logouts %d", w.Code, probe.issued.Load(), probe.logouts.Load())
	}
	var delivered string
	for _, c := range w.Result().Cookies() {
		if c.Name == a.cookieName && c.MaxAge > 0 {
			delivered = c.Value
		}
	}
	current, exists, _ := store.Load(context.Background(), digest.Hex(delivered))
	old, _, _ := store.Load(context.Background(), digest.Hex(oldCookie))
	if !exists || current.PendingLogout || current.Credential != "actor-a" || !old.PendingLogout {
		t.Fatal("login did not move the browser from the old relay to the new one")
	}
}

func TestJavaLoginRetiresAfterAnActivityRaceOnTheReplacedRelay(t *testing.T) {
	f, a, store, oldCookie, _ := adapterFixture(t)
	loginFixture(f)
	racing := &losesRace{memoryRelays: store}
	racing.remaining.Store(1)
	a.store = racing
	if w := postLogin(f, a, oldCookie); w.Code != 200 {
		t.Fatalf("a lost race failed the login: %d", w.Code)
	}
	if old, _, _ := store.Load(context.Background(), digest.Hex(oldCookie)); !old.PendingLogout {
		t.Fatal("replaced relay stayed active")
	}
}

type refusesCreate struct {
	*memoryRelays
	refusal   error
	remaining atomic.Int32
}

func (s *refusesCreate) Create(ctx context.Context, id string, state RelayState) error {
	if s.remaining.Add(-1) >= 0 {
		return s.refusal
	}
	return s.memoryRelays.Create(ctx, id, state)
}

// A failed login must keep the browser's session and release the Java session whose
// cookie will never be delivered. Each row is a distinct point of no return.
func TestJavaLoginFailureAfterIssueKeepsOldSessionAndReleasesTheIssuedOne(t *testing.T) {
	for _, test := range []struct {
		name   string
		setup  func(*testing.T, *JavaAdapter, *memoryRelays, *loginProbe)
		status int
	}{
		{"validation unavailable", func(_ *testing.T, _ *JavaAdapter, _ *memoryRelays, probe *loginProbe) { probe.failValidate.Store(true) }, 503},
		{"relay store unavailable", func(_ *testing.T, a *JavaAdapter, store *memoryRelays, _ *loginProbe) {
			refusing := &refusesCreate{memoryRelays: store, refusal: access.ErrUnavailable}
			refusing.remaining.Store(1)
			a.store = refusing
		}, 503},
		{"relay capacity reached", func(_ *testing.T, a *JavaAdapter, store *memoryRelays, _ *loginProbe) {
			refusing := &refusesCreate{memoryRelays: store, refusal: access.ErrOverloaded}
			refusing.remaining.Store(1)
			a.store = refusing
		}, 429},
		{"replaced relay cannot be retired", func(_ *testing.T, a *JavaAdapter, store *memoryRelays, _ *loginProbe) {
			racing := &losesRace{memoryRelays: store}
			racing.failures.Store(1)
			a.store = racing
		}, 503},
	} {
		t.Run(test.name, func(t *testing.T) {
			f, a, store, oldCookie, _ := adapterFixture(t)
			probe := loginFixture(f)
			test.setup(t, a, store, probe)
			before := len(store.rows)
			w := postLogin(f, a, oldCookie)
			if w.Code != test.status || probe.issued.Load() != 1 {
				t.Fatalf("status %d issued %d", w.Code, probe.issued.Load())
			}
			if probe.logouts.Load() != 1 || probe.revoked.Load() != "actor-a" {
				t.Fatalf("issued session was not released: %d", probe.logouts.Load())
			}
			if old, exists, _ := store.Load(context.Background(), digest.Hex(oldCookie)); !exists || old.PendingLogout {
				t.Fatal("failed login retired the current session")
			}
			if len(store.rows) != before {
				t.Fatalf("failed login left %d relay rows, want %d", len(store.rows), before)
			}
			for _, c := range w.Result().Cookies() {
				if c.Name == a.cookieName {
					t.Fatal("failed login changed the session cookie")
				}
			}
		})
	}
}

func TestJavaLoginQueuesARevokeWhenTheIssuedSessionCannotBeReleasedNow(t *testing.T) {
	f, a, store, oldCookie, _ := adapterFixture(t)
	probe := loginFixture(f)
	probe.failValidate.Store(true)
	probe.failLogout.Store(true)
	if w := postLogin(f, a, oldCookie); w.Code != 503 {
		t.Fatalf("status %d", w.Code)
	}
	pending, err := store.Pending(context.Background(), 4)
	if err != nil || len(pending) != 1 {
		t.Fatalf("revoke was not queued: %d %v", len(pending), err)
	}
	for id, queued := range pending {
		if queued.Credential != "actor-a" || id == digest.Hex(oldCookie) {
			t.Fatal("queued the wrong session")
		}
		// The reconciler reads rows through the real store: a row its strict open
		// refuses would discard the whole pending batch.
		key := fixtureRelayKey(t, t.TempDir(), "queue")
		real, err := NewPostgresRelayStore(&pgxpool.Pool{}, key, 2)
		if err != nil {
			t.Fatal(err)
		}
		sealed, err := real.seal(id, queued)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = real.open(id, queued.Generation, sealed); err != nil {
			t.Fatal("real store refuses a queued revoke row")
		}
	}
}

func TestJavaDeniedStatusCannotDeleteNewerLoginCookie(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	state.PendingLogout = true
	store.rows[digest.Hex(cookie)] = state
	response := httptest.NewRecorder()
	a.ServeHTTP(response, peerRequest(f, a, "GET", "/api/v1/maps-session/session", cookie))
	var view SessionView
	if response.Code != 200 || json.Unmarshal(response.Body.Bytes(), &view) != nil || view.Authenticated {
		t.Fatal("pending logout authorized")
	}
	for _, c := range response.Result().Cookies() {
		if c.Name == a.cookieName {
			t.Fatal("old denied request could delete a newer login cookie")
		}
	}
}

func TestJavaLogoutDuringAuthorityOutageIsLocallyClosedAndPendingAcrossReplicas(t *testing.T) {
	f, a, store, cookie, state := adapterFixture(t)
	f.unavailable.Store(true)
	r := peerRequest(f, a, "POST", "/api/v1/maps-session/logout", cookie)
	r.Header.Set("Origin", a.config.PublicOrigin)
	r.Header.Set("X-CSRF-Token", state.CSRF)
	w := httptest.NewRecorder()
	a.ServeHTTP(w, r)
	if w.Code != 200 || !strings.Contains(w.Body.String(), `"local_invalidated":true`) || !strings.Contains(w.Body.String(), `"upstream_revoked":false`) {
		t.Fatal("false upstream acknowledgement", w.Code, w.Body.String())
	}
	state, ok, err := store.Load(context.Background(), digest.Hex(cookie))
	if err != nil || !ok || !state.PendingLogout {
		t.Fatal("local invalidation was not durable")
	}
	b := newJavaAdapter(a.config, f.client, store)
	if _, err = b.Resolve(peerRequest(f, b, "GET", "/api/v1/resources", cookie)); !errors.Is(err, access.ErrUnauthenticated) {
		t.Fatal("another replica revived pending logout", err)
	}
	for _, c := range w.Result().Cookies() {
		if (c.Name != a.logoutCookieName && c.MaxAge >= 0) || !c.Secure || !c.HttpOnly || c.Path != "/" {
			t.Fatal("cookie not expired safely")
		}
	}
}
func TestJavaLogoutAcceptsUnknownLengthOnlyWhenEmpty(t *testing.T) {
	for _, test := range []struct {
		name string
		body string
		want int
	}{
		{name: "empty", want: 200},
		{name: "nonempty", body: "x", want: 405},
	} {
		t.Run(test.name, func(t *testing.T) {
			f, a, store, cookie, state := adapterFixture(t)
			r := peerRequest(f, a, "POST", "/api/v1/maps-session/logout", cookie)
			r.Body = io.NopCloser(strings.NewReader(test.body))
			r.ContentLength = -1
			r.Header.Set("Origin", a.config.PublicOrigin)
			r.Header.Set("X-CSRF-Token", state.CSRF)
			w := httptest.NewRecorder()
			a.ServeHTTP(w, r)
			if w.Code != test.want {
				t.Fatalf("logout status %d, want %d", w.Code, test.want)
			}
			persisted, ok, err := store.Load(context.Background(), digest.Hex(cookie))
			if err != nil || !ok || persisted.PendingLogout != (test.want == 200) {
				t.Fatal("logout body admission changed local invalidation")
			}
		})
	}
}

func TestJavaRejectsWrongPeerMixedDuplicateAndForeignCsrfBeforeAuthority(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	r := peerRequest(f, a, "GET", "/api/v1/resources", cookie)
	r.TLS = nil
	if _, err := a.Resolve(r); err == nil {
		t.Fatal("plaintext trusted")
	}
	r = peerRequest(f, a, "GET", "/api/v1/resources", cookie)
	r.Header.Set("Authorization", "Bearer wrong-kind")
	if _, err := a.Resolve(r); err == nil {
		t.Fatal("mixed credentials trusted")
	}
	r = peerRequest(f, a, "GET", "/api/v1/resources", cookie)
	r.Header.Add("Cookie", a.cookieName+"="+cookie)
	if _, err := a.Resolve(r); err == nil {
		t.Fatal("duplicate cookie trusted")
	}
	if f.calls.Load() != 0 {
		t.Fatal("invalid credentials reached Java")
	}
	r = peerRequest(f, a, "GET", "/api/v1/resources", cookie)
	expired := *f.gateway
	expired.NotAfter = time.Now().Add(-time.Second)
	r.TLS.PeerCertificates = []*x509.Certificate{&expired}
	if _, err := a.Resolve(r); err == nil || f.calls.Load() != 0 {
		t.Fatal("expired keep-alive peer reached Java")
	}
	r = peerRequest(f, a, "POST", "/api/v1/resources", cookie)
	r.Header.Set("Origin", a.config.PublicOrigin)
	r.Header.Add("X-CSRF-Token", state.CSRF)
	r.Header.Add("X-CSRF-Token", state.CSRF)
	if a.AuthorizeMutation(r) {
		t.Fatal("duplicate CSRF authorized")
	}
}
func TestJavaGuardForwardedHostCannotChooseAuthorityOrOrigin(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	domainCalls := 0
	handler := a.Guard(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		domainCalls++
		p, err := a.Resolve(r)
		if err != nil || p.subject != state.Subject {
			t.Error("forwarded fields changed the resolved actor")
		}
		w.WriteHeader(http.StatusNoContent)
	}))
	f.handle = func(_ http.ResponseWriter, _ *http.Request, request map[string]any) bool {
		for _, field := range []string{"host", "forwarded", "x_forwarded_host", "origin"} {
			if _, ok := request[field]; ok {
				t.Errorf("client-selected %s reached Java authority", field)
			}
		}
		return false
	}
	r := peerRequest(f, a, "POST", "/api/v1/resources", cookie)
	r.Host = "attacker.invalid"
	r.Header.Set("Origin", a.config.PublicOrigin)
	r.Header.Set("X-CSRF-Token", state.CSRF)
	r.Header.Set("Forwarded", "host=attacker.invalid;proto=http")
	r.Header.Set("X-Forwarded-Host", "attacker.invalid")
	r.Header.Set("X-Forwarded-Proto", "http")
	r.Header.Set("X-Forwarded-For", "192.0.2.1")
	before := f.calls.Load()
	w := httptest.NewRecorder()
	handler.ServeHTTP(w, r)
	if w.Code != http.StatusNoContent || domainCalls != 1 || f.calls.Load() != before+1 {
		t.Fatalf("forwarded host changed trusted request processing: status=%d domain=%d authority=%d", w.Code, domainCalls, f.calls.Load()-before)
	}

	r = peerRequest(f, a, "POST", "/api/v1/resources", cookie)
	r.Header.Set("Origin", "https://attacker.invalid")
	r.Header.Set("X-Forwarded-Host", a.config.PublicOrigin)
	r.Header.Set("X-CSRF-Token", state.CSRF)
	before = f.calls.Load()
	w = httptest.NewRecorder()
	handler.ServeHTTP(w, r)
	if w.Code != http.StatusForbidden || domainCalls != 1 || f.calls.Load() != before || w.Header().Get("Access-Control-Allow-Origin") != "" {
		t.Fatal("forwarded host replaced the configured Origin policy")
	}
}

func TestJavaRelayCipherBindsLookupAndGenerationWithoutPlaintextStorage(t *testing.T) {
	_, _, _, _, state := adapterFixture(t)
	block, err := aes.NewCipher(make([]byte, 32))
	if err != nil {
		t.Fatal(err)
	}
	aead, _ := cipher.NewGCM(block)
	s := &PostgresRelayStore{cipher: aead}
	sealed, err := s.seal("lookup-a", state)
	if err != nil || strings.Contains(string(sealed), state.Credential) {
		t.Fatal("unprotected credential")
	}
	if _, err = s.open("lookup-a", state.Generation, sealed); err != nil {
		t.Fatal(err)
	}
	if _, err = s.open("lookup-b", state.Generation, sealed); err == nil {
		t.Fatal("ciphertext copied to another lookup")
	}
	if _, err = s.open("lookup-a", "different-generation", sealed); err == nil {
		t.Fatal("generation substituted")
	}
	sealed[len(sealed)-1] ^= 1
	if _, err = s.open("lookup-a", state.Generation, sealed); err == nil {
		t.Fatal("tampered relay accepted")
	}
}

// Failure projection is a separate wire contract from a positive current decision.
// Reuse the actual mTLS fixture; no browser or domain journey is simulated.
func TestJavaDeclaredOperationFailuresReachBrowser(t *testing.T) {
	for _, c := range []struct {
		name, operation, code, hint, replacement string
		upstream, browser                        int
	}{
		{"otp-window", "otp", "OVERLOADED", "600", "", 429, 429},
		{"otp-day", "otp", "OVERLOADED", "86400", "", 429, 429},
		{"bad-hint", "otp", "OVERLOADED", "999999", "", 429, 503},
		{"wrong-pair", "otp", "NOT_FOUND", "600", "", 429, 503},
		{"stale-choice", "session", "NOT_FOUND", "", "11111111-1111-4111-8111-111111111111", 404, 404},
		{"unrelated-not-found", "validate", "NOT_FOUND", "", "", 404, 503},
		{"no-replacement", "session", "NOT_FOUND", "", "", 404, 503},
	} {
		t.Run(c.name, func(t *testing.T) {
			f, a, _, _, _ := adapterFixture(t)
			f.handle = func(w http.ResponseWriter, _ *http.Request, _ map[string]any) bool {
				if c.hint != "" {
					w.Header().Set("Retry-After", c.hint)
				}
				w.WriteHeader(c.upstream)
				_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "active": false, "code": c.code})
				return true
			}
			fields := map[string]any{}
			if c.replacement != "" {
				fields["replace_session_id"] = c.replacement
			}
			_, _, err := f.client.call(context.Background(), c.operation, fields, &map[string]any{})
			if err == nil {
				t.Fatal("failure accepted as success")
			}
			w := httptest.NewRecorder()
			a.fail(w, err)
			if w.Code != c.browser {
				t.Fatalf("failure status %d want %d", w.Code, c.browser)
			}
			if c.browser == 429 && w.Header().Get("Retry-After") != c.hint {
				t.Fatal("retry window lost")
			}
		})
	}
}

// The browser session view reports the strength of the current Java decision.
func TestJavaSessionViewReportsCurrentDecisionStrength(t *testing.T) {
	f, a, _, cookie, _ := adapterFixture(t)
	view := func() SessionView {
		w := httptest.NewRecorder()
		a.ServeHTTP(w, peerRequest(f, a, "GET", "/api/v1/maps-session/session", cookie))
		var value SessionView
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &value) != nil || !value.Authenticated {
			t.Fatal("session view unavailable", w.Code)
		}
		return value
	}
	if view().MFA {
		t.Fatal("one-factor decision reported as MFA")
	}
	f.mutate = func(v map[string]any) {
		v["authentication"] = map[string]any{"mfa": true, "methods": []string{"otp", "password"},
			"authenticated_at": f.exp.Add(-15*time.Minute - time.Second).Format(time.RFC3339Nano)}
	}
	if !view().MFA {
		t.Fatal("verified two-factor decision reported as one factor")
	}
	f.mutate = nil
	if view().MFA {
		t.Fatal("current one-factor decision inherited earlier MFA strength")
	}
}

// windowResetRelays refuses actor admission with a store-computed reset time.
type windowResetRelays struct {
	*memoryRelays
	retry int
}

func (s *windowResetRelays) AdmitActor(context.Context, string, string, int) (int, error) {
	return s.retry, nil
}

// P05-T027: a refused actor quota advertises the store's actual window reset,
// not a fixed one-second hint that a compliant client would retry into.
func TestActorAdmissionRetryAfterIsTheWindowReset(t *testing.T) {
	f, a, store, cookie, _ := adapterFixture(t)
	a.store = &windowResetRelays{memoryRelays: store, retry: 37}
	r := peerRequest(f, a, "POST", "/api/v1/resources/"+strings.Repeat("a", 8)+"-aaaa-4aaa-8aaa-aaaaaaaaaaaa/export-jobs", cookie)
	_, err := a.Resolve(r)
	var limited *identityRateLimitError
	if !errors.As(err, &limited) || limited.retryAfterSeconds != 37 || !errors.Is(err, access.ErrOverloaded) {
		t.Fatal("actor refusal lost its window reset")
	}
	// Heavy admission reads the same reset through this interface (mapadmission answers 429 with it).
	var exposed interface{ RetryAfterSeconds() int }
	if !errors.As(err, &exposed) || exposed.RetryAfterSeconds() != 37 {
		t.Fatal("actor refusal does not expose its window reset to other layers")
	}
	w := httptest.NewRecorder()
	a.fail(w, err)
	if w.Code != 429 || w.Header().Get("Retry-After") != "37" || !strings.Contains(w.Body.String(), "ADMISSION_EXCEEDED") {
		t.Fatalf("actor refusal response %d %q", w.Code, w.Header().Get("Retry-After"))
	}
}

// P03-T008: transport readiness requires an application peer decision without
// sending a credential, and fails closed on application failure or listener loss.
func TestJavaReadinessFollowsIdentityReachability(t *testing.T) {
	f, a, _, _, _ := adapterFixture(t)
	checks := a.ReadinessChecks()
	if len(checks) != 2 || checks[0].Name != "relay_database" || checks[1].Name != "identity" {
		t.Fatal("readiness check set")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	if err := checks[1].Run(ctx); err != nil || f.calls.Load() != 1 {
		t.Fatal("reachable Identity did not answer the credential-free probe")
	}
	if checks[0].Run(ctx) == nil {
		t.Fatal("missing relay database reported ready")
	}
	f.unavailable.Store(true)
	if checks[1].Run(ctx) == nil {
		t.Fatal("live TLS with unavailable application reported ready")
	}
	f.unavailable.Store(false)
	if checks[1].Run(ctx) != nil {
		t.Fatal("recovered application did not become ready")
	}
	f.server.Close()
	if checks[1].Run(ctx) == nil {
		t.Fatal("stopped Identity reported ready")
	}
}
