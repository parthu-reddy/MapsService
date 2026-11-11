package database

import (
	"context"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// RoutingPoolConfig keeps private domain writes separate from trusted-result
// publication. Neither login may hold the other capability or relay/spatial DML.
func RoutingPoolConfig(raw []byte) (*pgxpool.Config, error) {
	return routingPoolConfig(raw, "maps_routing", "maps_route_results")
}
func RouteResultsPoolConfig(raw []byte) (*pgxpool.Config, error) {
	return routingPoolConfig(raw, "maps_route_results", "maps_routing")
}
func routingPoolConfig(raw []byte, role, other string) (*pgxpool.Config, error) {
	cfg, err := SpatialPoolConfig(raw)
	if err != nil {
		return nil, err
	}
	cfg.ConnConfig.RuntimeParams["role"] = role
	cfg.AfterConnect = func(ctx context.Context, conn *pgx.Conn) error {
		var allowed bool
		err := conn.QueryRow(ctx, `SELECT NOT pg_catalog.pg_is_in_recovery() AND current_user=$1 AND NOT (rolsuper OR rolinherit OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls) AND NOT pg_catalog.pg_has_role(session_user,'maps_relay','MEMBER') AND NOT pg_catalog.pg_has_role(session_user,'maps_spatial','MEMBER') AND NOT pg_catalog.pg_has_role(session_user,$2,'MEMBER') FROM pg_catalog.pg_roles WHERE rolname=session_user`, role, other).Scan(&allowed)
		if err != nil || !allowed {
			return errSpatialPool
		}
		return nil
	}
	ProtectPool(cfg)
	return cfg, nil
}
