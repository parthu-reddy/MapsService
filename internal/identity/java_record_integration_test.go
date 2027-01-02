//go:build integration

package identity

import (
	"context"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
)

// The life of a browser's record in a real PostgreSQL, under the role that the edge has. It needs only the migration of
// these tables; scripts/businessplaces/probe.py --suite identity starts a disposable database for it.

func recordTable(t *testing.T, capacity int) (context.Context, *pgx.Conn, *PostgresRelayStore) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), time.Minute)
	t.Cleanup(cancel)
	dsn := os.Getenv("MAPS_RECORD_FIXTURE")
	admin, err := pgx.Connect(ctx, dsn)
	if dsn == "" || err != nil {
		t.Fatal("use scripts/businessplaces/probe.py --suite identity")
	}
	t.Cleanup(func() { _ = admin.Close(context.Background()) })
	migration, err := os.ReadFile("../platform/database/sql/migrations/0032_browser_identity_relays.sql")
	if err != nil {
		t.Fatal(err)
	}
	for _, sql := range []string{`DROP SCHEMA IF EXISTS platform CASCADE`, `DROP ROLE IF EXISTS maps_relay`, `CREATE ROLE maps_relay NOLOGIN`, `CREATE SCHEMA platform`,
		`CREATE VIEW platform.application_schema AS SELECT 1 AS version`, string(migration)} {
		if _, err = admin.Exec(ctx, sql); err != nil {
			t.Fatal(err)
		}
	}
	config, err := pgxpool.ParseConfig(dsn)
	if err != nil {
		t.Fatal(err)
	}
	config.MaxConns, config.ConnConfig.RuntimeParams["role"] = 4, "maps_relay"
	pool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	store, err := NewPostgresRelayStore(pool, fixtureRelayKey(t, t.TempDir(), "relay"), capacity)
	if err != nil {
		t.Fatal(err)
	}
	return ctx, admin, store
}

func recordOf(letter string, ends time.Time) (string, RelayState) {
	return strings.Repeat(letter, 64), RelayState{Generation: strings.Repeat(letter, 43), Credential: "credential-" + letter, CredentialExpires: ends,
		Subject: "11111111-1111-4111-8111-111111111111", SessionID: sessionAnna, CSRF: strings.Repeat("c", 43), Created: ends.Add(-15 * time.Minute)}
}

func TestRealRecordEndsWithItsCredential(t *testing.T) {
	ctx, admin, store := recordTable(t, 2)
	now := time.Now().UTC().Truncate(time.Microsecond)
	check := func(err error) {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
	}
	kept := func(id string) (until time.Time) {
		t.Helper()
		check(admin.QueryRow(ctx, `SELECT retain_until FROM platform.browser_identity_relays WHERE lookup_hash=$1`, id).Scan(&until))
		return until
	}
	count := func() (n int) {
		t.Helper()
		check(admin.QueryRow(ctx, `SELECT count(*) FROM platform.browser_identity_relays`).Scan(&n))
		return n
	}

	// A renewal moves the end of the row together with the credential, also far beyond the first 15 minutes.
	id, state := recordOf("a", now.Add(4*time.Minute))
	check(store.Create(ctx, id, state))
	if !kept(id).Equal(state.CredentialExpires) {
		t.Fatal("the row does not end with its credential")
	}
	next := state
	next.Generation, next.Credential, next.CredentialExpires = strings.Repeat("n", 43), "credential-n", now.Add(61*time.Minute)
	if ok, err := store.Replace(ctx, id, state.Generation, next); err != nil || !ok || !kept(id).Equal(next.CredentialExpires) {
		t.Fatal("the renewal did not move the row", ok, err)
	}
	if got, ok, err := store.Load(ctx, id); err != nil || !ok || got != next {
		t.Fatalf("a record of an hour cannot be read: %+v %v %v", got, ok, err)
	}
	if ok, err := store.Replace(ctx, id, state.Generation, state); err != nil || ok {
		t.Fatal("a second renewal from the old record won")
	}

	// S-037: closed pages leave nothing behind, so they cannot use up the room.
	gone, old := recordOf("b", now.Add(-time.Second))
	check(store.Create(ctx, gone, old))
	full, other := recordOf("d", now.Add(15*time.Minute))
	check(store.Create(ctx, full, other))
	if _, ok, _ := store.Load(ctx, gone); ok || count() != 2 {
		t.Fatal("the record of a closed page is still there")
	}
	late, more := recordOf("e", now.Add(15*time.Minute))
	if err := store.Create(ctx, late, more); err != access.ErrOverloaded {
		t.Fatal("more records than there is room for", err)
	}

	// Giving a record up deletes that one, and only as it was read.
	check(store.Remove(ctx, id, state.Generation))
	if count() != 2 {
		t.Fatal("a renewed record was deleted with its old mark")
	}
	check(store.Remove(ctx, id, next.Generation))
	if _, ok, _ := store.Load(ctx, id); ok || count() != 1 {
		t.Fatal("not deleted")
	}

	// A sign-out is kept a day longer, so that it can be repeated, and its credential is gone once it is confirmed.
	pending := other
	pending.Generation, pending.PendingLogout = strings.Repeat("p", 43), true
	if ok, err := store.Replace(ctx, full, other.Generation, pending); err != nil || !ok || !kept(full).Equal(other.CredentialExpires.Add(24*time.Hour)) {
		t.Fatal("the sign-out is not kept for its repetition", ok, err)
	}
	if work, err := store.Pending(ctx, 4); err != nil || len(work) != 1 || work[full].Credential != other.Credential {
		t.Fatal("the sign-out is not repeated", err)
	}
	confirmed := pending
	confirmed.Generation, confirmed.Credential, confirmed.UpstreamRevoked = strings.Repeat("q", 43), "", true
	if ok, err := store.Replace(ctx, full, pending.Generation, confirmed); err != nil || !ok || !kept(full).Equal(other.CredentialExpires) {
		t.Fatal("not confirmed, or kept longer than needed", err)
	}
	if work, err := store.Pending(ctx, 4); err != nil || len(work) != 0 {
		t.Fatal("repeated after the confirmation", err)
	}
}

func TestRealTableHasRoomAfterPagesClose(t *testing.T) {
	t.Run("S-037 Records of closed pages are gone, so a day of visitors fits", closedPages)
}

func closedPages(t *testing.T) {
	ctx, admin, store := recordTable(t, 40)
	// S-037: a day of visitors, 40 at a time. Each group has left when the next one comes.
	for group := 0; group < 10; group++ {
		if _, err := admin.Exec(ctx, `UPDATE platform.browser_identity_relays SET retain_until=clock_timestamp()-interval '1 second'`); err != nil {
			t.Fatal(err)
		}
		for i := 0; i < 40; i++ {
			_, state := recordOf("a", time.Now().UTC().Add(15*time.Minute))
			key, err := wireRandom()
			if err != nil {
				t.Fatal(err)
			}
			state.Generation = key
			if err := store.Create(ctx, fingerprint(key)+strings.Repeat("0", 52), state); err != nil {
				t.Fatalf("visitor %d of group %d was turned away: %v", i, group, err)
			}
		}
	}
	var n int
	if err := admin.QueryRow(ctx, `SELECT count(*) FROM platform.browser_identity_relays`).Scan(&n); err != nil || n != 40 {
		t.Fatal("records piled up", n, err)
	}
}
