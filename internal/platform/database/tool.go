package database

import (
	"errors"
	"io"
	"net/url"
	"os"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
)

// VerifiedTLS says whether every address that config may connect to is encrypted and its certificate and name are checked.
func VerifiedTLS(config *pgx.ConnConfig) bool {
	if config.TLSConfig == nil || config.TLSConfig.InsecureSkipVerify || config.TLSConfig.ServerName == "" {
		return false
	}
	for _, fallback := range config.Fallbacks {
		if fallback.TLSConfig == nil || fallback.TLSConfig.InsecureSkipVerify || fallback.TLSConfig.ServerName == "" {
			return false
		}
	}
	return true
}

// ToolConfig reads the database address of an operator tool from a file. The address must name its target itself, never
// through the environment, and be verified unless insecure allows an isolated local network. An error never quotes the file.
func ToolConfig(path, application string, insecure bool) (*pgx.ConnConfig, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, errors.New("private DSN file unavailable")
	}
	defer file.Close()
	raw, err := io.ReadAll(io.LimitReader(file, 8193))
	if err != nil || len(raw) > 8192 {
		return nil, errors.New("private DSN file exceeds limit")
	}
	dsn := strings.TrimSuffix(string(raw), "\n")
	target, err := url.Parse(dsn)
	if err != nil || (target.Scheme != "postgres" && target.Scheme != "postgresql") || target.Hostname() == "" || target.User == nil || target.User.Username() == "" || target.Path == "" || target.Path == "/" || target.Fragment != "" {
		return nil, errors.New("explicit database URL required")
	}
	config, err := pgx.ParseConfig(dsn)
	if err != nil {
		return nil, errors.New("invalid private DSN")
	}
	if !insecure && !VerifiedTLS(config) {
		return nil, errors.New("verified database TLS required")
	}
	config.ConnectTimeout = 3 * time.Second
	config.RuntimeParams["application_name"] = application
	return config, nil
}
