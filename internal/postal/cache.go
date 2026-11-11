package postal

import (
	"bufio"
	"bytes"
	"context"
	"crypto/tls"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"strconv"
	"strings"
	"time"

	"golang.org/x/sync/singleflight"
)

// Cache is disposable public acceleration. All errors become database misses.
type Cache interface {
	Get(context.Context, string) ([]byte, error)
	Set(context.Context, string, []byte, time.Duration) error
}

// WithCache returns a new immutable serving configuration. Use the same private
// key on replicas and across compatible release switches to validate cursors.
func (s *Store) WithCache(cache Cache, key []byte) (*Store, error) {
	if len(key) != 32 {
		return nil, errors.New("invalid postal signing key")
	}
	copy := *s
	copy.cache = cache
	copy.key = bytes.Clone(key)
	copy.sf = &singleflight.Group{}
	return &copy, nil
}

type cachedPage struct {
	Key     string          `json:"key"`
	Expires int64           `json:"expires"`
	Body    json.RawMessage `json:"body"`
}

func (s *Store) cached(ctx context.Context, key string) []byte {
	if s.cache == nil {
		return nil
	}
	c, cancel := context.WithTimeout(ctx, 150*time.Millisecond)
	defer cancel()
	raw, err := s.cache.Get(c, key)
	if err != nil {
		return nil
	}
	b := s.unseal(string(raw), 2*OutputLimit)
	var p cachedPage
	if b == nil || json.Unmarshal(b, &p) != nil || p.Key != key || p.Expires <= time.Now().Unix() || len(p.Body) > OutputLimit || !json.Valid(p.Body) {
		return nil
	}
	return p.Body
}
func (s *Store) cacheResult(ctx context.Context, key string, body []byte) {
	if s.cache == nil {
		return
	}
	p, _ := json.Marshal(cachedPage{key, time.Now().Add(time.Minute).Unix(), body})
	c, cancel := context.WithTimeout(ctx, 150*time.Millisecond)
	defer cancel()
	_ = s.cache.Set(c, key, []byte(s.seal(p)), time.Minute)
}

// RedisCache implements only bounded RESP AUTH/GET/SET EX on a fresh connection.
// It does not read arbitrary keys, execute scripts or log credentials.
type RedisCache struct {
	address, user, password string
	tls                     *tls.Config
}

func NewRedisCache(address, user, password string, config *tls.Config, allowInsecure bool) (*RedisCache, error) {
	if _, _, e := net.SplitHostPort(address); e != nil || password == "" || len(password) > 4096 || len(user) > 256 {
		return nil, errors.New("invalid cache configuration")
	}
	if !allowInsecure && (config == nil || config.InsecureSkipVerify || config.ServerName == "") {
		return nil, errors.New("verified cache TLS required")
	}
	if config != nil {
		config = config.Clone()
		config.MinVersion = max(config.MinVersion, tls.VersionTLS12)
	}
	return &RedisCache{address, user, password, config}, nil
}
func (c *RedisCache) command(ctx context.Context, args ...string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(ctx, 150*time.Millisecond)
	defer cancel()
	d := &net.Dialer{Timeout: 150 * time.Millisecond}
	var conn net.Conn
	var err error
	if c.tls != nil {
		conn, err = (&tls.Dialer{NetDialer: d, Config: c.tls}).DialContext(ctx, "tcp", c.address)
	} else {
		conn, err = d.DialContext(ctx, "tcp", c.address)
	}
	if err != nil {
		return nil, err
	}
	defer conn.Close()
	stop := context.AfterFunc(ctx, func() { _ = conn.Close() })
	defer stop()
	deadline, _ := ctx.Deadline()
	_ = conn.SetDeadline(deadline)
	r := bufio.NewReaderSize(conn, 4096)
	write := func(a []string) error {
		var b bytes.Buffer
		fmt.Fprintf(&b, "*%d\r\n", len(a))
		for _, v := range a {
			fmt.Fprintf(&b, "$%d\r\n%s\r\n", len(v), v)
		}
		_, e := io.Copy(conn, &b)
		return e
	}
	line := func() (string, error) {
		b, e := r.ReadSlice('\n')
		if e != nil || len(b) < 3 || !bytes.HasSuffix(b, []byte("\r\n")) {
			return "", errors.New("cache protocol")
		}
		return string(b[:len(b)-2]), nil
	}
	auth := []string{"AUTH", c.password}
	if c.user != "" {
		auth = []string{"AUTH", c.user, c.password}
	}
	if write(auth) != nil {
		return nil, errors.New("cache unavailable")
	}
	v, e := line()
	if e != nil || v != "+OK" {
		return nil, errors.New("cache auth unavailable")
	}
	if write(args) != nil {
		return nil, errors.New("cache unavailable")
	}
	v, e = line()
	if e != nil {
		return nil, e
	}
	if args[0] == "SET" {
		if v != "+OK" {
			return nil, errors.New("cache write")
		}
		return nil, nil
	}
	if v == "$-1" {
		return nil, nil
	}
	if !strings.HasPrefix(v, "$") {
		return nil, errors.New("cache read")
	}
	n, e := strconv.Atoi(v[1:])
	if e != nil || n < 0 || n > 2*OutputLimit {
		return nil, errors.New("cache length")
	}
	b := make([]byte, n+2)
	if _, e = io.ReadFull(r, b); e != nil || !bytes.Equal(b[n:], []byte("\r\n")) {
		return nil, errors.New("cache body")
	}
	return b[:n], nil
}
func (c *RedisCache) Get(ctx context.Context, key string) ([]byte, error) {
	return c.command(ctx, "GET", key)
}
func (c *RedisCache) Set(ctx context.Context, key string, body []byte, ttl time.Duration) error {
	_, e := c.command(ctx, "SET", key, string(body), "EX", strconv.Itoa(max(1, int(ttl.Seconds()))))
	return e
}
