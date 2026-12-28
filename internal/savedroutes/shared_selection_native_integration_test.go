//go:build integration

package savedroutes

import (
	"bytes"
	"context"
	"errors"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/routinggraph"
)

func sharedSelectionContract(t *testing.T, ctx context.Context, admin *pgx.Conn, reader *pgxpool.Pool) {
	t.Helper()
	config, err := pgxpool.ParseConfig(dsn(t, "routing"))
	if err != nil {
		t.Fatal("writer fixture configuration")
	}
	var create string
	if admin.QueryRow(ctx, `SELECT format('CREATE ROLE owned_route_publisher LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text)`, config.ConnConfig.Password).Scan(&create) != nil {
		t.Fatal("writer fixture role")
	}
	for _, sql := range []string{create, `GRANT maps_route_results TO owned_route_publisher`, `GRANT CONNECT ON DATABASE ` + pgx.Identifier{config.ConnConfig.Database}.Sanitize() + ` TO owned_route_publisher`} {
		if _, err = admin.Exec(ctx, sql); err != nil {
			t.Fatal("writer fixture provisioning")
		}
	}
	config.ConnConfig.User = "owned_route_publisher"
	config.MaxConns = 2
	config.ConnConfig.RuntimeParams["role"] = "maps_route_results"
	config.ConnConfig.RuntimeParams["lock_timeout"] = "250ms"
	config.ConnConfig.RuntimeParams["statement_timeout"] = "750ms"
	writer, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("writer fixture pool")
	}
	defer writer.Close()
	publish := NewSharedSelections(writer)
	read := NewSharedSelections(reader)
	d, o, c := fixtureDirection(0, 2)
	other, _, _ := fixtureDirection(.002, 2)
	token, err := publish.PublishContext(ctx, []routinggraph.Direction{d, other}, o, c)
	if err != nil {
		t.Fatal("shared publication", err)
	}
	ref := SelectionReference{token, c.SetID, other.ID, 1, other.ComputedAt}
	p, err := read.resolveContext(ctx, ref)
	c.Alternative = 1
	want, _ := Select(other, o, c)
	if err != nil || !bytes.Equal(p.JSON(), want.JSON()) {
		t.Fatal("cross-instance alternative changed")
	}
	again := NewSharedSelections(reader)
	if _, err = again.resolveContext(ctx, ref); err != nil {
		t.Fatal("reader restart lost staged result")
	}
	for _, change := range []func(*SelectionReference){func(r *SelectionReference) { r.SetID = "other" }, func(r *SelectionReference) { r.DirectionID = d.ID }, func(r *SelectionReference) { r.ComputedAt = "2026-10-20T00:00:00Z" }} {
		bad := ref
		change(&bad)
		if _, err = read.resolveContext(ctx, bad); !errors.Is(err, ErrInput) {
			t.Fatal("foreign staged calculation accepted")
		}
	}
	if _, err = reader.Exec(ctx, `DELETE FROM routing.direction_selections WHERE false`); err == nil {
		t.Error("edge reader may mutate native staging")
	}
	if _, err = writer.Exec(ctx, `SELECT * FROM routing.saved_routes LIMIT 0`); err == nil {
		t.Fatal("native publisher may read private routes")
	}
	if _, err = writer.Exec(ctx, `SELECT * FROM platform.browser_identity_relays LIMIT 0`); err == nil {
		t.Fatal("native publisher may read relays")
	}
	if _, err = admin.Exec(ctx, `UPDATE routing.direction_selections SET created_at=statement_timestamp()-interval '31 minutes',expires_at=statement_timestamp()-interval '1 minute' WHERE token_sha256=$1`, digest.Hex([]byte(token))); err != nil {
		t.Fatal("expiry fixture")
	}
	if _, err = read.resolveContext(ctx, ref); !errors.Is(err, ErrSelection) {
		t.Error("expired shared result accepted")
	}
	for i := 0; i < 33; i++ {
		if _, err = publish.PublishContext(ctx, []routinggraph.Direction{d}, o, c); err != nil {
			t.Fatal("bounded shared publication", err)
		}
	}
	var count int
	var size int64
	if admin.QueryRow(ctx, `SELECT count(*),COALESCE(sum(octet_length(canonical_paths)),0) FROM routing.direction_selections`).Scan(&count, &size) != nil || count != 32 || size > 8<<20 {
		t.Error("shared set capacity escaped")
	}
	// Isolate the byte limit from set cardinality with valid padded path arrays.
	if _, err = writer.Exec(ctx, `DELETE FROM routing.direction_selections`); err != nil {
		t.Fatal("owned staging cleanup")
	}
	path, _ := Select(d, o, Context{SetID: c.SetID, ProfileGate: c.ProfileGate, Coverage: c.Coverage, CoverageSource: c.CoverageSource})
	large := append([]byte("["), path.JSON()...)
	large = append(large, bytes.Repeat([]byte(" "), stagedSetLimit-len(large)-1)...)
	large = append(large, ']')
	for i := 0; i < 6; i++ {
		key := digest.Hex([]byte{byte(i)})
		if _, err = admin.Exec(ctx, `INSERT INTO routing.direction_selections(token_sha256,canonical_paths,paths_sha256) VALUES($1,$2,$3)`, key, large, digest.Hex(large)); err != nil {
			t.Fatal("byte capacity fixture")
		}
	}
	token, err = publish.PublishContext(ctx, []routinggraph.Direction{d}, o, c)
	if err != nil {
		t.Fatal("byte capacity admission")
	}
	if admin.QueryRow(ctx, `SELECT COALESCE(sum(octet_length(canonical_paths)),0) FROM routing.direction_selections`).Scan(&size) != nil || size > 8<<20 {
		t.Error("shared byte capacity escaped")
	}
	// Corrupt only this row under operator authority; private readers fail closed.
	if _, err = admin.Exec(ctx, `UPDATE routing.direction_selections SET canonical_paths=$2,paths_sha256=$3 WHERE token_sha256=$1`, digest.Hex([]byte(token)), []byte("[]"), digest.Hex([]byte("[]"))); err != nil {
		t.Fatal("corrupt row fixture")
	}
	if _, err = read.InspectContext(ctx, token, 0); !errors.Is(err, access.ErrUnavailable) {
		t.Fatal("corrupt shared row accepted")
	}
	if _, err = read.InspectContext(ctx, strings.Repeat("f", 64), 0); !errors.Is(err, ErrSelection) {
		t.Fatal("unknown staged reference")
	}
	if _, err = writer.Exec(ctx, `DELETE FROM routing.direction_selections`); err != nil {
		t.Fatal("owned staging final cleanup")
	}
}
