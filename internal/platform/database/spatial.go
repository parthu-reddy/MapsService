package database

import (
	"context"
	"crypto/tls"
	"errors"
	"net/url"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

var errSpatialPool = errors.New("spatial pool unavailable")

// SpatialPoolConfig bounds the shared Maps spatial login used by synthetic
// adapters. Every connection must verify the database and use the scoped role.
func SpatialPoolConfig(raw []byte) (*pgxpool.Config, error) {
	target, err := url.Parse(strings.TrimSpace(string(raw)))
	if err != nil || (target.Scheme != "postgres" && target.Scheme != "postgresql") || target.Host == "" || target.User == nil || target.User.Username() == "" || target.Path == "" || target.Path == "/" || target.Fragment != "" {
		return nil, errSpatialPool
	}
	cfg, err := pgxpool.ParseConfig(strings.TrimSpace(string(raw)))
	if err != nil {
		return nil, errSpatialPool
	}
	transport := cfg.ConnConfig.TLSConfig
	if transport == nil || transport.InsecureSkipVerify || transport.ServerName == "" {
		return nil, errSpatialPool
	}
	if transport.MinVersion < tls.VersionTLS12 {
		transport.MinVersion = tls.VersionTLS12
	}
	for _, fallback := range cfg.ConnConfig.Fallbacks {
		if fallback.TLSConfig == nil || fallback.TLSConfig.InsecureSkipVerify || fallback.TLSConfig.ServerName == "" {
			return nil, errSpatialPool
		}
		if fallback.TLSConfig.MinVersion < tls.VersionTLS12 {
			fallback.TLSConfig.MinVersion = tls.VersionTLS12
		}
	}
	cfg.MaxConns, cfg.MinConns = 2, 0
	cfg.ConnConfig.ConnectTimeout = 300 * time.Millisecond
	if cfg.ConnConfig.RuntimeParams == nil {
		cfg.ConnConfig.RuntimeParams = map[string]string{}
	}
	cfg.ConnConfig.RuntimeParams["role"] = "maps_spatial"
	cfg.ConnConfig.RuntimeParams["statement_timeout"] = "750"
	cfg.ConnConfig.RuntimeParams["lock_timeout"] = "250"
	cfg.AfterConnect = func(ctx context.Context, conn *pgx.Conn) error {
		var allowed bool
		err := conn.QueryRow(ctx, `SELECT NOT pg_catalog.pg_is_in_recovery() AND current_user='maps_spatial' AND NOT (rolsuper OR rolinherit OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls) AND NOT pg_catalog.pg_has_role(session_user,'maps_relay','MEMBER') FROM pg_catalog.pg_roles WHERE rolname=session_user`).Scan(&allowed)
		if err != nil || !allowed {
			return errSpatialPool
		}
		return nil
	}
	ProtectPool(cfg)
	return cfg, nil
}
