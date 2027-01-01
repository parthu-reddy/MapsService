package identity

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net"
	"net/http"
	"net/url"
	"regexp"
	"strconv"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/hop"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const javaCallLimit = 2 * time.Second

// The existing gateway allows 3s total; Java retains its independent 2s cutoff.
const javaOperationLimit = 3 * time.Second
const decisionLimit = time.Second
const publisherFreshness = 5 * time.Minute
const clockSkew = 250 * time.Millisecond

var canonicalUUID = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
var errSessionChoiceUnavailable = errors.New("session choice unavailable")

type identityRateLimitError struct{ retryAfterSeconds int }

func (*identityRateLimitError) Error() string { return "identity admission exceeded" }
func (*identityRateLimitError) Unwrap() error { return access.ErrOverloaded }

// RetryAfterSeconds lets another layer answer the same refusal with the same Retry-After.
func (e *identityRateLimitError) RetryAfterSeconds() int { return e.retryAfterSeconds }

type SessionChoice struct {
	ID      string `json:"id"`
	Device  string `json:"device"`
	OS      string `json:"os"`
	Browser string `json:"browser"`
}
type SessionLimitError struct{ Sessions []SessionChoice }

func (*SessionLimitError) Error() string { return "active session limit reached" }

// JavaClient has no positive session cache and no retry layer. Its dedicated pool
// and one clipped context cover acquire, TCP/TLS, upload, checks, body and decode.
type JavaClient struct {
	base, authority, audience string
	http                      *http.Client
	now                       func() time.Time
	inflight                  chan struct{}
}

type JavaClientConfig struct {
	URL             string `json:"url"`
	Authority       string `json:"authority"`
	Audience        string `json:"audience"`
	CAFile          string `json:"ca_file"`
	CertificateFile string `json:"certificate_file"`
	KeyFile         string `json:"key_file"`
}

func NewJavaClient(c JavaClientConfig) (*JavaClient, error) {
	u, err := url.Parse(c.URL)
	issuer, ie := url.Parse(c.Authority)
	if err != nil || ie != nil || u.Scheme != "https" || u.Host == "" || u.Path != "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" ||
		issuer.Scheme != "https" || issuer.Host == "" || issuer.User != nil || issuer.RawQuery != "" || issuer.Fragment != "" || len(c.Authority) > 1024 || !regexp.MustCompile(`^[A-Za-z0-9:/._-]{1,128}$`).MatchString(c.Audience) {
		return nil, access.ErrUnavailable
	}
	ca, err := publicCertificateFile(c.CAFile)
	if err != nil || len(ca) > 65536 {
		return nil, access.ErrUnavailable
	}
	pool := x509.NewCertPool()
	if !pool.AppendCertsFromPEM(ca) {
		return nil, access.ErrUnavailable
	}
	private, err := protectedFile(c.KeyFile, 16384)
	if err != nil {
		return nil, err
	}
	defer func() {
		for i := range private {
			private[i] = 0
		}
	}()
	certificate, err := publicCertificateFile(c.CertificateFile)
	if err != nil || len(certificate) > 65536 {
		return nil, access.ErrUnavailable
	}
	key, err := tls.X509KeyPair(certificate, private)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	transport := &http.Transport{
		TLSClientConfig:     &tls.Config{RootCAs: pool, Certificates: []tls.Certificate{key}, MinVersion: tls.VersionTLS12},
		DialContext:         (&net.Dialer{Timeout: 300 * time.Millisecond, KeepAlive: 30 * time.Second}).DialContext,
		TLSHandshakeTimeout: javaCallLimit, ResponseHeaderTimeout: javaCallLimit,
		MaxConnsPerHost: 16, MaxIdleConnsPerHost: 16, MaxIdleConns: 16, IdleConnTimeout: time.Minute,
		DisableCompression: true,
	}
	// Per-hop policy (hop.JavaIdentity): no retry, a breaker over transport failures.
	guarded, err := hop.New(transport, hop.JavaIdentity, hop.Logged(hop.JavaIdentity))
	if err != nil {
		return nil, access.ErrUnavailable
	}
	return &JavaClient{base: c.URL, authority: c.Authority, audience: c.Audience, http: &http.Client{Transport: guarded, Timeout: javaCallLimit,
		CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}, now: time.Now, inflight: make(chan struct{}, 16)}, nil
}

func (c *JavaClient) Close() { c.http.CloseIdleConnections() }

func wireRandom() (string, error) {
	var b [32]byte
	if _, err := rand.Read(b[:]); err != nil {
		return "", access.ErrUnavailable
	}
	return base64.RawURLEncoding.EncodeToString(b[:]), nil
}

type validationResult struct {
	Version        *int   `json:"version"`
	Nonce          string `json:"nonce"`
	Active         *bool  `json:"active"`
	Authority      string `json:"authority"`
	Audience       string `json:"audience"`
	Subject        string `json:"subject"`
	SessionID      string `json:"session_id"`
	IssuedAt       string `json:"issued_at"`
	ExpiresAt      string `json:"expires_at"`
	CheckedAt      string `json:"checked_at"`
	ValidUntil     string `json:"valid_until"`
	Authentication *struct {
		MFA             *bool    `json:"mfa"`
		Methods         []string `json:"methods"`
		AuthenticatedAt string   `json:"authenticated_at"`
	} `json:"authentication"`
	ServicesPass          *string `json:"services_pass,omitempty"`
	ServicesPassExpiresAt *string `json:"services_pass_expires_at,omitempty"`
}

type javaDecision struct {
	subject, sessionID        string
	credentialExpiry, expires time.Time
	mfa                       bool
	pass                      servicesPass
}

func (c *JavaClient) call(ctx context.Context, operation string, fields map[string]any, output any) (wireNonce string, requestStarted time.Time, callErr error) {
	ctx = javaContext(ctx)
	startedLog, stage := time.Now(), "admission"
	var upstreamErr error
	defer func() {
		cause := callErr
		if upstreamErr != nil {
			cause = upstreamErr
		}
		javaDiagnostic(ctx, operation, stage, javaCause(cause), startedLog)
	}()
	if javaCorrelation(ctx) == "" {
		return "", time.Time{}, access.ErrUnavailable
	}

	// MaxConnsPerHost alone allows an unbounded queue of waiting requests. Reject
	// before transport acquisition instead, and count through body/decode completion.
	select {
	case c.inflight <- struct{}{}:
		defer func() { <-c.inflight }()
	default:
		return "", time.Time{}, access.ErrOverloaded
	}
	ctx, cancel := context.WithTimeout(ctx, javaCallLimit)
	defer cancel()
	nonce, err := wireRandom()
	if err != nil {
		return "", time.Time{}, err
	}
	fields["version"], fields["audience"], fields["nonce"] = 1, c.audience, nonce
	body, err := json.Marshal(fields)
	if err != nil || len(body) > 8192 {
		return "", time.Time{}, access.ErrUnavailable
	}
	r, err := http.NewRequestWithContext(ctx, "POST", c.base+"/internal/maps/v1/"+operation, bytes.NewReader(body))
	if err != nil {
		return "", time.Time{}, access.ErrUnavailable
	}
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("Accept", "application/json")
	r.Header.Set("X-Request-ID", javaCorrelation(ctx))
	stage = "transport"
	started := c.now()
	response, err := c.http.Do(r)
	if err != nil {
		upstreamErr = err
		return "", time.Time{}, access.ErrUnavailable
	}
	defer response.Body.Close()
	stage = "decode"
	media, _, me := mime.ParseMediaType(response.Header.Get("Content-Type"))
	data, re := io.ReadAll(io.LimitReader(response.Body, 16385))
	if re != nil || ctx.Err() != nil {
		upstreamErr = errors.Join(re, ctx.Err())
		return "", time.Time{}, access.ErrUnavailable
	}
	if me != nil || media != "application/json" || len(data) > 16384 || response.Header.Get("Content-Encoding") != "" {
		return "", time.Time{}, access.ErrUnavailable
	}
	stage = "response"
	if response.StatusCode != 200 {
		var failure struct {
			Version  *int            `json:"version"`
			Active   *bool           `json:"active"`
			Code     string          `json:"code"`
			Sessions []SessionChoice `json:"sessions,omitempty"`
		}
		if httpapi.StrictObject(data, &failure) != nil || failure.Version == nil || *failure.Version != 1 || failure.Active == nil || *failure.Active {
			return "", time.Time{}, access.ErrUnavailable
		}
		if response.StatusCode == 409 && failure.Code == "SESSION_LIMIT" && len(failure.Sessions) > 0 && len(failure.Sessions) <= 16 {
			for _, choice := range failure.Sessions {
				if !canonicalUUID.MatchString(choice.ID) || len(choice.Device) > 320 || len(choice.OS) > 320 || len(choice.Browser) > 320 {
					return "", time.Time{}, access.ErrUnavailable
				}
			}
			return "", time.Time{}, &SessionLimitError{failure.Sessions}
		}
		if response.StatusCode == 401 && failure.Code == "INACTIVE" {
			return "", time.Time{}, access.ErrUnauthenticated
		}
		if response.StatusCode == 429 && failure.Code == "OVERLOADED" {
			hints := response.Header.Values("Retry-After")
			if len(hints) != 1 || !regexp.MustCompile(`^[1-9][0-9]{0,4}$`).MatchString(hints[0]) {
				return "", time.Time{}, access.ErrUnavailable
			}
			seconds, e := strconv.Atoi(hints[0])
			if e != nil || seconds > 86400 {
				return "", time.Time{}, access.ErrUnavailable
			}
			return "", time.Time{}, &identityRateLimitError{seconds}
		}
		if replacement, ok := fields["replace_session_id"].(string); response.StatusCode == 404 && failure.Code == "NOT_FOUND" &&
			operation == "session" && ok && canonicalUUID.MatchString(replacement) {
			return "", time.Time{}, errSessionChoiceUnavailable
		}
		return "", time.Time{}, access.ErrUnavailable
	}
	if httpapi.StrictObject(data, output) != nil {
		return "", time.Time{}, access.ErrUnavailable
	}
	return nonce, started, nil
}

// utcTimes reads each text as a time written in UTC.
func utcTimes(texts ...string) ([]time.Time, bool) {
	times := make([]time.Time, 0, len(texts))
	for _, text := range texts {
		value, err := time.Parse(time.RFC3339Nano, text)
		if _, offset := value.Zone(); err != nil || offset != 0 {
			return nil, false
		}
		times = append(times, value)
	}
	return times, true
}

func (c *JavaClient) validate(ctx context.Context, credential string) (javaDecision, error) {
	var result validationResult
	nonce, started, err := c.call(ctx, "validate", validationFields(ctx, credential), &result)
	bad := access.ErrUnavailable
	if err != nil {
		return javaDecision{}, err
	}
	if result.Version == nil || *result.Version != 1 || result.Active == nil || !*result.Active || result.Nonce != nonce ||
		result.Authority != c.authority || result.Audience != c.audience || !canonicalUUID.MatchString(result.Subject) || !canonicalUUID.MatchString(result.SessionID) ||
		result.Authentication == nil || result.Authentication.MFA == nil {
		return javaDecision{}, bad
	}
	mfa, factors := *result.Authentication.MFA, result.Authentication.Methods
	if mfa && (len(factors) != 2 || factors[0] != "otp" || factors[1] != "password") ||
		!mfa && (len(factors) != 1 || factors[0] != "otp") {
		return javaDecision{}, bad
	}
	times, ok := utcTimes(result.IssuedAt, result.ExpiresAt, result.CheckedAt, result.ValidUntil, result.Authentication.AuthenticatedAt)
	if !ok {
		return javaDecision{}, bad
	}
	iat, exp, checked, valid, challenge := times[0], times[1], times[2], times[3], times[4]
	now := c.now()
	if iat.After(checked) || !exp.After(iat) || exp.After(iat.Add(15*time.Minute)) || challenge.After(iat.Add(time.Second)) ||
		checked.Before(started.Add(-clockSkew)) || checked.After(now.Add(clockSkew)) || valid.After(checked.Add(decisionLimit)) || valid.After(exp) {
		return javaDecision{}, bad
	}
	// The current Java decision must fit inside the original challenge lifetime.
	if mfa && (challenge.After(iat) || valid.After(challenge.Add(publisherFreshness))) {
		return javaDecision{}, bad
	}
	// Subtract the full clock uncertainty. Keep monotonic elapsed time locally.
	expires := now.Add(valid.Sub(now) - clockSkew)
	if deadline, ok := ctx.Deadline(); ok && deadline.Before(expires) {
		expires = deadline
	}
	if !expires.After(now) {
		return javaDecision{}, bad
	}
	pass, ok := result.pass(servicesAsked(ctx), now)
	if !ok {
		return javaDecision{}, bad
	}
	return javaDecision{result.Subject, result.SessionID, exp, expires, mfa, pass}, nil
}

func (c *JavaClient) issue(ctx context.Context, fields map[string]any) (string, error) {
	return c.credentialOperation(ctx, "session", fields)
}
func (c *JavaClient) credentialOperation(ctx context.Context, operation string, fields map[string]any) (string, error) {
	var result struct {
		Version    *int   `json:"version"`
		Nonce      string `json:"nonce"`
		Credential string `json:"credential"`
	}
	nonce, _, err := c.call(ctx, operation, fields, &result)
	if err != nil {
		return "", err
	}
	if result.Version == nil || *result.Version != 1 || result.Nonce != nonce || result.Credential == "" || len(result.Credential) > 4096 {
		return "", access.ErrUnavailable
	}
	return result.Credential, nil
}

func (c *JavaClient) lifecycle(ctx context.Context, operation string, fields map[string]any) error {
	var result struct {
		Version   *int   `json:"version"`
		Nonce     string `json:"nonce"`
		Completed *bool  `json:"completed"`
	}
	nonce, _, err := c.call(ctx, operation, fields, &result)
	if err != nil {
		return err
	}
	if result.Version == nil || *result.Version != 1 || result.Nonce != nonce || result.Completed == nil || !*result.Completed {
		return access.ErrUnavailable
	}
	return nil
}
