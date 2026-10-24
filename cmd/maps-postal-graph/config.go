package main

import (
	"crypto/tls"
	"fmt"
	"github.com/jackc/pgx/v5"
	"io"
	"net/url"
	"os"
	"strings"
	"time"
)

func readConfig(path string, insecure bool) (*pgx.ConnConfig, error) {
	info, err := os.Lstat(path)
	if err != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 {
		return nil, fmt.Errorf("private DSN file required")
	}
	file, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf("private DSN file unavailable")
	}
	defer file.Close()
	raw, err := io.ReadAll(io.LimitReader(file, 8193))
	if err != nil || len(raw) > 8192 {
		return nil, fmt.Errorf("private DSN file exceeds limit")
	}
	dsn := strings.TrimSuffix(string(raw), "\n")
	target, err := url.Parse(dsn)
	if err != nil || (target.Scheme != "postgres" && target.Scheme != "postgresql") || target.Hostname() == "" || target.User == nil || target.User.Username() == "" || target.Path == "" || target.Path == "/" || target.Fragment != "" {
		return nil, fmt.Errorf("explicit database URL required")
	}
	config, err := pgx.ParseConfig(dsn)
	if err != nil {
		return nil, fmt.Errorf("invalid private DSN")
	}
	if !insecure {
		if config.TLSConfig == nil || config.TLSConfig.InsecureSkipVerify || config.TLSConfig.ServerName == "" {
			return nil, fmt.Errorf("verified database TLS required")
		}
		for _, fallback := range config.Fallbacks {
			if fallback.TLSConfig == nil || fallback.TLSConfig.InsecureSkipVerify || fallback.TLSConfig.ServerName == "" {
				return nil, fmt.Errorf("unverified database fallback rejected")
			}
		}
	}
	if config.TLSConfig != nil && config.TLSConfig.MinVersion < tls.VersionTLS12 {
		config.TLSConfig.MinVersion = tls.VersionTLS12
	}
	config.ConnectTimeout = 3 * time.Second
	config.RuntimeParams["application_name"] = "maps-postal-graph"
	return config, nil
}
