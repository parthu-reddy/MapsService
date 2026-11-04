package identity

import (
	"context"
	"encoding/base64"
	"errors"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/database"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestJavaRelayPostgres(t *testing.T) {
	path := os.Getenv("MAPS_JAVA_RELAY_TEST_DSN")
	if path == "" {
		t.Skip("requires owned disposable PostGIS fixture")
	}
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal("fixture DSN unavailable")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Second)
	defer cancel()
	config, err := pgxpool.ParseConfig(strings.TrimSpace(string(data)))
	if err != nil {
		t.Fatal("fixture configuration")
	}
	config.MaxConns = 4
	config.ConnConfig.RuntimeParams["role"] = "maps_spatial"
	database.ProtectPool(config)
	pool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("pool configuration")
	}
	defer pool.Close()
	if pool.Ping(ctx) != nil {
		t.Fatal("runtime schema/role connection")
	}
	key := filepath.Join(t.TempDir(), "key")
	if os.WriteFile(key, []byte(base64.RawURLEncoding.EncodeToString(make([]byte, 32))), 0600) != nil {
		t.Fatal("fixture key")
	}
	one, err := NewPostgresRelayStore(pool, key, 2)
	if err != nil {
		t.Fatal("relay store")
	}
	two, err := NewPostgresRelayStore(pool, key, 2)
	if err != nil {
		t.Fatal("second store")
	}
	now := time.Now().UTC()
	state := RelayState{Generation: strings.Repeat("g", 43), Credential: "private-credential-fixture", CredentialExpires: now.Add(10 * time.Minute), Subject: "11111111-1111-4111-8111-111111111111", SessionID: "22222222-2222-4222-8222-222222222222", CSRF: strings.Repeat("c", 43), Created: now, Expires: now.Add(10 * time.Minute), LastActivity: now}
	id := strings.Repeat("a", 64)
	if one.Create(ctx, id, state) != nil {
		t.Fatal("create")
	}
	loaded, ok, err := two.Load(ctx, id)
	if err != nil || !ok || loaded.Credential != state.Credential {
		t.Fatal("cross-store persisted relay")
	}
	var sealed []byte
	if pool.QueryRow(ctx, `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, id).Scan(&sealed) != nil || strings.Contains(string(sealed), state.Credential) {
		t.Fatal("credential plaintext persisted")
	}
	// Two replicas racing the same generation cannot both win or resurrect it.
	var won atomic.Int32
	var group sync.WaitGroup
	for i, store := range []*PostgresRelayStore{one, two} {
		group.Add(1)
		go func(i int, store *PostgresRelayStore) {
			defer group.Done()
			next := state
			next.Generation = strings.Repeat(string(rune('h'+i)), 43)
			next.PendingLogout = true
			ok, err := store.Replace(ctx, id, state.Generation, next)
			if err != nil {
				t.Error("CAS failure")
			}
			if ok {
				won.Add(1)
			}
		}(i, store)
	}
	group.Wait()
	if won.Load() != 1 {
		t.Fatal("generation race")
	}
	pending, err := one.Pending(ctx, 1)
	if err != nil || len(pending) != 1 {
		t.Fatal("pending persisted")
	}
	again, err := two.Pending(ctx, 1)
	if err != nil || len(again) != 0 {
		t.Fatal("replica lease amplification")
	}
	receipt := pending[id]
	expected := receipt.Generation
	receipt.Generation = strings.Repeat("r", 43)
	receipt.UpstreamRevoked = true
	receipt.Credential = ""
	if ok, err := two.Replace(ctx, id, expected, receipt); err != nil || !ok {
		t.Fatal("logout receipt")
	}
	receipt, ok, err = one.Load(ctx, id)
	if err != nil || !ok || !receipt.PendingLogout || !receipt.UpstreamRevoked || receipt.Credential != "" {
		t.Fatal("logout receipt restart")
	}
	// The non-evictable actor counter is shared across replicas/connections.
	actor := strings.Repeat("f", 64)
	var admitted atomic.Int32
	for i := 0; i < 40; i++ {
		group.Add(1)
		go func() {
			defer group.Done()
			ok, err := two.AdmitActor(ctx, actor, "read", 17)
			if err != nil {
				t.Error("shared quota failure")
			}
			if ok {
				admitted.Add(1)
			}
		}()
	}
	group.Wait()
	if admitted.Load() != 17 {
		t.Fatal("replica actor admission exceeded")
	}
	if one.Create(ctx, strings.Repeat("b", 64), state) != nil {
		t.Fatal("second relay")
	}
	if !errors.Is(two.Create(ctx, strings.Repeat("c", 64), state), ErrIdentityOverload) {
		t.Fatal("global capacity exceeded")
	}
	// Runtime identity cannot change schemas or inspect the migration ledger.
	if _, err = pool.Exec(ctx, `CREATE TABLE platform.forbidden_identity_test(x int)`); err == nil {
		t.Fatal("runtime schema mutation")
	}
	if _, err = pool.Exec(ctx, `SELECT * FROM maps_migrations.versions`); err == nil {
		t.Fatal("private migration ledger exposed")
	}
}
