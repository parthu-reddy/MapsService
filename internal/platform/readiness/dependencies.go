package readiness

import (
	"bufio"
	"bytes"
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"fmt"
	"io"
	"mime"
	"net"
	"net/http"
	"net/url"
	"os"
	"strings"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

// Database uses authenticated queries, not open-port or pg_isready success.
// A pool is lazy: constructing it is not readiness. Query connections are bounded.
func Database(dsn string, allowInsecure bool) (func(context.Context) error, func(), error) {
	config, err := pgxpool.ParseConfig(dsn)
	if err != nil || dsn == "" {
		return nil, nil, ErrUnavailable
	}
	if !allowInsecure {
		if config.ConnConfig.TLSConfig == nil || config.ConnConfig.TLSConfig.InsecureSkipVerify || config.ConnConfig.TLSConfig.ServerName == "" {
			return nil, nil, ErrUnavailable
		}
		for _, fallback := range config.ConnConfig.Fallbacks {
			if fallback.TLSConfig == nil || fallback.TLSConfig.InsecureSkipVerify || fallback.TLSConfig.ServerName == "" {
				return nil, nil, ErrUnavailable
			}
		}
	}
	config.MaxConns, config.MinConns = 2, 0
	config.ConnConfig.ConnectTimeout = time.Second
	pool, err := pgxpool.NewWithConfig(context.Background(), config)
	if err != nil {
		return nil, nil, ErrUnavailable
	}
	check := func(ctx context.Context) error {
		var one int
		if pool.QueryRow(ctx, "SELECT 1").Scan(&one) != nil || one != 1 {
			return ErrUnavailable
		}
		return nil
	}
	return check, pool.Close, nil
}

// Cache performs AUTH then PING on a bounded connection. RESP bulk strings keep
// arbitrary secret bytes out of command syntax. No cache data is read or written.
func Cache(address, user, password string, tlsConfig *tls.Config, allowInsecure bool) (func(context.Context) error, error) {
	if _, _, err := net.SplitHostPort(address); err != nil || password == "" || len(password) > 4096 || len(user) > 256 {
		return nil, ErrUnavailable
	}
	if !allowInsecure && (tlsConfig == nil || tlsConfig.InsecureSkipVerify || tlsConfig.ServerName == "") {
		return nil, ErrUnavailable
	}
	if tlsConfig != nil {
		tlsConfig = tlsConfig.Clone()
	}
	return func(ctx context.Context) error {
		if _, ok := ctx.Deadline(); !ok {
			return ErrUnavailable
		}
		dialer := &net.Dialer{Timeout: time.Second}
		var conn net.Conn
		var err error
		if tlsConfig != nil {
			conn, err = (&tls.Dialer{NetDialer: dialer, Config: tlsConfig}).DialContext(ctx, "tcp", address)
		} else {
			conn, err = dialer.DialContext(ctx, "tcp", address)
		}
		if err != nil {
			return ErrUnavailable
		}
		defer conn.Close()
		stop := context.AfterFunc(ctx, func() { _ = conn.Close() })
		defer stop()
		deadline, _ := ctx.Deadline()
		_ = conn.SetDeadline(deadline)
		reader := bufio.NewReaderSize(conn, 256)
		command := func(want string, args ...string) bool {
			if _, err := fmt.Fprintf(conn, "*%d\r\n", len(args)); err != nil {
				return false
			}
			for _, arg := range args {
				if _, err := fmt.Fprintf(conn, "$%d\r\n%s\r\n", len(arg), arg); err != nil {
					return false
				}
			}
			line, err := reader.ReadSlice('\n')
			return err == nil && string(line) == want
		}
		auth := []string{"AUTH", password}
		if user != "" {
			auth = []string{"AUTH", user, password}
		}
		if !command("+OK\r\n", auth...) || !command("+PONG\r\n", "PING") || ctx.Err() != nil {
			return ErrUnavailable
		}
		return nil
	}, nil
}

// Service accepts only a typed ready response from the configured service.
// Redirects, proxies, open TCP ports and liveness responses cannot satisfy it.
func Service(endpoint, kind string, allowInsecure bool) (func(context.Context) error, error) {
	u, err := url.Parse(endpoint)
	if err != nil || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || (u.Scheme != "https" && !(allowInsecure && u.Scheme == "http")) {
		return nil, ErrUnavailable
	}
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.Proxy = nil
	transport.MaxConnsPerHost = 1
	transport.ResponseHeaderTimeout = time.Second
	client := &http.Client{Transport: transport, Timeout: time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	return func(ctx context.Context) error {
		req, err := http.NewRequestWithContext(ctx, "GET", endpoint, nil)
		if err != nil {
			return ErrUnavailable
		}
		response, err := client.Do(req)
		if err != nil {
			return ErrUnavailable
		}
		defer response.Body.Close()
		if response.StatusCode != http.StatusOK {
			return ErrUnavailable
		}
		media, _, err := mime.ParseMediaType(response.Header.Get("Content-Type"))
		if err != nil || media != "application/json" {
			return ErrUnavailable
		}
		body, err := io.ReadAll(io.LimitReader(response.Body, 4097))
		if err != nil || len(body) > 4096 {
			return ErrUnavailable
		}
		decoder := json.NewDecoder(bytes.NewReader(body))
		start, err := decoder.Token()
		if err != nil || start != json.Delim('{') {
			return ErrUnavailable
		}
		value := map[string]string{}
		for decoder.More() {
			key, err := decoder.Token()
			name, ok := key.(string)
			if err != nil || !ok || (name != "service" && name != "status") || value[name] != "" {
				return ErrUnavailable
			}
			var field string
			if decoder.Decode(&field) != nil || field == "" {
				return ErrUnavailable
			}
			value[name] = field
		}
		end, err := decoder.Token()
		if err != nil || end != json.Delim('}') || value["service"] != kind || value["status"] != "ready" {
			return ErrUnavailable
		}
		if _, err := decoder.Token(); err != io.EOF {
			return ErrUnavailable
		}
		return nil
	}, nil
}

// DomainRelease checks that the configured release identifier or release manifest is valid and present.
func DomainRelease(release, releaseFile string) func(context.Context) error {
	if release == "" && releaseFile == "" {
		return Unavailable
	}
	return func(ctx context.Context) error {
		if ctx.Err() != nil {
			return ErrUnavailable
		}
		if releaseFile != "" {
			info, err := os.Stat(releaseFile)
			if err != nil || info.IsDir() || info.Size() == 0 || info.Size() > 65536 {
				return ErrUnavailable
			}
		}
		if release != "" {
			if len(release) < 8 || len(release) > 128 {
				return ErrUnavailable
			}
		}
		return nil
	}
}

// IdentityService probes the Java IdentityService mTLS endpoint to verify process health and authority.
func IdentityService(endpoint, caFile, certFile, keyFile, audience string, allowInsecure bool) (func(context.Context) error, error) {
	u, err := url.Parse(endpoint)
	if err != nil || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || (u.Scheme != "https" && !(allowInsecure && u.Scheme == "http")) {
		return nil, ErrUnavailable
	}
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.Proxy = nil
	transport.MaxConnsPerHost = 1
	transport.ResponseHeaderTimeout = time.Second
	if u.Scheme == "https" && caFile != "" && certFile != "" && keyFile != "" {
		caPEM, err := os.ReadFile(caFile)
		if err != nil {
			return nil, ErrUnavailable
		}
		pool := x509.NewCertPool()
		if !pool.AppendCertsFromPEM(caPEM) {
			return nil, ErrUnavailable
		}
		cert, err := tls.LoadX509KeyPair(certFile, keyFile)
		if err != nil {
			return nil, ErrUnavailable
		}
		transport.TLSClientConfig = &tls.Config{
			RootCAs:            pool,
			Certificates:       []tls.Certificate{cert},
			MinVersion:         tls.VersionTLS12,
			InsecureSkipVerify: false,
		}
	} else if u.Scheme == "https" && allowInsecure {
		transport.TLSClientConfig = &tls.Config{InsecureSkipVerify: true}
	}
	client := &http.Client{Transport: transport, Timeout: time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	if audience == "" {
		audience = "maps-client"
	}
	return func(ctx context.Context) error {
		body := fmt.Sprintf(`{"version":1,"audience":%q,"nonce":"probe-nonce-0000000000000000000000000000000","credential":"probe-credential-inactive"}`, audience)
		req, err := http.NewRequestWithContext(ctx, "POST", endpoint+"/internal/maps/v1/validate", strings.NewReader(body))
		if err != nil {
			return ErrUnavailable
		}
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("Accept", "application/json")
		req.Header.Set("X-Request-ID", "00000000000000000000000000000001")
		resp, err := client.Do(req)
		if err != nil {
			return ErrUnavailable
		}
		defer resp.Body.Close()
		_, _ = io.Copy(io.Discard, io.LimitReader(resp.Body, 4096))
		if resp.StatusCode >= 500 {
			return ErrUnavailable
		}
		return nil
	}, nil
}

